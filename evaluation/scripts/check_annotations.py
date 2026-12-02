#!/usr/bin/env python3
"""Les quatre contrôles sur l'annotation, à passer AVANT tout réglage.

AUCUN SCORE DU MOTEUR N'EST CALCULÉ ICI. Ce script ne lit que les fichiers
d'annotation et le découpage. Il répond à une seule question : les notes
humaines permettent-elles de calculer les métriques de la section 21, et de les
interpréter ? Si la réponse est non, aucun réglage n'a de sens, et le découvrir
après le gel serait irréparable.

LES QUATRE CONTRÔLES
====================
  1. COMPLÉTUDE   — toutes les paires attendues sont-elles notées, et seulement
                    celles-là ? (sections 5.2, D-014)
  2. ACCORD       — kappa, répartition des écarts, paires non résolues
                    (section 19.3)
  3. RÉPARTITION  — les notes 0 à 4 sont-elles utilisées, ou l'échelle s'est-elle
                    effondrée sur une ou deux valeurs ? (section 19.1)
  4. FAISABILITÉ  — chaque CV a-t-il assez d'offres pertinentes pour que P@5,
                    R@5 et NDCG@5 veuillent dire quelque chose ? (section 21)

ACCÈS AU TEST
=============
Le contrôle 4 regarde les paires de test. Ce ne sont pas des résultats du
moteur, ce sont les notes humaines, produites avant tout code. Mais le protocole
de la section 24 demande que tout accès au test laisse une trace : le script
l'encadre donc par `split.unlock_test` et le journalise.

Usage :
    python evaluation/scripts/check_annotations.py
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "ai-engine"))

from matching_engine import split  # noqa: E402

ANNOT = RACINE / "evaluation" / "annotations"
RESULTATS = RACINE / "evaluation" / "results"
OFFRES = sorted((RACINE / "dataset" / "jobs").glob("JOB-*.json"))

#: Section 21 : une paire est pertinente à partir de la note 3.
SEUIL_PERTINENCE = 3.0
#: Section 21 : les métriques sont calculées sur les 5 premières offres.
K = 5
#: D-014 : ces CV de développement ne sont pas annotés.
NON_ANNOTES = ("SYN-05", "SYN-06", "SYN-10")
#: Section 19.3 : sous ce kappa, on revoit le guide d'annotation.
SEUIL_KAPPA = 0.60


def lire_csv(nom: str) -> list[dict]:
    with (ANNOT / nom).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def titre(n: int, libelle: str) -> None:
    print()
    print(f"CONTRÔLE {n} — {libelle}")
    print("=" * (13 + len(libelle)))


# =============================================================================
# 1. Complétude
# =============================================================================


def controle_completude(notes: list[dict]) -> list[str]:
    titre(1, "COMPLÉTUDE DES PAIRES")
    alertes: list[str] = []

    cv_attendus = [c for c in split.cv_ids() if c not in NON_ANNOTES]
    offres = [json.loads(p.read_text(encoding="utf-8"))["id"] for p in OFFRES]
    attendues = {(cv, job) for cv in cv_attendus for job in offres}
    presentes = {(l["cv"], l["job"]) for l in notes}

    print(f"  CV annotables       : {len(cv_attendus)}  "
          f"(les 22 du découpage moins {len(NON_ANNOTES)} exclus par D-014 : "
          f"{', '.join(NON_ANNOTES)})")
    print(f"  offres du corpus    : {len(offres)}")
    print(f"  paires attendues    : {len(attendues)}")
    print(f"  paires présentes    : {len(presentes)}")

    manquantes = sorted(attendues - presentes)
    en_trop = sorted(presentes - attendues)
    doublons = [p for p, n in Counter((l["cv"], l["job"]) for l in notes).items() if n > 1]
    sans_note = [l["pair_id"] for l in notes if not (l["relevance"] or "").strip()]

    if manquantes:
        alertes.append(f"{len(manquantes)} paire(s) attendue(s) et absente(s)")
        print(f"  MANQUANTES ({len(manquantes)}) : "
              + ", ".join(f"{cv}×{job}" for cv, job in manquantes[:20])
              + (" …" if len(manquantes) > 20 else ""))
    if en_trop:
        alertes.append(f"{len(en_trop)} paire(s) hors périmètre")
        print(f"  HORS PÉRIMÈTRE : {en_trop[:20]}")
    if doublons:
        alertes.append(f"{len(doublons)} paire(s) en double")
        print(f"  EN DOUBLE : {doublons[:20]}")
    if sans_note:
        alertes.append(f"{len(sans_note)} paire(s) sans note (écart ≥ 2 non résolu)")
        print(f"  SANS NOTE ({len(sans_note)}) : {sans_note[:20]}")

    if not alertes:
        print("  -> complet, sans doublon ni paire hors périmètre.")
    return alertes


# =============================================================================
# 2. Accord
# =============================================================================


def controle_accord() -> list[str]:
    titre(2, "ACCORD ENTRE LES DEUX ANNOTATRICES")
    alertes: list[str] = []

    a1 = {l["pair_id"]: l for l in lire_csv("annotations_A1.csv")}
    a2 = {l["pair_id"]: l for l in lire_csv("annotations_A2.csv")}
    calib = {l["pair_id"] for l in lire_csv("annotations_calibration.csv")}

    communes = [p for p in a2 if p in a1 and p not in calib]
    A = [int(a1[p]["score"]) for p in communes]
    B = [int(a2[p]["score"]) for p in communes]

    from sklearn.metrics import cohen_kappa_score

    kappa = cohen_kappa_score(A, B, weights="quadratic")
    print(f"  paires de calibration        : {len(calib)}  (notées ensemble, exclues)")
    print(f"  paires doublement annotées   : {len(communes)}")
    print(f"  kappa quadratique            : {kappa:.4f}  (seuil d'alerte {SEUIL_KAPPA})")

    ecarts = Counter(abs(x - y) for x, y in zip(A, B))
    for d in sorted(ecarts):
        part = 100 * ecarts[d] / len(communes)
        print(f"    écart de {d} point(s) : {ecarts[d]:4d}  ({part:4.1f} %)")

    graves = [(p, a1[p]["score"], a2[p]["score"])
              for p in communes if abs(int(a1[p]["score"]) - int(a2[p]["score"])) >= 2]
    if graves:
        print(f"  écarts >= 2 (à discuter, section 19.3) : {len(graves)}")
        for p, x, y in graves[:10]:
            print(f"    {p} : A1={x} A2={y}")

    # Version minimale de la section 19.3 : 10 paires de calibration, 100 doubles.
    if len(calib) < 10:
        alertes.append(f"calibration insuffisante : {len(calib)} paires, minimum 10")
    if len(communes) < 100:
        alertes.append(f"double annotation insuffisante : {len(communes)}, minimum 100")
    if kappa < SEUIL_KAPPA:
        alertes.append(f"kappa {kappa:.3f} sous le seuil {SEUIL_KAPPA} : revoir le guide")

    if not alertes:
        print("  -> protocole de la section 19.3 respecté, accord au-dessus du seuil.")
    return alertes


# =============================================================================
# 3. Répartition des notes
# =============================================================================


def controle_repartition(notes: list[dict]) -> list[str]:
    titre(3, "RÉPARTITION DES NOTES SUR L'ÉCHELLE 0–4")
    alertes: list[str] = []

    valeurs = [float(l["relevance"]) for l in notes if (l["relevance"] or "").strip()]
    par_classe = Counter(int(v) if v == int(v) else v for v in valeurs)
    total = len(valeurs)

    print(f"  notes exploitables : {total}")
    for note in sorted(par_classe):
        n = par_classe[note]
        barre = "#" * round(40 * n / total)
        etiquette = f"{note}" if note == int(note) else f"{note} (moyenne A1/A2)"
        print(f"    {etiquette:>18s} : {n:4d}  {100*n/total:5.1f} %  {barre}")

    entieres = {n for n in par_classe if float(n) == int(n)}
    absentes = sorted({0, 1, 2, 3, 4} - entieres)
    if absentes:
        alertes.append(f"note(s) jamais attribuée(s) : {absentes}")
        print(f"  NOTES JAMAIS UTILISÉES : {absentes} — l'échelle de la section 19.1 "
              "n'est pas pleinement exploitée")

    pertinentes = sum(1 for v in valeurs if v >= SEUIL_PERTINENCE)
    print(f"  paires pertinentes (note >= {SEUIL_PERTINENCE:.0f}) : {pertinentes}  "
          f"({100*pertinentes/total:.1f} %)")
    if pertinentes / total < 0.05:
        alertes.append(
            f"seulement {100*pertinentes/total:.1f} % de paires pertinentes : "
            "P@5 et R@5 seront très bas pour des raisons de données, pas de moteur"
        )
    return alertes


# =============================================================================
# 4. Faisabilité des métriques de la section 21
# =============================================================================


def controle_faisabilite(notes: list[dict]) -> list[str]:
    titre(4, "FAISABILITÉ DE P@5, R@5 ET NDCG@5 (section 21)")
    alertes: list[str] = []

    par_cv: dict[str, list[float]] = defaultdict(list)
    decoupe: dict[str, str] = {}
    for l in notes:
        if not (l["relevance"] or "").strip():
            continue
        par_cv[l["cv"]].append(float(l["relevance"]))
        decoupe[l["cv"]] = l["split"]

    sans_pertinente: list[str] = []
    r5_plafonnee: list[str] = []

    print(f"  {'CV':8s} {'découpe':8s} {'notées':>7s} {'pert.':>6s} {'note max':>9s}   remarque")
    for cv in sorted(par_cv):
        v = par_cv[cv]
        pert = sum(1 for x in v if x >= SEUIL_PERTINENCE)
        remarque = ""
        if pert == 0:
            sans_pertinente.append(cv)
            remarque = "EXCLU de P@5 et R@5 (section 21)"
        elif pert > K:
            r5_plafonnee.append(cv)
            remarque = f"R@5 ne peut pas atteindre 1 ({pert} > {K})"
        print(f"  {cv:8s} {decoupe[cv]:8s} {len(v):7d} {pert:6d} {max(v):9.1f}   {remarque}")

    print()
    print(f"  CV sans aucune offre pertinente : {len(sans_pertinente)}"
          + (f" — {', '.join(sans_pertinente)}" if sans_pertinente else ""))
    print(f"  CV dont R@5 est plafonnée       : {len(r5_plafonnee)}"
          + (f" — {', '.join(r5_plafonnee)}" if r5_plafonnee else ""))

    utilisables = {d: 0 for d in ("dev", "test")}
    for cv in par_cv:
        if cv not in sans_pertinente:
            utilisables[decoupe[cv]] += 1
    print(f"  CV utilisables pour P@5 / R@5   : "
          f"développement {utilisables['dev']}, test {utilisables['test']}")

    # La section 5.2 fixe la version minimale défendable à 9 CV de test.
    if utilisables["test"] < 9:
        alertes.append(
            f"seulement {utilisables['test']} CV de test gardent une offre pertinente : "
            "sous le minimum de 9 de la section 5.2"
        )
    if utilisables["dev"] < 5:
        alertes.append(
            f"seulement {utilisables['dev']} CV de développement sont utilisables : "
            "le réglage de τ et des poids portera sur très peu de CV"
        )
    for cv in sans_pertinente:
        if decoupe[cv] == "test":
            alertes.append(f"{cv} (test) n'a aucune offre pertinente : à signaler au rapport")
    return alertes


# =============================================================================


def main() -> int:
    print("QUATRE CONTRÔLES SUR L'ANNOTATION — aucun score du moteur n'est calculé")
    print("=" * 72)

    # Le contrôle 4 lit les paires de test. Ce sont des notes humaines, pas des
    # résultats, mais tout accès au test laisse une trace (section 24).
    with split.unlock_test(
        "contrôles 1 à 4 sur l'annotation, avant réglage — aucun score du moteur"
    ):
        notes = lire_csv("relevance.csv")
        alertes = (
            controle_completude(notes)
            + controle_accord()
            + controle_repartition(notes)
            + controle_faisabilite(notes)
        )

    print()
    print("=" * 72)
    if alertes:
        print(f"{len(alertes)} POINT(S) À TRAITER AVANT LE RÉGLAGE :")
        for a in alertes:
            print(f"  - {a}")
    else:
        print("Aucune alerte : l'annotation permet de calculer et d'interpréter "
              "les métriques de la section 21.")

    RESULTATS.mkdir(parents=True, exist_ok=True)
    (RESULTATS / "annotation_checks.json").write_text(
        json.dumps(
            {
                "note": (
                    "Quatre contrôles sur l'annotation, produits par "
                    "evaluation/scripts/check_annotations.py. Aucun score du moteur "
                    "n'intervient. Alertes à traiter avant le réglage."
                ),
                "alertes": alertes,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("écrit : evaluation/results/annotation_checks.json")
    return 1 if alertes else 0


if __name__ == "__main__":
    sys.exit(main())

"""Étape 2 de la section 11 : choisir τ, le seuil de la branche SEMANTIC.

CE QUE CE SCRIPT DÉCIDE, ET SOUS QUELLES RÈGLES FIXÉES D'AVANCE
===============================================================
- **Grille** : `semantic.candidates` de `config/matching.yaml`, soit
  {0,50 … 0,85} depuis D-026. Étendue AVANT toute mesure, précisément pour que
  le choix de la grille ne dépende pas des résultats.
- **Critère** : le NDCG@5 moyen. Égalité -> **le τ le plus élevé** (section 11).
  Un τ élevé accorde moins de crédit sémantique, donc à qualité égale on
  préfère le moteur le plus prudent.
- **Sur quels CV (D-029)** : les CV de développement dont le NDCG@5 est
  **défini**, c'est-à-dire dont les notes ne sont pas toutes nulles — la règle
  de D-022, celle de l'évaluation. Pas « ceux qui ont une offre notée ≥ 3 » :
  ce second seuil ne concerne que P@5 et R@5, qui ne choisissent pas τ. Régler
  sur un sous-ensemble et rapporter l'autre optimiserait τ pour une mesure non
  publiée.

CE QU'IL NE FAIT PAS
====================
- Il ne lit **aucun** CV de test, ni aucune annotation de test : la sélection
  passe par `split.cv_ids("dev")` et les lignes `split == dev` du fichier
  d'annotations, et `split.py` refuse l'accès au reste.
- Il ne lit ni `gold_skills` ni `gold_conditions` (section 6.3) : le moteur ne
  reçoit que `title` + `description`.
- Il n'écrit rien dans `config/matching.yaml`. Le τ retenu est inscrit à la
  main, après l'étape 3 (contrôle des rapprochements SEMANTIC), parce que
  D-026 peut imposer un autre τ que celui qui maximise le NDCG.
- Il ne décide pas seul : l'étape 3 reste un contrôle humain.

    py evaluation/scripts/tune_threshold.py
"""

from __future__ import annotations

import csv
import dataclasses
import json
import sys
from collections import defaultdict
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "ai-engine"))

from matching_engine import (  # noqa: E402
    config,
    education,
    embeddings,
    environnement,
    metrics,
    scoring,
    sections,
    skills,
    split,
    text,
)

OFFRES = sorted((RACINE / "dataset" / "jobs").glob("JOB-*.json"))
ANNOTATIONS = RACINE / "evaluation" / "annotations" / "relevance.csv"
RESULTATS = RACINE / "evaluation" / "results"


# --- chargement --------------------------------------------------------------


def charger_offres() -> list[tuple[str, str, str, str]]:
    """(identifiant, texte, domaine) de chaque offre du corpus.

    Le texte est `title` + `description`, et rien d'autre (section 6.3). Le
    corpus se charge avec `exiger_minimum=False` : le seuil des 3 compétences
    s'applique à la publication et à l'analyse ponctuelle, pas au corpus figé
    (D-024, cas de JOB-04).
    """
    sortie = []
    for chemin in OFFRES:
        o = json.loads(chemin.read_text(encoding="utf-8"))
        titre = text.normaliser(o["title"])
        description = text.normaliser(o["description"])
        sortie.append((o["id"], titre, description, o["domain"]))
    return sortie


def charger_notes() -> dict[str, dict[str, float]]:
    """{cv_id: {job_id: note}} pour le DÉVELOPPEMENT uniquement.

    Les lignes `split == test` sont ignorées sans être lues autrement : les
    regarder serait sans objet ici, et la discipline de la section 24 vaut aussi
    pour les annotations.
    """
    notes: dict[str, dict[str, float]] = defaultdict(dict)
    with ANNOTATIONS.open(encoding="utf-8-sig", newline="") as f:
        for ligne in csv.DictReader(f):
            if ligne["split"] != "dev":
                continue
            notes[ligne["cv"]][ligne["job"]] = float(ligne["relevance"])
    return dict(notes)


@dataclasses.dataclass(frozen=True)
class Candidat:
    """Tout ce qu'un CV apporte au moteur, extrait une seule fois."""

    cv_id: str
    texte: str
    extraction: skills.ExtractionCV
    projets: list[str]
    domaines: list[str]
    notes: dict[str, float]


def preparer_candidats(
    cfg: config.Config, notes: dict[str, dict[str, float]], dico: skills.Dictionnaire
) -> list[Candidat]:
    """Les CV de développement retenus par la règle de D-029.

    L'extraction ne dépend pas de τ : on la fait une fois pour les huit
    exécutions, ce qui évite aussi que deux exécutions diffèrent par un détail
    d'extraction plutôt que par τ.
    """
    retenus: list[Candidat] = []
    ecartes: list[tuple[str, str]] = []
    for cv_id in split.cv_ids("dev"):
        notes_cv = notes.get(cv_id)
        if not notes_cv:
            ecartes.append((cv_id, "non annoté (D-014)"))
            continue
        if not metrics.ndcg_est_defini(list(notes_cv.values())):
            ecartes.append((cv_id, "toutes ses notes sont nulles : NDCG@5 indéfini"))
            continue
        contenu = text.depuis_pdf(split.cv_path(cv_id))
        segmentation = sections.decouper(contenu)
        retenus.append(
            Candidat(
                cv_id=cv_id,
                texte=contenu,
                extraction=skills.extraire_cv(contenu, dico),
                projets=list(sections.projets(segmentation)),
                domaines=list(
                    education.domaines_de_formation(
                        segmentation.texte_de("formation"), cfg.fichier_education
                    )
                ),
                notes=notes_cv,
            )
        )

    print(f"  CV retenus ({len(retenus)}) : {', '.join(c.cv_id for c in retenus)}")
    for cv_id, raison in ecartes:
        print(f"  écarté — {cv_id} : {raison}")
    if not retenus:
        raise SystemExit("aucun CV de développement annoté : rien à régler.")
    return retenus


# --- balayage ----------------------------------------------------------------


def ndcg_d_un_cv(
    moteur: scoring.Moteur,
    candidat: Candidat,
    offres: list[tuple[str, skills.ExtractionOffre, str, str]],
) -> tuple[float, list[tuple[str, float, float]]]:
    """NDCG@5 d'un CV, et son top 5 (offre, score, note) pour le journal."""
    classement = moteur.classer(
        candidat.extraction,
        candidat.texte,
        offres,
        projets=candidat.projets,
        domaines_cv=candidat.domaines,
    )
    notes_classees = [candidat.notes.get(oid, 0.0) for oid, _ in classement]
    top5 = [
        (oid, round(resultat.score, 4), candidat.notes.get(oid, 0.0))
        for oid, resultat in classement[:5]
    ]
    return metrics.ndcg_at_k(notes_classees), top5


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    cfg = config.charger(gelee=False)
    encodeur = embeddings.Encodeur.charger(cfg)
    dico = skills.Dictionnaire.charger()

    print("ÉTAPE 2 DE LA SECTION 11 — CHOIX DE τ")
    print("=" * 64)
    print(f"  modèle   : {encodeur.nom}")
    print(f"  révision : {encodeur.revision}")
    print(f"  grille   : {cfg.seuils_candidats}  (D-026)")
    print(f"  poids    : {cfg.weights}  (jeu A, initial)")
    print(f"  bornes   : {cfg.calibration}")
    print()

    offres = [
        (
            oid,
            skills.extraire_offre(titre, description, dico, exiger_minimum=False),
            f"{titre}\n{description}",
            domaine,
        )
        for oid, titre, description, domaine in charger_offres()
    ]
    print(f"  offres   : {len(offres)} du corpus (title + description seulement)")

    notes = charger_notes()
    candidats = preparer_candidats(cfg, notes, dico)
    print("  aucun CV de test, aucune annotation de test (garde-fou split.py)")
    print()

    par_tau: dict[float, dict] = {}
    for tau in cfg.seuils_candidats:
        moteur = scoring.Moteur(
            cfg=dataclasses.replace(
                cfg, seuil_semantique=float(tau), version=f"reglage-tau-{tau}"
            ),
            encodeur=encodeur,
            dico=dico,
        )
        par_cv = {}
        for candidat in candidats:
            valeur, top5 = ndcg_d_un_cv(moteur, candidat, offres)
            par_cv[candidat.cv_id] = {"ndcg5": round(valeur, 4), "top5": top5}
        valeurs = [v["ndcg5"] for v in par_cv.values()]
        par_tau[float(tau)] = {
            "moyenne": sum(valeurs) / len(valeurs),
            "mediane": sorted(valeurs)[len(valeurs) // 2],
            "min": min(valeurs),
            "par_cv": par_cv,
        }

    # --- tableau CV par CV (section 21 : « résultats CV par CV ») ------------
    print("NDCG@5, CV PAR CV")
    entetes = "  " + "CV".ljust(9) + "".join(f"{t:>8.2f}" for t in par_tau)
    print(entetes)
    print("  " + "-" * (len(entetes) - 2))
    for candidat in candidats:
        ligne = "  " + candidat.cv_id.ljust(9)
        for donnees in par_tau.values():
            ligne += f"{donnees['par_cv'][candidat.cv_id]['ndcg5']:>8.4f}"
        print(ligne)
    print("  " + "-" * (len(entetes) - 2))
    for nom in ("moyenne", "mediane", "min"):
        print(
            "  "
            + nom.ljust(9)
            + "".join(f"{donnees[nom]:>8.4f}" for donnees in par_tau.values())
        )
    print()

    # --- choix : maximum, égalité -> le τ le plus élevé ----------------------
    meilleure = max(d["moyenne"] for d in par_tau.values())
    # Comparaison à 1e-9 : deux τ peuvent donner le MÊME classement, donc des
    # moyennes égales au bit près. Un `==` sur flottants suffirait ici, mais la
    # tolérance rend la règle d'égalité de la section 11 explicite.
    ex_aequo = [t for t, d in par_tau.items() if abs(d["moyenne"] - meilleure) < 1e-9]
    tau_retenu = max(ex_aequo)

    print(f"  meilleur NDCG@5 moyen : {meilleure:.4f}")
    if len(ex_aequo) > 1:
        print(f"  ex aequo              : {ex_aequo}")
        print("  -> le plus élevé, par la règle de la section 11")
    print(f"  τ RETENU À L'ÉTAPE 2  : {tau_retenu}")
    print()
    print("  CE τ N'EST PAS DÉFINITIF. L'étape 3 contrôle à la main une vingtaine")
    print("  de rapprochements SEMANTIC ; s'il en reste de faux, D-026 impose de")
    print("  prendre le plus petit τ de la grille qui les élimine tous.")

    RESULTATS.mkdir(parents=True, exist_ok=True)
    sortie = RESULTATS / "tau_sweep.json"
    sortie.write_text(
        json.dumps(
            {
                "etape": "section 11, étape 2 — choix de τ",
                "regle_de_selection": "D-029 : NDCG@5 défini (règle de D-022)",
                "cv_retenus": [c.cv_id for c in candidats],
                "offres": len(offres),
                "poids": cfg.weights,
                "calibration": cfg.calibration,
                "modele": {"nom": encodeur.nom, "revision": encodeur.revision},
                "environnement": environnement.decrire(encodeur.revision),
                "par_tau": {str(t): d for t, d in par_tau.items()},
                "tau_retenu_etape2": tau_retenu,
                "ex_aequo": ex_aequo,
                "definitif": False,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"  écrit : {sortie.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

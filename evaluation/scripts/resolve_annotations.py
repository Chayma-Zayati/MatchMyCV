#!/usr/bin/env python3
"""Calcule l'accord inter-annotatrices et consolide les notes de pertinence.

DEUX SORTIES :
  - evaluation/results/kappa.json : accord de Cohen sur les 100 paires doublement
    annotées, pondération quadratique (section 19.3). Le seuil d'alerte est 0,60.
  - evaluation/annotations/relevance.csv : la note retenue pour chacune des 570
    paires, que les métriques consommeront.

RÈGLE DE RÉSOLUTION (section 19.3), appliquée telle quelle :
  écart 0  -> la note
  écart 1  -> la moyenne des deux
  écart >= 2 -> AUCUNE résolution automatique : la paire est signalée et doit être
               discutée jusqu'au consensus, puis la note saisie à la main.

Les notes brutes ne sont jamais écrasées : annotations_A1.csv et annotations_A2.csv
restent intacts, conformément à la section 19.3.

Les 20 paires de calibration sont notées ensemble et EXCLUES du kappa.

Usage :
    python evaluation/scripts/resolve_annotations.py
"""

from __future__ import annotations

import csv
import json
import sys

# La console Windows est en cp1252 par défaut : les accents sortiraient en « ? ».
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pathlib import Path

from sklearn.metrics import cohen_kappa_score

RACINE = Path(__file__).resolve().parents[2]
ANNOT = RACINE / "evaluation" / "annotations"
RESULTATS = RACINE / "evaluation" / "results"

SEUIL_ALERTE = 0.60


class AnnotationIncoherente(ValueError):
    """Levée quand un fichier d'annotation ne peut pas être lu sans perte."""


def lire(nom: str) -> dict[str, dict]:
    """Les lignes d'un fichier d'annotation, indexées par `pair_id`.

    DÉFAUT CORRIGÉ LE 2026-12-02. Cette fonction faisait
    `{r["pair_id"]: r for r in ...}`, ce qui écrasait silencieusement une
    annotation quand un `pair_id` apparaissait deux fois. Le cas s'est produit :
    `annotations_A1.csv` comptait 571 lignes pour 569 identifiants distincts, et
    `relevance.csv` en sortait avec 569 paires sans qu'aucun message ne le dise.
    Une note humaine perdue en silence est exactement ce qu'un journal
    d'annotation ne doit jamais permettre (section 19.3 : « notes brutes toujours
    conservées »).

    Désormais :
      - deux lignes IDENTIQUES sur tous les champs -> signalées, une seule gardée ;
      - deux lignes de MÊME `pair_id` mais de contenu différent -> ERREUR, parce
        que choisir laquelle garder est une décision d'annotation, pas de code.
    """
    chemin = ANNOT / nom
    with chemin.open(encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))

    par_id: dict[str, dict] = {}
    doublons_exacts: list[str] = []
    conflits: list[str] = []
    for r in lignes:
        pid = r["pair_id"]
        if pid not in par_id:
            par_id[pid] = r
        elif par_id[pid] == r:
            doublons_exacts.append(pid)
        else:
            conflits.append(pid)

    if doublons_exacts:
        print(f"  ATTENTION {nom} : {len(doublons_exacts)} ligne(s) en double "
              f"exact, une seule retenue : {sorted(set(doublons_exacts))}")
    if conflits:
        raise AnnotationIncoherente(
            f"{nom} : {len(conflits)} identifiant(s) présents deux fois avec des "
            f"contenus DIFFÉRENTS : {sorted(set(conflits))}. "
            "Choisir laquelle garder est une décision d'annotation. Corrigez le "
            "fichier à la main ; aucun script ne tranchera à votre place."
        )
    return par_id


def main() -> int:
    a1 = lire("annotations_A1.csv")
    a2 = lire("annotations_A2.csv")
    calib = lire("annotations_calibration.csv")

    # --- accord, sur les paires doublement annotées hors calibration -----------
    communes = [p for p in a2 if p in a1 and p not in calib]
    A = [int(a1[p]["score"]) for p in communes]
    B = [int(a2[p]["score"]) for p in communes]

    kappa = {
        "quadratique": round(cohen_kappa_score(A, B, weights="quadratic"), 4),
        "lineaire": round(cohen_kappa_score(A, B, weights="linear"), 4),
        "non_pondere": round(cohen_kappa_score(A, B), 4),
    }
    ecarts: dict[int, int] = {}
    for x, y in zip(A, B):
        d = abs(x - y)
        ecarts[d] = ecarts.get(d, 0) + 1

    print("ACCORD INTER-ANNOTATRICES")
    print(f"  paires doublement annotées : {len(communes)} (calibration exclue)")
    for nom, v in kappa.items():
        print(f"  kappa {nom:12s} : {v}")
    print(f"  seuil d'alerte section 19.3 : {SEUIL_ALERTE}")
    print(f"  verdict : {'OK' if kappa['quadratique'] >= SEUIL_ALERTE else 'ALERTE — revoir le guide'}")
    print("  écarts :", ", ".join(f"{k} point(s) : {v}" for k, v in sorted(ecarts.items())))

    # --- consolidation ---------------------------------------------------------
    lignes = []
    a_discuter = []
    for pair_id, r in a1.items():
        n1 = int(r["score"])
        source = "A1"
        note = float(n1)
        if pair_id in calib:
            note = float(calib[pair_id]["score"])
            source = "calibration (A1+A2 ensemble)"
        elif pair_id in a2:
            n2 = int(a2[pair_id]["score"])
            d = abs(n1 - n2)
            if d == 0:
                source = "A1=A2"
            elif d == 1:
                note = (n1 + n2) / 2
                source = "moyenne A1/A2"
            else:
                source = "À DISCUTER"
                a_discuter.append((pair_id, n1, n2))
        lignes.append(
            {
                "pair_id": pair_id,
                "cv": r["cv"],
                "job": r["job"],
                "split": r["split"],
                "relevance": "" if source == "À DISCUTER" else f"{note:g}",
                "source": source,
            }
        )

    RESULTATS.mkdir(parents=True, exist_ok=True)
    with (RESULTATS / "kappa.json").open("w", encoding="utf-8") as f:
        json.dump(
            {
                "note": (
                    "Accord de Cohen entre les deux annotatrices sur les paires "
                    "doublement annotées, calibration exclue (section 19.3). "
                    "Calculé par evaluation/scripts/resolve_annotations.py."
                ),
                "paires": len(communes),
                "kappa": kappa,
                "seuil_alerte": SEUIL_ALERTE,
                "ecarts": {str(k): v for k, v in sorted(ecarts.items())},
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
        f.write("\n")

    with (ANNOT / "relevance.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["pair_id", "cv", "job", "split", "relevance", "source"])
        w.writeheader()
        w.writerows(lignes)

    print()
    print("CONSOLIDATION")
    sources: dict[str, int] = {}
    for l in lignes:
        sources[l["source"]] = sources.get(l["source"], 0) + 1
    for s, n in sorted(sources.items(), key=lambda kv: -kv[1]):
        print(f"  {n:4d}  {s}")
    if a_discuter:
        print()
        print(f"  {len(a_discuter)} paire(s) à DISCUTER (écart ≥ 2), note laissée vide :")
        for pair_id, n1, n2 in a_discuter:
            print(f"    {pair_id} : A1={n1}  A2={n2}")
    print()
    print("écrit : evaluation/results/kappa.json et evaluation/annotations/relevance.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())

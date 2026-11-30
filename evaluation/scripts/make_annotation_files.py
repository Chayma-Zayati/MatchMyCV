#!/usr/bin/env python3
"""Génère les fichiers d'annotation des paires CV × offre.

TROIS FICHIERS, dans evaluation/annotations/ :
  - annotations_calibration.csv : 20 paires de développement, notées ENSEMBLE par
    les deux annotatrices. Exclues de la mesure d'accord (section 19.3).
  - annotations_A1.csv : toutes les paires, pour l'annotatrice principale.
  - annotations_A2.csv : 100 paires tirées au hasard, pour la seconde annotatrice,
    notées INDÉPENDAMMENT. Ce sont elles qui servent au kappa.

RÈGLES ANTI-FUITE appliquées ici (voir docs/decisions.md, D-015) :
  1. Les colonnes sont : pair_id, cv, job, split, annotator, score, comment.
     AUCUNE colonne de score du moteur, aucune similarité, aucun classement.
  2. Les offres sont désignées par leur identifiant seul. L'annotatrice lit leur
     `description` dans dataset/jobs/. Elle ne lit JAMAIS leurs `gold_skills`.
  3. L'ordre des offres est tiré au hasard pour chaque CV, par hachage SHA-256
     d'une graine fixe : aucun générateur pseudo-aléatoire, donc le tirage se
     reproduit à l'identique.
  4. Le fichier de la seconde annotatrice ne contient que ses 100 paires, sans
     aucune note de la première.

Usage :
    python evaluation/scripts/make_annotation_files.py
    python evaluation/scripts/make_annotation_files.py --essai
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys

# La console Windows est en cp1252 par défaut : les accents sortiraient en « ? ».
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SPLIT = RACINE / "dataset" / "metadata" / "split.json"
OFFRES = RACINE / "dataset" / "jobs"
SORTIE = RACINE / "evaluation" / "annotations"

GRAINE = "matchmycv-annot-2026"
TAILLE_CALIBRATION = 20
TAILLE_DOUBLE = 100

# CV de développement NON annotés, décidés le 2026-11-30 sur leurs fiches et la
# répartition des domaines, sans avoir regardé le moindre score (D-014).
EXCLUS = {
    "SYN-05": "cybersécurité : trop peu d'offres de ce domaine, surtout des 0 et des 1",
    "SYN-06": "mobile : profil proche de SYN-03, et le mobile est représenté au test par CVT-08",
    "SYN-10": "hors domaine : contrôle de robustesse, exclu des moyennes, l'annotation ne mesurerait rien",
}

COLONNES = ["pair_id", "cv", "job", "split", "annotator", "score", "comment"]


def cle(*parts: str) -> str:
    return hashlib.sha256(":".join((GRAINE, *parts)).encode("utf-8")).hexdigest()


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--essai", action="store_true", help="afficher sans rien écrire")
    args = p.parse_args()

    with SPLIT.open(encoding="utf-8") as f:
        split = json.load(f)
    offres = sorted(c.stem for c in OFFRES.glob("JOB-*.json"))

    cvs: list[tuple[str, str]] = []
    for identifiant in split["dev"]:
        if identifiant not in EXCLUS:
            cvs.append((identifiant, "dev"))
    for identifiant in split["test"]:
        if identifiant not in EXCLUS:
            cvs.append((identifiant, "test"))

    # une liste d'offres réordonnée pour CHAQUE CV
    paires: list[dict] = []
    for cv, decoupe in cvs:
        ordre = sorted(offres, key=lambda j: cle(cv, j))
        for rang, job in enumerate(ordre, start=1):
            paires.append(
                {
                    "pair_id": f"{cv}__{job}",
                    "cv": cv,
                    "job": job,
                    "split": decoupe,
                    "annotator": "",
                    "score": "",
                    "comment": "",
                    "_rang": rang,
                }
            )

    # calibration : 20 paires de développement, les plus petits hachages
    dev = [p for p in paires if p["split"] == "dev"]
    calibration = sorted(dev, key=lambda p: cle("calib", p["pair_id"]))[:TAILLE_CALIBRATION]
    ids_calib = {p["pair_id"] for p in calibration}

    # double annotation : 100 paires parmi tout le reste, les deux découpages
    restantes = [p for p in paires if p["pair_id"] not in ids_calib]
    double = sorted(restantes, key=lambda p: cle("double", p["pair_id"]))[:TAILLE_DOUBLE]

    def ecrire(nom: str, lignes: list[dict], annotatrice: str) -> None:
        chemin = SORTIE / nom
        if args.essai:
            return
        SORTIE.mkdir(parents=True, exist_ok=True)
        with chemin.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLONNES)
            w.writeheader()
            for ligne in lignes:
                w.writerow({**{k: ligne[k] for k in COLONNES}, "annotator": annotatrice})

    ecrire("annotations_calibration.csv", calibration, "A1+A2")
    ecrire("annotations_A1.csv", paires, "A1")
    ecrire("annotations_A2.csv", double, "A2")

    print(f"CV annotés        : {len(cvs)}  ({sum(1 for _, d in cvs if d == 'dev')} dev, "
          f"{sum(1 for _, d in cvs if d == 'test')} test)")
    print(f"CV écartés        : {', '.join(sorted(EXCLUS))}")
    print(f"offres            : {len(offres)}")
    print()
    print(f"annotations_calibration.csv : {len(calibration):4d} paires (notées ensemble, hors kappa)")
    print(f"annotations_A1.csv          : {len(paires):4d} paires")
    print(f"annotations_A2.csv          : {len(double):4d} paires (kappa)")
    print()
    print(f"graine : {GRAINE}")
    if args.essai:
        print("mode essai : aucun fichier écrit")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Inscrit le statut synthétique dans les MÉTADONNÉES des CV de test.

Pourquoi les métadonnées et non le texte : `pdfplumber` lit le texte des pages,
pas les métadonnées du fichier. Une mention « CV synthétique » écrite dans le
document se retrouverait donc dans l'extraction et fausserait aussi bien la
reconnaissance des compétences que les embeddings. Placée dans les champs Title,
Subject et Keywords, elle reste invisible pour le pipeline mais identifiable par
quiconque ouvre les propriétés du fichier.

Usage :
    python evaluation/scripts/tag_test_cvs.py
    python evaluation/scripts/tag_test_cvs.py --essai
"""

from __future__ import annotations

import argparse
import sys

# La console Windows est en cp1252 par défaut : les accents sortiraient en « ? ».
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pathlib import Path

from pypdf import PdfReader, PdfWriter

RACINE = Path(__file__).resolve().parents[2]
DOSSIER = RACINE / "dataset" / "cvs" / "test"

SUJET = (
    "CV synthétique de test — document fictif généré pour le projet de recherche "
    "MatchMyCV (PFA Master 1, ISIMM). Ne correspond à aucune personne réelle. "
    "Ne contient aucune donnée personnelle."
)
MOTS_CLES = "CV synthétique; données fictives; jeu de test; MatchMyCV; recherche"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--essai", action="store_true", help="afficher sans rien écrire")
    args = p.parse_args()

    fichiers = sorted(DOSSIER.glob("CVT-*.pdf"))
    if not fichiers:
        print(f"aucun CVT-*.pdf dans {DOSSIER}")
        return 1

    for chemin in fichiers:
        identifiant = chemin.stem
        lecteur = PdfReader(str(chemin))
        ecrivain = PdfWriter()
        for page in lecteur.pages:
            ecrivain.add_page(page)
        ecrivain.add_metadata(
            {
                "/Title": f"{identifiant} — CV synthétique (document fictif)",
                "/Subject": SUJET,
                "/Keywords": MOTS_CLES,
                "/Author": "MatchMyCV — jeu de données de test",
                "/Creator": "MatchMyCV",
            }
        )
        print(f"{identifiant} : {len(lecteur.pages)} page(s)")
        if not args.essai:
            with chemin.open("wb") as f:
                ecrivain.write(f)

    print()
    print(f"{len(fichiers)} fichier(s) {'à étiqueter' if args.essai else 'étiquetés'}")
    if args.essai:
        print("mode essai : aucun fichier modifié")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Contrôle les gold_skills des offres du corpus.

Vérifie, pour chaque fichier dataset/jobs/JOB-*.json :
  - que chaque identifiant de gold_skills existe bien dans ai-engine/data/skills.yaml ;
  - qu'aucune compétence ne figure à la fois en required et en preferred ;
  - qu'aucun doublon n'apparaît à l'intérieur d'une même liste ;
  - signale les offres dont les gold_skills sont encore vides.

Une faute de frappe (« springboot » au lieu de « spring-boot ») fausserait
silencieusement le F1 de la section 22 : la compétence compterait comme un faux
négatif sans que rien ne le signale.

Usage :
    python evaluation/scripts/check_gold_ids.py

Code de sortie : 0 si tout va bien, 1 si au moins une erreur a été trouvée.
Les offres vides ne sont pas des erreurs tant que l'annotation n'est pas finie.
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import yaml

# La console Windows est en cp1252 par défaut : les accents sortiraient en « ? ».
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parents[2]
SKILLS = RACINE / "ai-engine" / "data" / "skills.yaml"
OFFRES = RACINE / "dataset" / "jobs"


def charger_identifiants() -> set[str]:
    with SKILLS.open(encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    return {s["id"] for s in doc["skills"]}


def main() -> int:
    ids = charger_identifiants()
    erreurs = 0
    vides = []

    for chemin in sorted(glob.glob(str(OFFRES / "JOB-*.json"))):
        nom = Path(chemin).name
        with open(chemin, encoding="utf-8") as f:
            offre = json.load(f)
        gold = offre.get("gold_skills") or {}
        requis = gold.get("required", [])
        souhaites = gold.get("preferred", [])

        if not requis and not souhaites:
            vides.append(nom)
            continue

        problemes = []

        inconnus = [s for s in requis + souhaites if s not in ids]
        if inconnus:
            problemes.append(f"identifiants inconnus : {', '.join(sorted(set(inconnus)))}")

        communs = set(requis) & set(souhaites)
        if communs:
            problemes.append(f"à la fois required et preferred : {', '.join(sorted(communs))}")

        for libelle, liste in (("required", requis), ("preferred", souhaites)):
            doublons = {s for s in liste if liste.count(s) > 1}
            if doublons:
                problemes.append(f"doublons dans {libelle} : {', '.join(sorted(doublons))}")

        if problemes:
            erreurs += 1
            print(f"ERREUR  {nom}")
            for p in problemes:
                print(f"          {p}")
        else:
            print(f"OK      {nom}  ({len(requis)} required, {len(souhaites)} preferred)")

    print()
    print(f"{len(ids)} identifiants dans skills.yaml")
    if vides:
        print(f"{len(vides)} offre(s) sans gold_skills : {', '.join(vides)}")
    print(f"{erreurs} offre(s) en erreur")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())

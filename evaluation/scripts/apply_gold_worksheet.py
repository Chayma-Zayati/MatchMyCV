#!/usr/bin/env python3
"""Injecte la feuille de travail remplie dans les gold_skills des offres.

Lit evaluation/gold/gold_worksheet.md, convertit les termes écrits à la main en
identifiants canoniques de ai-engine/data/skills.yaml, et écrit le résultat dans
les fichiers dataset/jobs/JOB-*.json.

RÉPARTITION DES RÔLES — à ne pas confondre :
  - le JUGEMENT reste humain : qu'est-ce qui est une compétence, est-elle requise
    ou souhaitée, qu'est-ce qui est une condition plutôt qu'une compétence ;
  - la RECHERCHE de l'identifiant est mécanique et revient à ce script.

Le script ne devine jamais : si un terme ne correspond à aucun alias connu, il
l'affiche et n'écrit rien pour cette offre. À toi d'ajouter l'entrée à skills.yaml
(règle C5 : uniquement une technologie NOMMÉE) ou de corriger le terme.

Usage :
    python evaluation/scripts/apply_gold_worksheet.py --essai     # n'écrit rien
    python evaluation/scripts/apply_gold_worksheet.py --annotateur A1
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

import yaml

# La console Windows est en cp1252 par défaut : les accents sortiraient en « ? ».
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parents[2]
SKILLS = RACINE / "ai-engine" / "data" / "skills.yaml"
FEUILLE = RACINE / "evaluation" / "gold" / "gold_worksheet.md"
OFFRES = RACINE / "dataset" / "jobs"

CHAMPS_CONDITIONS = {
    "conditions.education_levels": "education_levels",
    "conditions.education_fields": "education_fields",
    "conditions.min_experience_years": "min_experience_years",
    "conditions.seniority": "seniority",
    "conditions.languages": "languages",
    "conditions.other": "other",
}


def normaliser(texte: str) -> str:
    """Minuscules, accents retirés, espaces resserrés — pour comparer des alias."""
    sans_accent = "".join(
        c for c in unicodedata.normalize("NFKD", texte) if not unicodedata.combining(c)
    )
    return re.sub(r"\s+", " ", sans_accent).strip().lower()


def index_alias() -> dict[str, str]:
    """Associe chaque alias normalisé à son identifiant canonique."""
    with SKILLS.open(encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    index: dict[str, str] = {}
    for entree in doc["skills"]:
        index[normaliser(entree["id"])] = entree["id"]
        for liste in ("aliases", "aliases_cs"):
            for alias in entree.get(liste) or []:
                index[normaliser(str(alias))] = entree["id"]
    return index


def lire_feuille() -> dict[str, dict[str, str]]:
    """Découpe la feuille en blocs {JOB-xx: {champ: valeur brute}}."""
    texte = FEUILLE.read_text(encoding="utf-8")
    blocs: dict[str, dict[str, str]] = {}
    morceaux = re.split(r"^---8<--- (\S+)\s*$", texte, flags=re.MULTILINE)
    # morceaux = [avant, id1, corps1, id2, corps2, ...]
    for i in range(1, len(morceaux) - 1, 2):
        identifiant, corps = morceaux[i], morceaux[i + 1]
        if not identifiant.startswith("JOB-"):
            continue
        champs: dict[str, str] = {}
        for ligne in corps.splitlines():
            m = re.match(r"^([a-z_.]+):(.*)$", ligne.strip())
            if m:
                champs[m.group(1)] = m.group(2).strip()
        blocs[identifiant] = champs
    return blocs


def decouper(valeur: str) -> list[str]:
    return [v.strip() for v in valeur.split(",") if v.strip()]


def convertir(termes: list[str], index: dict[str, str]) -> tuple[list[str], list[str]]:
    ids, inconnus = [], []
    for terme in termes:
        identifiant = index.get(normaliser(terme))
        if identifiant is None:
            inconnus.append(terme)
        elif identifiant not in ids:
            ids.append(identifiant)
    return ids, inconnus


def parser_langues(valeur: str) -> list[dict]:
    """« en B2, fr » -> [{"lang": "en", "level": "B2"}, {"lang": "fr", "level": None}]"""
    sortie = []
    for item in decouper(valeur):
        parts = item.split()
        niveau = parts[1].upper() if len(parts) > 1 else None
        sortie.append({"lang": parts[0].lower(), "level": niveau})
    return sortie


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--annotateur", default="A1")
    p.add_argument("--essai", action="store_true", help="afficher sans rien écrire")
    args = p.parse_args()

    index = index_alias()
    blocs = lire_feuille()
    aujourdhui = date.today().isoformat()

    ecrites, ignorees, en_erreur = 0, 0, 0

    for identifiant, champs in sorted(blocs.items()):
        if champs.get("statut", "a-faire") != "fait":
            ignorees += 1
            continue

        requis, inc_r = convertir(decouper(champs.get("required", "")), index)
        souhaites, inc_p = convertir(decouper(champs.get("preferred", "")), index)
        inconnus = inc_r + inc_p

        if inconnus:
            en_erreur += 1
            print(f"ERREUR  {identifiant} : termes introuvables -> {', '.join(inconnus)}")
            continue

        communs = set(requis) & set(souhaites)
        if communs:
            en_erreur += 1
            print(f"ERREUR  {identifiant} : à la fois required et preferred -> {', '.join(sorted(communs))}")
            continue

        chemin = OFFRES / f"{identifiant}.json"
        with chemin.open(encoding="utf-8") as f:
            offre = json.load(f)

        offre["gold_skills"] = {
            "required": requis,
            "preferred": souhaites,
            "annotated_by": args.annotateur,
            "annotated_at": aujourdhui,
        }

        conditions = offre.get("gold_conditions") or {}
        for champ_feuille, champ_json in CHAMPS_CONDITIONS.items():
            brut = champs.get(champ_feuille, "")
            if champ_json == "languages":
                conditions[champ_json] = parser_langues(brut)
            elif champ_json == "min_experience_years":
                conditions[champ_json] = int(brut) if brut.isdigit() else None
            elif champ_json == "seniority":
                conditions[champ_json] = brut or None
            else:
                conditions[champ_json] = decouper(brut)
        offre["gold_conditions"] = conditions

        note = champs.get("notes", "")
        if note:
            ancienne = offre.get("notes", "")
            marque = "ANNOTATION GOLD :"
            if marque not in ancienne:
                offre["notes"] = f"{marque} {note} — {ancienne}".strip()

        print(f"OK      {identifiant}  ({len(requis)} required, {len(souhaites)} preferred)")
        if not args.essai:
            with chemin.open("w", encoding="utf-8") as f:
                json.dump(offre, f, ensure_ascii=False, indent=2)
                f.write("\n")
        ecrites += 1

    print()
    print(f"{ecrites} offre(s) {'à écrire' if args.essai else 'écrites'}, "
          f"{ignorees} encore à faire, {en_erreur} en erreur")
    if args.essai:
        print("mode essai : aucun fichier modifié")
    return 1 if en_erreur else 0


if __name__ == "__main__":
    sys.exit(main())

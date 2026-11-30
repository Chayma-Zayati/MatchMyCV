#!/usr/bin/env python3
"""Injecte la feuille des compétences des CV de test dans cv_skills_gold.json.

RÉPARTITION DES RÔLES (docs/decisions.md, D-015) :
  - le JUGEMENT est humain : quels termes du CV sont des compétences ;
  - la RECHERCHE de l'identifiant canonique est mécanique et revient à ce script.

CE QUE LE SCRIPT NE FAIT JAMAIS : deviner. Un terme absent du dictionnaire est
AFFICHÉ et laissé de côté, jamais remplacé par un terme proche que le dictionnaire
connaîtrait. C'est à l'annotatrice de lui donner un identifiant à la main, ou de
décider qu'il n'en a pas — auquel cas il reste un faux négatif, et c'est
précisément ce que le F1 de QR3 doit révéler.

Le dictionnaire n'est JAMAIS enrichi à partir d'un CV de test (section 5.3).

Usage :
    python evaluation/scripts/apply_cv_gold_worksheet.py --essai
    python evaluation/scripts/apply_cv_gold_worksheet.py --annotateur A1
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata

# La console Windows est en cp1252 par défaut : les accents sortiraient en « ? ».
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from datetime import date
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[2]
SKILLS = RACINE / "ai-engine" / "data" / "skills.yaml"
FEUILLE = RACINE / "evaluation" / "gold" / "cv_gold_worksheet.md"
SORTIE = RACINE / "evaluation" / "gold" / "cv_skills_gold.json"
SPLIT = RACINE / "dataset" / "metadata" / "split.json"


def normaliser(texte: str) -> str:
    sans_accent = "".join(
        c for c in unicodedata.normalize("NFKD", texte) if not unicodedata.combining(c)
    )
    return re.sub(r"\s+", " ", sans_accent).strip().lower()


def index_alias() -> dict[str, str]:
    with SKILLS.open(encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    index: dict[str, str] = {}
    for e in doc["skills"]:
        index[normaliser(e["id"])] = e["id"]
        for liste in ("aliases", "aliases_cs"):
            for alias in e.get(liste) or []:
                index[normaliser(str(alias))] = e["id"]
    return index


def lire_feuille() -> dict[str, dict]:
    texte = FEUILLE.read_text(encoding="utf-8")
    blocs: dict[str, dict] = {}
    morceaux = re.split(r"^---8<--- (\S+)\s*$", texte, flags=re.MULTILINE)
    for i in range(1, len(morceaux) - 1, 2):
        cid, corps = morceaux[i], morceaux[i + 1]
        if not cid.startswith("CVT-"):
            continue
        # Le bloc est un vrai document YAML entre ```yaml et ``` : on le lit comme
        # tel, sinon les lignes « - … » de `notes` seraient prises pour des
        # compétences. `skills` et `notes` acceptent une liste ou une chaîne.
        # La clôture ``` peut être indentée : on la tolère.
        fence = re.search(r"```ya?ml\s*\n(.*?)\n[ \t]*```", corps, flags=re.DOTALL)
        if not fence:
            if "```yaml" in corps or "```yml" in corps:
                print(f"BLOC NON FERMÉ  {cid} : il manque les ``` de fin après `notes`")
            else:
                print(f"BLOC ABSENT     {cid} : pas de bloc ```yaml")
            continue
        try:
            doc = yaml.safe_load(fence.group(1)) or {}
        except yaml.YAMLError as e:
            print(f"YAML INVALIDE dans {cid} : {e}")
            continue

        def en_liste(valeur) -> list[str]:
            if valeur is None:
                return []
            if isinstance(valeur, str):
                return [v.strip() for v in valeur.split(",") if v.strip()]
            return [str(v).strip() for v in valeur if str(v).strip()]

        blocs[cid] = {
            "termes": en_liste(doc.get("skills")),
            # Termes lus dans le CV puis écartés comme NON-compétences : outils
            # d'équipe, métriques, formulations trop vagues. Ils sont conservés
            # pour l'analyse d'erreurs (section 21) mais n'entrent dans AUCUN
            # calcul : les faire compter créerait des faux négatifs artificiels,
            # puisque l'extracteur n'a aucune raison de les trouver.
            "non_skills": en_liste(doc.get("non_skills")),
            "notes": " ".join(en_liste(doc.get("notes"))),
            "statut": str(doc.get("statut", "a-faire")),
        }
    return blocs


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--annotateur", default="A1")
    p.add_argument("--essai", action="store_true", help="afficher sans rien écrire")
    args = p.parse_args()

    index = index_alias()
    blocs = lire_feuille()
    with SPLIT.open(encoding="utf-8") as f:
        attendus = json.load(f)["test"]

    sortie: dict[str, dict] = {}
    total_inconnus: list[tuple[str, str]] = []
    total_fusions: list[tuple[str, str, list[str]]] = []

    for cid in attendus:
        bloc = blocs.get(cid)
        if not bloc or not bloc["termes"]:
            print(f"VIDE    {cid}")
            continue

        ids: list[str] = []
        vus: dict[str, list[str]] = {}
        inconnus: list[str] = []
        for terme in bloc["termes"]:
            ident = index.get(normaliser(terme))
            if ident is None:
                inconnus.append(terme)
                continue
            vus.setdefault(ident, []).append(terme)
            if ident not in ids:
                ids.append(ident)

        for ident, termes in vus.items():
            if len(termes) > 1:
                total_fusions.append((cid, ident, termes))
        for t in inconnus:
            total_inconnus.append((cid, t))

        sortie[cid] = {
            "skills": ids,
            "unresolved_terms": inconnus,
            "non_skills": bloc["non_skills"],
            "annotated_by": args.annotateur,
            "annotated_at": date.today().isoformat(),
            "notes": bloc["notes"],
        }
        marque = "OK     " if not inconnus else "À VOIR "
        print(f"{marque} {cid} : {len(ids)} identifiants, {len(inconnus)} terme(s) non résolu(s)")

    if total_fusions:
        print()
        print("TERMES FUSIONNÉS (plusieurs graphies, un seul identifiant) :")
        for cid, ident, termes in total_fusions:
            print(f"  {cid} : {' + '.join(termes)}  ->  {ident}")

    if total_inconnus:
        print()
        print("TERMES NON RÉSOLUS — le script ne devine pas, à toi de trancher :")
        for cid, terme in total_inconnus:
            print(f"  {cid} : « {terme} »")
        print()
        print("  Trois choix pour chacun :")
        print("   1. c'est une compétence que le dictionnaire ignore -> laisse-le ici,")
        print("      il restera un faux négatif mesuré par QR3 ;")
        print("   2. tu l'as écrit autrement que dans le CV -> corrige la feuille ;")
        print("   3. ce n'est pas une compétence (outil d'équipe, niveau, mot vague)")
        print("      -> retire-le de la feuille.")
        print("  N'ajoute RIEN à skills.yaml à partir d'un CV de test (section 5.3).")

    if not args.essai:
        SORTIE.parent.mkdir(parents=True, exist_ok=True)
        doc = {
            "note": (
                "Compétences de référence des CV de TEST, écrites à la main avant toute "
                "exécution de l'extracteur (sections 22 et 24). Mesure principale de QR3. "
                "`skills` contient les identifiants canoniques ; `unresolved_terms` les "
                "termes lus dans le CV qu'aucun alias du dictionnaire ne reconnaît : ce "
                "sont des faux négatifs attendus, à ne PAS corriger en enrichissant "
                "skills.yaml (section 5.3)."
            ),
            "cvs": sortie,
        }
        with SORTIE.open("w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write("\n")

    print()
    print(f"{len(sortie)} / {len(attendus)} CV traités")
    if args.essai:
        print("mode essai : aucun fichier écrit")
    return 0


if __name__ == "__main__":
    sys.exit(main())

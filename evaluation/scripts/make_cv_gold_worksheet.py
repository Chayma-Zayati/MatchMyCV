#!/usr/bin/env python3
"""Génère la feuille de travail des compétences de référence des CV de test.

Produit evaluation/gold/cv_gold_worksheet.md : un bloc vide par CV de test.

CE QUE CETTE FEUILLE NE CONTIENT PAS, ET POURQUOI (docs/decisions.md, D-015) :
  - Pas le texte des CV. Sept des douze CV sont sur deux colonnes : le texte
    extrait mélange les colonnes et ne reflète donc pas ce que lit un humain.
    L'annotatrice ouvre le PDF lui-même.
  - Pas la moindre sortie de l'extracteur : ni compétence détectée, ni suggestion,
    ni surlignage. La référence doit être un jugement humain indépendant du moteur,
    sans quoi le F1 de QR3 ne mesure plus rien.

Usage :
    python evaluation/scripts/make_cv_gold_worksheet.py
"""

from __future__ import annotations

import json
import sys

# La console Windows est en cp1252 par défaut : les accents sortiraient en « ? ».
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
META = RACINE / "dataset" / "cvs" / "test" / "test_cvs_metadata.json"
SORTIE = RACINE / "evaluation" / "gold" / "cv_gold_worksheet.md"

ENTETE = """# Feuille de travail — compétences de référence des CV de test

Destination : `evaluation/gold/cv_skills_gold.json` (section 22 de la spécification du projet).
C'est la mesure **principale** de QR3 : quelle part des erreurs de classement vient
de l'extraction plutôt que du moteur.

## Avant de commencer

**Ouvre le PDF, pas un texte extrait.** Cette feuille ne contient volontairement
aucun texte de CV : sept des douze sont sur deux colonnes, et l'extraction
automatique en mélange l'ordre. Tu dois lire ce qu'un humain lit.

**N'exécute l'extracteur sur aucun CVT tant que `cv_skills_gold.json` n'est pas
commité.** Si un outil te montre une extraction ou un score sur un CVT avant cela,
arrête-toi et consigne-le dans `docs/decisions.md`.

## Comment remplir

- Écris les termes **exactement comme ils apparaissent dans le CV** : ne corrige
  ni l'orthographe, ni la casse, ni les espaces, ni les abréviations. Le script
  les convertira en identifiants canoniques. Cette feuille ne donne volontairement
  aucun exemple de technologie, pour ne pas influencer ta lecture.
- Un terme que le dictionnaire ne connaît pas est **signalé, jamais supprimé ni
  remplacé**. C'est toi qui décides alors de son identifiant, à la main. Ce sont
  précisément les faux négatifs que QR3 doit révéler.
- **Le dictionnaire ne change pas** à cause de ce que tu lis ici (section 5.3).
- Une compétence citée dans un projet compte autant qu'une compétence listée.
- Les diplômes, langues, années d'expérience et savoir-être ne sont **pas** des
  compétences (section 14).
- Ne touche pas aux lignes `---8<---` : elles délimitent les blocs pour le script.
- Passe `statut: a-faire` à `statut: fait` quand un CV est terminé.

"""


def main() -> int:
    with META.open(encoding="utf-8") as f:
        meta = json.load(f)

    lignes = [ENTETE]
    for cv in meta["cvs"]:
        colonnes = {"two-column": "deux colonnes", "single": "une colonne", "mixed": "mixte"}
        lignes.append(f"\n---8<--- {cv['id']}\n")
        lignes.append(f"## {cv['id']} — {cv['profile']}\n")
        lignes.append(
            f"*{cv['lang']} · mise en page {colonnes.get(cv['layout'], cv['layout'])} · "
            f"`dataset/cvs/test/{cv['id']}.pdf`*\n"
        )
        if cv["layout"] == "two-column":
            lignes.append("> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.\n")
        lignes.append("```yaml\nstatut: a-faire\nskills:\nnotes:\n```\n")
    lignes.append("\n---8<--- FIN\n")

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text("".join(lignes), encoding="utf-8")

    deux = sum(1 for c in meta["cvs"] if c["layout"] == "two-column")
    print(f"{len(meta['cvs'])} CV dans la feuille, dont {deux} sur deux colonnes")
    print("écrit dans", SORTIE.relative_to(RACINE))
    return 0


if __name__ == "__main__":
    sys.exit(main())

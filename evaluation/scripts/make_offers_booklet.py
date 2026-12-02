#!/usr/bin/env python3
"""Produit un livret de lecture des 30 offres, pour l'annotation.

Sans lui, noter une paire oblige à ouvrir un fichier JSON par offre : 570 fois.

CE QUE LE LIVRET NE CONTIENT PAS (docs/decisions.md, D-015) :
  - pas de `gold_skills` ni de `gold_conditions` : l'annotatrice note sur la
    DESCRIPTION, jamais sur la vérité terrain ;
  - pas de `collection_notes` : elles contiennent mes analyses de collecte, qui
    influenceraient la lecture ;
  - aucune sortie de l'extracteur, aucun score.

Usage :
    python evaluation/scripts/make_offers_booklet.py
"""

from __future__ import annotations

import json
import sys

# La console Windows est en cp1252 par défaut : les accents sortiraient en « ? ».
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
OFFRES = RACINE / "dataset" / "jobs"
SORTIE = RACINE / "evaluation" / "annotations" / "livret_offres.md"

ENTETE = """# Livret des 30 offres — lecture pour l'annotation

Garde ce fichier ouvert à côté du CV et du tableau de notation.
Utilise `Ctrl+F` et l'identifiant de l'offre (`JOB-14`) pour y aller directement.

## L'échelle, à relire souvent

> **Quel niveau de pertinence est justifié par les informations explicitement
> présentes dans ce CV, au regard des exigences de cette offre ?**

| Note | Repère |
|---|---|
| **0** | Domaine différent, aucune exigence principale présente |
| **1** | Quelques éléments transférables, exigences principales absentes |
| **2** | Partie importante présente, plusieurs exigences essentielles absentes |
| **3** | Majorité des exigences importantes + projet ou formation pertinente |
| **4** | Exigences principales couvertes + projets ou contexte directement liés |

**Pertinente = note ≥ 3.** C'est ce seuil qui décide des P@5 et R@5.

## Les sept règles

1. Ne **jamais déduire** une compétence absente. Docker n'implique pas Kubernetes.
2. **Proche n'est pas présent.** Angular ≠ React.
3. **Requis avant souhaité.**
4. **Ignorer** : localisation, durée, rémunération, qualités personnelles, langue du CV.
5. **Ne pas pénaliser** l'absence d'expérience professionnelle.
6. Les **conditions d'éligibilité** — niveau de diplôme, années d'expérience,
   séniorité, niveau de langue — **ne modifient pas la note**.
7. Hésitation entre deux notes → **la plus basse**, et écris « hésitation » dans
   la colonne `comment`.

## Méthode

Travaille **CV par CV**, jamais paire par paire : lis le CV une fois, puis note
ses 30 offres d'affilée. Le tableau est déjà trié ainsi, et l'ordre des offres
change à chaque CV pour éviter l'effet de position.

Sessions de 45 minutes au plus. Les premières paires sont lentes, le rythme
double après deux ou trois CV.

---
"""


def main() -> int:
    offres = []
    for chemin in sorted(OFFRES.glob("JOB-*.json")):
        with chemin.open(encoding="utf-8") as f:
            offres.append(json.load(f))

    parties = [ENTETE]
    parties.append("\n## Sommaire\n\n")
    for o in offres:
        parties.append(f"- **{o['id']}** — {o['title']}  ·  *{o['domain']}*\n")
    parties.append("\n---\n")

    for o in offres:
        parties.append(f"\n## {o['id']} — {o['title']}\n\n")
        parties.append(f"*{o['company']}  ·  {o.get('location') or 'lieu non précisé'}  ·  ")
        parties.append(f"domaine {o['domain']}  ·  {o['language']}*\n\n")
        parties.append("```text\n")
        parties.append(o["description"].replace("```", "'''"))
        parties.append("\n```\n")

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text("".join(parties), encoding="utf-8")

    # garde-fou : rien de la vérité terrain ne doit avoir fuité
    texte = SORTIE.read_text(encoding="utf-8")
    for interdit in ("gold_skills", "gold_conditions", "collection_notes"):
        if interdit in texte:
            print(f"ALERTE : « {interdit} » présent dans le livret")
            return 1

    print(f"{len(offres)} offres, {len(texte)} caractères")
    print("écrit dans", SORTIE.relative_to(RACINE))
    print("contrôle : aucune vérité terrain dans le livret")
    return 0


if __name__ == "__main__":
    sys.exit(main())

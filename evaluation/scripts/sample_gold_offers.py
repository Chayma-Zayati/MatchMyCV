#!/usr/bin/env python3
"""Tire l'échantillon d'offres pour la rédaction des gold_skills.

Plan de sondage : STRATIFIÉ PAR DOMAINE.
  1. une offre par domaine au minimum ;
  2. les places restantes aux domaines les plus fournis.

Dans chaque domaine, les offres sont ordonnées par sha256("graine:id") et la
première est retenue. Il n'y a AUCUN générateur pseudo-aléatoire : le résultat est
identique en Python et en JavaScript, et reproductible à l'infini.

Pourquoi stratifié : le corpus compte 11 domaines pour 30 offres. Un tirage simple
de même taille laissait data, frontend et reseaux sans aucune offre, ce qui aurait
empêché de dire quoi que ce soit du F1 d'extraction sur ces domaines. Voir
docs/decisions.md, D-012.

Usage :
    python evaluation/scripts/sample_gold_offers.py
    python evaluation/scripts/sample_gold_offers.py --taille 15 --verifier

--verifier ne réécrit rien : il recalcule le tirage et le compare au fichier
existant. Utile pour prouver la reproductibilité.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

# La console Windows est en cp1252 par défaut : les accents sortiraient en « ? ».
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parents[2]
OFFRES = RACINE / "dataset" / "jobs"
SORTIE = RACINE / "evaluation" / "gold" / "gold_offers_sample.json"

GRAINE = "matchmycv-gold-2026"
TAILLE = 12
TIRE_LE = "2026-11-30"


def cle(identifiant: str, graine: str) -> str:
    return hashlib.sha256(f"{graine}:{identifiant}".encode("utf-8")).hexdigest()


def charger_offres() -> list[dict]:
    offres = []
    for chemin in sorted(OFFRES.glob("JOB-*.json")):
        with chemin.open(encoding="utf-8") as f:
            offres.append(json.load(f))
    return offres


def tirer(offres: list[dict], graine: str, taille: int) -> tuple[list[str], list[str]]:
    par_domaine: dict[str, list[str]] = defaultdict(list)
    for o in offres:
        par_domaine[o["domain"]].append(o["id"])
    for d in par_domaine:
        par_domaine[d].sort(key=lambda i: cle(i, graine))

    echantillon = [par_domaine[d][0] for d in sorted(par_domaine)]

    restants: list[str] = []
    for _, ids in sorted(par_domaine.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        restants.extend(ids[1:])
    for identifiant in restants:
        if len(echantillon) >= taille:
            break
        echantillon.append(identifiant)

    simple = sorted(
        sorted((o["id"] for o in offres), key=lambda i: cle(i, graine))[:taille]
    )
    return sorted(echantillon), simple


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--graine", default=GRAINE)
    p.add_argument("--taille", type=int, default=TAILLE)
    p.add_argument("--verifier", action="store_true", help="comparer sans réécrire")
    args = p.parse_args()

    offres = charger_offres()
    echantillon, simple = tirer(offres, args.graine, args.taille)

    if args.verifier:
        if not SORTIE.exists():
            print("ERREUR : aucun tirage existant à vérifier.")
            return 1
        with SORTIE.open(encoding="utf-8") as f:
            ancien = json.load(f)["offres"]
        identique = ancien == echantillon
        print("tirage recalculé :", ", ".join(echantillon))
        print("tirage enregistré :", ", ".join(ancien))
        print("IDENTIQUE" if identique else "DIFFÉRENT — le tirage n'est pas reproductible")
        return 0 if identique else 1

    doc = {
        "note": (
            "Échantillon d'offres retenues pour la rédaction des gold_skills, si la voie "
            "du sous-ensemble est choisie plutôt que les 30 offres. "
            "Voir docs/decisions.md, D-012."
        ),
        "plan_de_sondage": (
            "STRATIFIÉ PAR DOMAINE : une offre par domaine au minimum, puis les places "
            "restantes aux domaines les plus fournis. Dans chaque domaine, les offres sont "
            'ordonnées par sha256("graine:id") et la première est retenue. Aucun générateur '
            "pseudo-aléatoire : le résultat est identique en Python et en JavaScript, et "
            "reproductible à l'infini."
        ),
        "pourquoi_stratifie": (
            "Un tirage simple de même taille laissait data, frontend et reseaux sans aucune "
            "offre. Le corpus compte 11 domaines pour 30 offres : sans stratification, les "
            "domaines à une ou deux offres sortent souvent vides et le F1 ne dit rien à leur "
            "sujet. Le tirage simple est conservé ci-dessous pour la traçabilité."
        ),
        "graine": args.graine,
        "taille": args.taille,
        "total_offres": len(offres),
        "tire_le": TIRE_LE,
        "tire_avant_toute_lecture": True,
        "offres": echantillon,
        "tirage_simple_ecarte": simple,
    }
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    with SORTIE.open("w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")

    par_dom: dict[str, int] = defaultdict(int)
    for o in offres:
        if o["id"] in echantillon:
            par_dom[o["domain"]] += 1
    print("échantillon :", ", ".join(echantillon))
    print("domaines couverts :", len(par_dom), "/", len({o["domain"] for o in offres}))
    print("écrit dans", SORTIE.relative_to(RACINE))
    return 0


if __name__ == "__main__":
    sys.exit(main())

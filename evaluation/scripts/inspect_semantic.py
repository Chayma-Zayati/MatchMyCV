"""Étape 3 de la section 11 : inspecter les rapprochements SEMANTIC.

À QUOI SERT CE SCRIPT, ET À QUOI IL NE SERT PAS
===============================================
Il **liste** les rapprochements que la branche SEMANTIC produit à un τ donné, avec
leur similarité et le nombre de paires concernées. Il ne juge rien : c'est
l'étudiante qui décide lesquels sont faux, et la colonne `verdict` de la feuille
produite reste à remplir à la main.

LA RÈGLE DE D-026, FIXÉE AVANT TOUTE MESURE
===========================================
- Est **faux** un rapprochement **sans lien de sens** : `aws` ← `UML`.
- Deux compétences **proches** ne sont **pas** une erreur : `github` ← `gitlab`
  est précisément ce que SEMANTIC doit capturer. « Proche n'est pas présent »
  (section 19.2) s'adresse aux annotatrices, pas au moteur — confondre les deux
  viderait la branche sémantique et perdrait QR1 d'avance.
- S'il reste des faux rapprochements au τ retenu à l'étape 2, on prend **le plus
  petit τ de la grille qui les élimine tous**.

Cette règle a été écrite avant d'avoir vu un seul résultat, pour que la
correction ne soit pas choisie en fonction du score qu'elle produit.

    py evaluation/scripts/inspect_semantic.py --tau 0.55
"""

from __future__ import annotations

import argparse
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
    embeddings,
    scoring,
    skills,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tune_threshold import charger_notes, charger_offres, preparer_candidats  # noqa: E402

RESULTATS = RACINE / "evaluation" / "results"


def _verdicts_existants(feuille: Path, journal: Path) -> dict[tuple[str, str], tuple[str, str]]:
    """Relit les verdicts déjà saisis, dans le CSV comme dans le JSON.

    Les deux fichiers sont lus parce que les verdicts ont été saisis une fois
    dans le JSON (2026-12-05) : perdre un jugement humain parce qu'il a été
    écrit dans le mauvais des deux fichiers serait absurde. Le CSV est la
    feuille officielle, donc il gagne en cas de désaccord.
    """
    trouves: dict[tuple[str, str], tuple[str, str]] = {}
    if journal.exists():
        try:
            contenu = json.loads(journal.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            contenu = {}
        for x in contenu.get("rapprochements", []):
            if x.get("verdict"):
                trouves[(x["job_skill"], x["cv_skill"])] = (
                    x["verdict"], x.get("commentaire", "") or ""
                )
    if feuille.exists():
        with feuille.open(encoding="utf-8-sig", newline="") as f:
            for l in csv.DictReader(f):
                if l.get("verdict"):
                    trouves[(l["job_skill"], l["cv_skill"])] = (
                        l["verdict"], l.get("commentaire", "") or ""
                    )
    return trouves


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parseur = argparse.ArgumentParser()
    parseur.add_argument(
        "--tau", type=float, required=True,
        help="le τ à inspecter (celui retenu à l'étape 2)",
    )
    parseur.add_argument(
        "--limite", type=int, default=0,
        help="n'afficher que les N rapprochements les plus fréquents (0 = tous)",
    )
    args = parseur.parse_args()

    cfg = config.charger(gelee=False)
    if args.tau not in cfg.seuils_candidats:
        raise SystemExit(
            f"τ = {args.tau} n'est pas dans la grille {cfg.seuils_candidats}. "
            "D-026 a figé cette grille avant toute mesure : inspecter un τ hors "
            "grille reviendrait à l'étendre après avoir vu les résultats."
        )

    encodeur = embeddings.Encodeur.charger(cfg)
    dico = skills.Dictionnaire.charger()
    moteur = scoring.Moteur(
        cfg=dataclasses.replace(cfg, seuil_semantique=args.tau),
        encodeur=encodeur,
        dico=dico,
    )

    offres = [
        (
            oid,
            skills.extraire_offre(titre, description, dico, exiger_minimum=False),
            f"{titre}\n{description}",
            domaine,
        )
        for oid, titre, description, domaine in charger_offres()
    ]
    candidats = preparer_candidats(cfg, charger_notes(), dico)

    # (compétence de l'offre, compétence du CV) -> similarités observées
    appariements: dict[tuple[str, str], list[float]] = defaultdict(list)
    exemples: dict[tuple[str, str], str] = {}

    for candidat in candidats:
        for oid, extraction, texte, domaine in offres:
            resultat = moteur.apparier(
                candidat.extraction,
                candidat.texte,
                extraction,
                texte,
                projets=candidat.projets,
                domaines_cv=candidat.domaines,
            )
            for comp in resultat.skills:
                if comp.label != scoring.SEMANTIC:
                    continue
                cle = (comp.job_skill, comp.cv_skill or "?")
                appariements[cle].append(comp.similarity or 0.0)
                exemples.setdefault(cle, f"{candidat.cv_id} x {oid}")

    print()
    print(f"RAPPROCHEMENTS SEMANTIC À τ = {args.tau}")
    print("=" * 72)
    print(f"  paires CV x offre examinées : {len(candidats) * len(offres)}")
    print(f"  rapprochements distincts    : {len(appariements)}")
    print(f"  occurrences totales         : {sum(len(v) for v in appariements.values())}")
    print()

    lignes = sorted(
        (
            {
                "job_skill": job_skill,
                "cv_skill": cv_skill,
                "similarite": round(max(sims), 4),
                "occurrences": len(sims),
                "exemple": exemples[(job_skill, cv_skill)],
            }
            for (job_skill, cv_skill), sims in appariements.items()
        ),
        key=lambda d: (-d["occurrences"], -d["similarite"]),
    )

    affichees = lignes[: args.limite] if args.limite else lignes
    print(f"  {'compétence offre':<24} {'<- compétence CV':<24} {'sim':>7} {'occ':>5}")
    print("  " + "-" * 68)
    for ligne in affichees:
        print(
            f"  {ligne['job_skill']:<24} {ligne['cv_skill']:<24} "
            f"{ligne['similarite']:>7.4f} {ligne['occurrences']:>5}"
        )

    # --- feuille à remplir à la main ----------------------------------------
    # Les verdicts DÉJÀ ÉCRITS sont relus et reportés : ce sont des jugements
    # humains, le seul contenu de ce dossier qu'une exécution ne peut pas
    # reproduire. Le 2026-12-05, les 101 verdicts avaient été saisis dans le
    # `.json` — que ce script réécrit sans sommation — et une relance les aurait
    # perdus. Ils sont désormais préservés dans les deux fichiers.
    RESULTATS.mkdir(parents=True, exist_ok=True)
    feuille = RESULTATS / f"semantic_tau_{args.tau}.csv"
    deja = _verdicts_existants(feuille, RESULTATS / f"semantic_tau_{args.tau}.json")
    if deja:
        print()
        print(f"  {len(deja)} verdicts déjà saisis : relus et conservés.")
    for ligne in lignes:
        verdict, commentaire = deja.get((ligne["job_skill"], ligne["cv_skill"]), ("", ""))
        ligne["verdict"], ligne["commentaire"] = verdict, commentaire

    with feuille.open("w", encoding="utf-8-sig", newline="") as f:
        ecrivain = csv.writer(f)
        ecrivain.writerow(
            ["job_skill", "cv_skill", "similarite", "occurrences", "exemple", "verdict", "commentaire"]
        )
        for ligne in lignes:
            ecrivain.writerow(
                [
                    ligne["job_skill"], ligne["cv_skill"], ligne["similarite"],
                    ligne["occurrences"], ligne["exemple"],
                    ligne["verdict"], ligne["commentaire"],
                ]
            )

    journal = RESULTATS / f"semantic_tau_{args.tau}.json"
    journal.write_text(
        json.dumps(
            {
                "tau": args.tau,
                "cv": [c.cv_id for c in candidats],
                "offres": len(offres),
                "rapprochements": lignes,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print()
    print(f"  feuille à remplir : {feuille.relative_to(RACINE)}")
    print(f"  journal complet   : {journal.relative_to(RACINE)}")
    print()
    print("  COLONNE `verdict` À REMPLIR À LA MAIN : `ok` (lien de sens, même")
    print("  lointain) ou `faux` (aucun lien de sens). Rappel de D-026 :")
    print("  `github` <- `gitlab` est OK, `aws` <- `UML` est FAUX.")
    print("  S'il reste un `faux`, prendre le plus petit τ qui l'élimine.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

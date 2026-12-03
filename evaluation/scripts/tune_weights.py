"""Étape 4 de la section 11 : choisir le jeu de poids (A, B ou C).

LES RÈGLES, FIXÉES AVANT LA MESURE
==================================
- **Trois jeux seulement**, écrits dans la section 11 :
    A = 60/20/10/10   (initial)
    B = 70/15/5/10    (compétences dominantes)
    C = 50/25/10/15   (plus de poids au contexte)
  Pas de recherche automatique, pas de grille (section 11, dernière ligne).
- **Critère** : le NDCG@5 moyen, comme pour τ.
- **Égalité, ou absence de gain net : on garde A** et on le documente
  (section 11, étape 4 ; D-020). A est le jeu initial : le remplacer demande une
  raison mesurée, pas un écart de troisième décimale.
- **Sur quels CV** : les 7 CV retenus par D-029, les mêmes qu'à l'étape 2.
- **τ est déjà fixé** et vient de `config/matching.yaml` : l'étape 4 ne le
  rouvre pas. Régler τ et les poids ensemble serait une recherche sur 24
  combinaisons, donc bien plus de surapprentissage que ce que 7 CV supportent.

    py evaluation/scripts/tune_weights.py
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "ai-engine"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from matching_engine import (  # noqa: E402
    config,
    embeddings,
    environnement,
    metrics,
    scoring,
    skills,
)
from tune_threshold import (  # noqa: E402
    charger_notes,
    charger_offres,
    ndcg_d_un_cv,
    preparer_candidats,
)

RESULTATS = RACINE / "evaluation" / "results"

#: Les trois jeux de la section 11. L'ordre compte : A d'abord, puisque c'est
#: celui qu'on garde en cas d'égalité.
JEUX: dict[str, dict[str, float]] = {
    "A": {"skills": 0.60, "projects": 0.20, "education": 0.10, "global": 0.10},
    "B": {"skills": 0.70, "projects": 0.15, "education": 0.05, "global": 0.10},
    "C": {"skills": 0.50, "projects": 0.25, "education": 0.10, "global": 0.15},
}

#: Écart de NDCG@5 moyen en dessous duquel on considère qu'il n'y a pas de gain
#: net et qu'on garde A. Fixé AVANT la mesure : 0,005, soit un dixième de l'écart
#: que la correction de τ a coûté (0,052). En dessous, l'écart est du même ordre
#: que le bruit d'un seul CV sur sept, et la section 11 préfère alors A.
GAIN_MINIMAL = 0.005


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    cfg = config.charger(gelee=False)
    encodeur = embeddings.Encodeur.charger(cfg)
    dico = skills.Dictionnaire.charger()

    print("ÉTAPE 4 DE LA SECTION 11 — CHOIX DU JEU DE POIDS")
    print("=" * 64)
    print(f"  τ        : {cfg.seuil_semantique}  (fixé à l'étape 3, D-031 — non rouvert ici)")
    print(f"  bornes   : {cfg.calibration}")
    print(f"  gain minimal pour quitter A : {GAIN_MINIMAL}")
    print()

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
    print()

    par_jeu: dict[str, dict] = {}
    for nom, poids in JEUX.items():
        moteur = scoring.Moteur(
            cfg=dataclasses.replace(cfg, weights=dict(poids), version=f"reglage-poids-{nom}"),
            encodeur=encodeur,
            dico=dico,
        )
        par_cv = {}
        for candidat in candidats:
            valeur, top5 = ndcg_d_un_cv(moteur, candidat, offres)
            par_cv[candidat.cv_id] = {"ndcg5": round(valeur, 4), "top5": top5}
        valeurs = [v["ndcg5"] for v in par_cv.values()]
        par_jeu[nom] = {
            "poids": poids,
            "moyenne": sum(valeurs) / len(valeurs),
            "mediane": sorted(valeurs)[len(valeurs) // 2],
            "min": min(valeurs),
            "par_cv": par_cv,
        }

    # --- tableau CV par CV --------------------------------------------------
    print("NDCG@5, CV PAR CV")
    entete = "  " + "CV".ljust(9) + "".join(f"{nom:>12}" for nom in JEUX)
    print(entete)
    print("  " + "-" * (len(entete) - 2))
    for candidat in candidats:
        ligne = "  " + candidat.cv_id.ljust(9)
        for nom in JEUX:
            ligne += f"{par_jeu[nom]['par_cv'][candidat.cv_id]['ndcg5']:>12.4f}"
        print(ligne)
    print("  " + "-" * (len(entete) - 2))
    for cle in ("moyenne", "mediane", "min"):
        print("  " + cle.ljust(9) + "".join(f"{par_jeu[n][cle]:>12.4f}" for n in JEUX))
    print()
    for nom in JEUX:
        p = par_jeu[nom]["poids"]
        print(
            f"  {nom} = {p['skills']:.2f}/{p['projects']:.2f}/"
            f"{p['education']:.2f}/{p['global']:.2f}"
        )
    print()

    # --- décision -----------------------------------------------------------
    moyenne_a = par_jeu["A"]["moyenne"]
    meilleur = max(par_jeu, key=lambda n: par_jeu[n]["moyenne"])
    gain = par_jeu[meilleur]["moyenne"] - moyenne_a

    print(f"  A                      : {moyenne_a:.4f}")
    print(f"  meilleur jeu mesuré    : {meilleur} ({par_jeu[meilleur]['moyenne']:.4f})")
    print(f"  gain sur A             : {gain:+.4f}")

    if meilleur == "A" or gain < GAIN_MINIMAL:
        retenu = "A"
        raison = (
            "A est conservé : le meilleur jeu ne le dépasse pas de "
            f"{GAIN_MINIMAL} de NDCG@5 moyen, seuil fixé avant la mesure. Avec "
            "7 CV, un écart de cet ordre est du même ordre que l'influence d'un "
            "seul CV, et la section 11 préfère alors le jeu initial."
        )
    else:
        retenu = meilleur
        raison = (
            f"{meilleur} dépasse A de {gain:.4f} de NDCG@5 moyen, au-delà du seuil "
            f"de {GAIN_MINIMAL} fixé avant la mesure."
        )
    print()
    print(f"  JEU RETENU : {retenu}")
    print(f"  {raison}")

    RESULTATS.mkdir(parents=True, exist_ok=True)
    sortie = RESULTATS / "weights_sweep.json"
    sortie.write_text(
        json.dumps(
            {
                "etape": "section 11, étape 4 — choix des poids",
                "tau": cfg.seuil_semantique,
                "calibration": cfg.calibration,
                "regle_de_selection_cv": "D-029 : NDCG@5 défini (règle de D-022)",
                "cv_retenus": [c.cv_id for c in candidats],
                "offres": len(offres),
                "gain_minimal": GAIN_MINIMAL,
                "modele": {"nom": encodeur.nom, "revision": encodeur.revision},
                "environnement": environnement.decrire(encodeur.revision),
                "par_jeu": par_jeu,
                "jeu_retenu": retenu,
                "raison": raison,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"  écrit : {sortie.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

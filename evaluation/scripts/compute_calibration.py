#!/usr/bin/env python3
"""Étape 1 de la section 11 : les quatre bornes de calibration.

CE QUE FAIT CE SCRIPT
=====================
Il mesure deux distributions de similarités cosinus sur le **développement
uniquement**, et en tire les centiles 5 et 95 :

    (a_global, b_global)  sur  CV entier     x  offre entière
    (a_proj,   b_proj)    sur  projet        x  offre entière

Bornes SÉPARÉES : décision D-019. Les deux distributions sont d'échelles
différentes — un CV entier face à une offre entière met en regard deux textes
longs et hétérogènes, un projet face à une offre deux textes courts et ciblés.
Des bornes communes écraseraient l'une des deux échelles et videraient
S_projects de son pouvoir de discrimination.

NOTE DU 2026-12-09, sur les mots « entier » ci-dessus. Ils décrivent ce qu'on
DONNE à encoder — tout le texte du CV d'un côté, un seul projet de l'autre — et
à ce titre ils restent justes : c'est bien cette différence d'échelle qui
justifie D-019. Ils ne décrivent PAS ce que le modèle lit : §31 mesure depuis le
2026-12-05 qu'il tronque à 128 tokens en silence. Les bornes publiées dans
`frozen.yaml` sont donc les centiles de similarités calculées sur des textes
tronqués — ce sont les bonnes valeurs pour le moteur évalué, mais elles ne
décrivent pas la distribution qu'on croyait mesurer. Aucun calcul n'est modifié
ici : ce serait toucher à ce qui a produit la configuration gelée.

POURQUOI CALIBRER
=================
Les similarités cosinus d'un modèle de phrases ne s'étalent pas sur [0, 1] :
elles se concentrent dans une bande étroite. Sans calibration, S_global et
S_projects vaudraient tous à peu près la même chose pour toutes les offres et ne
changeraient aucun classement, alors qu'ils pèsent 0,30 ensemble. cal(s) étire
la bande observée sur [0, 1].

ANTI-FUITE
==========
Aucun CV de test n'est lu. Le garde-fou de `split.py` refuse par construction, et
le journal d'accès le prouve. Aucune annotation n'est lue non plus : les bornes
sont des centiles de similarités, ils ne dépendent d'aucune note humaine. Les
**dix** CV de développement sont utilisés, y compris SYN-05, SYN-06 et SYN-10
que D-014 exclut de l'ANNOTATION : la section 5.3 dit qu'ils restent utilisables
pour le développement, et une distribution de similarités n'a pas besoin de
notes.

Usage :
    python evaluation/scripts/compute_calibration.py            # mesure et affiche
    python evaluation/scripts/compute_calibration.py --ecrire   # ecrit aussi dans
                                                                # config/matching.yaml
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "ai-engine"))

from matching_engine import (  # noqa: E402
    config,
    embeddings,
    environnement,
    sections,
    split,
    text,
)

OFFRES = sorted((RACINE / "dataset" / "jobs").glob("JOB-*.json"))
RESULTATS = RACINE / "evaluation" / "results"

#: Section 9.5 : centiles 5 et 95.
CENTILE_BAS, CENTILE_HAUT = 5, 95


def charger_offres() -> list[tuple[str, str]]:
    """(identifiant, texte) de chaque offre du corpus.

    Le texte est `title` + `description`, et RIEN d'autre : ni `gold_skills`, ni
    `gold_conditions`, ni `notes` (section 6.3).
    """
    sortie = []
    for chemin in OFFRES:
        o = json.loads(chemin.read_text(encoding="utf-8"))
        sortie.append((o["id"], text.normaliser(f"{o['title']}\n{o['description']}")))
    return sortie


def resume(nom: str, valeurs: np.ndarray) -> dict:
    a = float(np.percentile(valeurs, CENTILE_BAS))
    b = float(np.percentile(valeurs, CENTILE_HAUT))
    print(f"  {nom}")
    print(f"    paires        : {len(valeurs)}")
    print(f"    min / max     : {valeurs.min():.4f} / {valeurs.max():.4f}")
    print(f"    moyenne       : {valeurs.mean():.4f}   écart-type : {valeurs.std():.4f}")
    print(f"    centile {CENTILE_BAS:2d}    : {a:.4f}   <- a")
    print(f"    médiane       : {float(np.median(valeurs)):.4f}")
    print(f"    centile {CENTILE_HAUT:2d}    : {b:.4f}   <- b")
    print(f"    largeur b - a : {b - a:.4f}")
    return {
        "paires": len(valeurs),
        "min": round(float(valeurs.min()), 4),
        "max": round(float(valeurs.max()), 4),
        "moyenne": round(float(valeurs.mean()), 4),
        "ecart_type": round(float(valeurs.std()), 4),
        "mediane": round(float(np.median(valeurs)), 4),
        "a": round(a, 4),
        "b": round(b, 4),
    }


def main() -> int:
    parseur = argparse.ArgumentParser()
    parseur.add_argument(
        "--ecrire", action="store_true",
        help="écrit les quatre bornes dans config/matching.yaml",
    )
    args = parseur.parse_args()

    cfg = config.charger(gelee=False)
    encodeur = embeddings.Encodeur.charger(cfg)
    offres = charger_offres()

    print("ÉTAPE 1 DE LA SECTION 11 — BORNES DE CALIBRATION")
    print("=" * 56)
    print(f"  modèle   : {encodeur.nom}")
    print(f"  révision : {encodeur.revision}")
    print(f"  offres   : {len(offres)} (corpus, origin CORPUS)")

    cv_dev = split.cv_ids("dev")
    print(f"  CV       : {len(cv_dev)} de développement — {', '.join(cv_dev)}")
    print("  aucun CV de test n'est lu (garde-fou split.py)")
    print()

    vecteurs_offres = encodeur.encoder([t for _, t in offres])

    sim_global: list[float] = []
    sim_projets: list[float] = []
    details: dict[str, dict] = {}

    for cv_id in cv_dev:
        contenu = text.depuis_pdf(split.cv_path(cv_id))
        segmentation = sections.decouper(contenu)
        liste_projets = sections.projets(segmentation)

        v_cv = encodeur.encoder_un(contenu)
        cos_cv = encodeur.cosinus_matrice(v_cv.reshape(1, -1), vecteurs_offres)[0]
        sim_global.extend(float(x) for x in cos_cv)

        if liste_projets:
            v_proj = encodeur.encoder(list(liste_projets))
            cos_proj = encodeur.cosinus_matrice(v_proj, vecteurs_offres)
            sim_projets.extend(float(x) for x in cos_proj.ravel())

        details[cv_id] = {
            "projets": len(liste_projets),
            "segmentation_fiable": segmentation.est_fiable,
            "cos_cv_offre_min": round(float(cos_cv.min()), 4),
            "cos_cv_offre_max": round(float(cos_cv.max()), 4),
        }

    print("DISTRIBUTIONS MESURÉES")
    g = resume("CV entier x offre entière  (a_global, b_global)", np.array(sim_global))
    print()
    p = resume("projet x offre entière     (a_proj, b_proj)", np.array(sim_projets))

    print()
    print("LECTURE")
    print(f"  Les deux distributions sont-elles d'échelles différentes ?")
    print(f"    moyennes : global {g['moyenne']:.4f}  vs  projets {p['moyenne']:.4f}")
    print(f"    largeurs : global {g['b']-g['a']:.4f}  vs  projets {p['b']-p['a']:.4f}")
    if abs(g["moyenne"] - p["moyenne"]) < 0.02 and abs(
        (g["b"] - g["a"]) - (p["b"] - p["a"])
    ) < 0.02:
        print("    -> très proches : D-019 (bornes séparées) ne change presque rien ici,")
        print("       à signaler au rapport plutôt qu'à passer sous silence.")
    else:
        print("    -> nettement différentes : D-019 est justifiée par la mesure.")

    bornes = {
        "a_global": g["a"], "b_global": g["b"],
        "a_proj": p["a"], "b_proj": p["b"],
    }
    print()
    print("BORNES RETENUES (centiles 5 et 95 du développement)")
    for cle, v in bornes.items():
        print(f"  {cle:9s} = {v}")

    env = environnement.decrire(encodeur.revision)
    RESULTATS.mkdir(parents=True, exist_ok=True)
    (RESULTATS / "calibration.json").write_text(
        json.dumps(
            {
                "note": (
                    "Étape 1 de la section 11. Centiles 5 et 95 des similarités "
                    "cosinus mesurées sur les 10 CV de DÉVELOPPEMENT et les 30 "
                    "offres du corpus. Bornes séparées : décision D-019. Aucun CV "
                    "de test n'est lu, aucune annotation n'intervient."
                ),
                "modele": {"nom": encodeur.nom, "revision": encodeur.revision},
                "environnement": env,
                "cv_developpement": cv_dev,
                "offres": len(offres),
                "distribution_global": g,
                "distribution_projets": p,
                "bornes": bornes,
                "par_cv": details,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print()
    print("écrit : evaluation/results/calibration.json")

    if args.ecrire:
        _ecrire_bornes(bornes)
        print("écrit : config/matching.yaml (quatre bornes)")
    else:
        print("config/matching.yaml NON modifié — relancer avec --ecrire pour l'écrire.")
    return 0


def _ecrire_bornes(bornes: dict[str, float]) -> None:
    """Remplace les quatre `null` de config/matching.yaml par les valeurs mesurées.

    On réécrit ligne à ligne plutôt que de re-sérialiser le YAML : une
    re-sérialisation perdrait tous les commentaires du fichier, qui portent les
    justifications des décisions.
    """
    chemin = RACINE / "config" / "matching.yaml"
    lignes = chemin.read_text(encoding="utf-8").splitlines(keepends=True)
    sortie: list[str] = []
    for ligne in lignes:
        nue = ligne.strip()
        remplacee = False
        for cle, valeur in bornes.items():
            if nue.startswith(f"{cle}:"):
                indentation = ligne[: len(ligne) - len(ligne.lstrip())]
                commentaire = ligne.split("#", 1)[1].rstrip("\r\n") if "#" in ligne else ""
                fin = "\r\n" if ligne.endswith("\r\n") else "\n"
                suffixe = f"    #{commentaire}" if commentaire else ""
                sortie.append(f"{indentation}{cle}: {valeur}{suffixe}{fin}")
                remplacee = True
                break
        if not remplacee:
            sortie.append(ligne)
    chemin.write_text("".join(sortie), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())

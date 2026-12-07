"""Lance la suite Java dans un conteneur Maven, contre `db` et `ai`.

POURQUOI UN SCRIPT ET PLUS UNE RECETTE
--------------------------------------
La recette de `docs/architecture/plan-backend.md` est une ligne de commande de
vingt arguments, et elle a déjà été fausse une fois : elle ne copiait pas
`dataset/schema/`, donc `DomainesOffreTest` échouait sur un fichier absent.
Elle avait été écrite avant ce test. Une recette que l'on recopie à la main
dérive de ce qu'elle doit lancer ; un script, non.

DEUX RAISONS DE PLUS, DEPUIS LE 2026-12-07
------------------------------------------
1. La suite Java parle au service `ai`. Si ce conteneur tourne sur une image
   **périmée**, les tests échouent en nommant la mauvaise cause — c'est ce qui
   a coûté une heure le 2026-12-06, l'échec désignant une compétence alors que
   le conteneur avait neuf heures de retard. Le script vérifie l'étiquette des
   images AVANT de lancer quoi que ce soit, et passe l'empreinte attendue à
   `ImageAiAJourTest`, qui la revérifie par `GET /health`.
2. Les sources sont **copiées** dans le conteneur, jamais montées en bind :
   un bind mount expose le système de fichiers de l'hôte, donc le faux positif
   de Kaspersky s'y applique encore et supprime le fichier de classe.

    py -3 backend/scripts/tests_java.py
    py -3 backend/scripts/tests_java.py -- -Dtest=ImageAiAJourTest

Prérequis : `docker compose up -d db ai`, et `POSTGRES_PASSWORD` dans `.env`.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "ai-engine" / "scripts"))

from empreinte import empreinte  # noqa: E402
from tests_image import docker, verifier_les_etiquettes  # noqa: E402

RESEAU = "matchmycv_interne"
IMAGE_MAVEN = "maven:3.9-eclipse-temurin-21"

# Ce que le conteneur doit recevoir. La liste est ICI et non dans une phrase de
# documentation : c'est elle qui avait oublié `dataset/schema/`.
#
# Rien n'est monté : tout est copié de `/depot` (lecture seule) vers `/travail`.
COPIES = [
    "mkdir -p /travail/backend /travail/ai-engine/data /travail/config"
    " /travail/database /travail/dataset/cvs /travail/dataset/schema"
    " /travail/frontend/src/api",
    "cp -r /depot/backend/src /depot/backend/pom.xml /travail/backend/",
    "cp /depot/ai-engine/data/*.yaml /travail/ai-engine/data/",
    "cp /depot/config/*.yaml /travail/config/",
    "cp -r /depot/database/migrations /depot/database/seeds /travail/database/",
    "cp -r /depot/dataset/cvs/synthetic /travail/dataset/cvs/",
    "cp /depot/dataset/schema/*.json /travail/dataset/schema/",
    # Les types du front, lus par `ContratTypeScriptTest` : le miroir ecrit a la
    # main de D-044 n'avait aucun garde-fou. Ajoute en meme temps que le test,
    # pour ne pas repeter l'oubli de `dataset/schema/`.
    "cp /depot/frontend/src/api/types.ts /travail/frontend/src/api/",
]


def mot_de_passe() -> str:
    """Lu dans `.env`, jamais écrit ni affiché (section 27)."""
    fichier = RACINE / ".env"
    if fichier.is_file():
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            if ligne.startswith("POSTGRES_PASSWORD="):
                return ligne.split("=", 1)[1].strip().strip("\"'")
    valeur = os.environ.get("POSTGRES_PASSWORD", "")
    if not valeur:
        raise SystemExit("POSTGRES_PASSWORD introuvable : voir .env.example")
    return valeur


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--sans-verifier-les-images",
        action="store_true",
        help="ne vérifie pas les étiquettes (diagnostic seulement)",
    )
    analyseur.add_argument("arguments", nargs="*", help="arguments passés à mvn (après --)")
    options = analyseur.parse_args()

    courante = empreinte()
    print(f"empreinte de ai-engine/ : {courante}")

    exe = docker()
    if not options.sans_verifier_les_images:
        code = verifier_les_etiquettes(exe, courante)
        if code != 0:
            return code

    mvn = ["mvn", "-B", "-ntp", "test", *options.arguments]
    script = " && ".join([*COPIES, "cd /travail/backend", " ".join(mvn)])

    commande = [
        exe, "run", "--rm",
        "--network", RESEAU,
        "-v", f"{RACINE.as_posix()}:/depot:ro",
        "-v", f"{Path.home().as_posix()}/.m2:/root/.m2",
        "-e", "MATCHMYCV_DB_URL=jdbc:postgresql://db:5432/matchmycv",
        "-e", "MATCHMYCV_AI_URL=http://ai:8000",
        "-e", "POSTGRES_USER=matchmycv",
        "-e", f"POSTGRES_PASSWORD={mot_de_passe()}",
        "-e", "MATCHMYCV_CV_STORAGE=/travail/cvs",
        # LE GARDE-FOU, côté Java. `ImageAiAJourTest` ÉCHOUE si cette variable
        # est absente : la conditionner le rendrait muet exactement quand on
        # oublie de la passer.
        "-e", f"MATCHMYCV_EMPREINTE_ATTENDUE={courante}",
        IMAGE_MAVEN,
        "sh", "-c", script,
    ]

    # Le mot de passe ne doit pas apparaître dans la sortie (section 27).
    print("$ docker run --rm --network " + RESEAU + " ... " + " ".join(mvn), flush=True)
    return subprocess.run(commande, cwd=RACINE).returncode


if __name__ == "__main__":
    raise SystemExit(main())

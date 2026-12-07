"""Deux garde-fous qui refusent de laisser la suite mentir sur ce qu'elle teste.

POURQUOI CE FICHIER EXISTE
--------------------------
Le 2026-12-06, deux silences ont été constatés le même jour.

1. **Une image périmée.** Un test Java a échoué en nommant une compétence
   (`JOB-102 / docker`) alors que le code était juste : le conteneur `ai`
   tournait depuis neuf heures, donc sur l'image d'avant la modification. Le
   test avait raison, c'est l'environnement qui mentait.
2. **Une suite qui rétrécit.** Les tests de `ai-tests` sont **intégrés à
   l'image**, pas montés. Reconstruire la cible `ai` ne reconstruit pas
   `ai-tests` : la suite a tourné sur 28 tests au lieu de 33, et n'a rien dit.

Consigner ces deux pièges ne suffisait pas : le matin de la soutenance,
personne ne pensera à reconstruire les deux cibles. Les garde-fous ci-dessous
font **échouer la collecte** plutôt que de laisser passer une suite dont on ne
sait pas sur quoi elle a tourné.

Ils échouent à la COLLECTE, et c'est voulu : un garde-fou qui serait un test
parmi les autres pourrait être désélectionné par un `-k`, c'est-à-dire
exactement par la situation qu'il doit détecter.

Les messages d'erreur sont écrits SANS ACCENTS, contrairement au reste de la
documentation du projet. Ce n'est pas un relâchement : la console Windows est
en cp1252 et rendait « IMAGE PÉRIMÉE » en mojibake, c'est-à-dire qu'un message
destiné à être lu sous pression devenait illisible.
"""

from __future__ import annotations

import os

import pytest

# -----------------------------------------------------------------------------
# Garde-fou 1 — l'image n'est pas périmée
# -----------------------------------------------------------------------------
# `MATCHMYCV_EMPREINTE_IMAGE` est GRAVÉE dans l'image par le Dockerfile ; elle
# dit sur quel contenu de `ai-engine/` l'image a été construite.
# `MATCHMYCV_EMPREINTE_ATTENDUE` est fournie À L'EXÉCUTION par
# `ai-engine/scripts/tests_image.py`, qui la calcule sur l'hôte au moment du
# lancement. Les deux doivent coïncider.
GRAVEE = "MATCHMYCV_EMPREINTE_IMAGE"
ATTENDUE = "MATCHMYCV_EMPREINTE_ATTENDUE"

# Docker crée ce fichier dans tout conteneur. Il faut un signal INDÉPENDANT de
# l'empreinte, et c'est la première version du garde-fou qui l'a montré : testé
# en vrai sur les images de la veille, il n'a rien dit. Celles-ci avaient été
# construites avant l'argument, donc sans empreinte gravée — et « pas
# d'empreinte » était alors lu comme « on tourne sur les fichiers du dépôt ».
# Autrement dit, l'image la plus périmée de toutes, celle d'avant le garde-fou,
# était la seule qu'il laissait passer. Vu en le provoquant, pas en le relisant.
MARQUEUR_CONTENEUR = "/.dockerenv"

# -----------------------------------------------------------------------------
# Garde-fou 2 — la suite n'a pas rétréci
# -----------------------------------------------------------------------------
# Plancher du nombre de tests collectés pour une exécution de la suite
# ENTIÈRE. Ce n'est pas « le nombre exact » : ajouter des tests le fait monter
# sans rien casser, en retirer silencieusement le fait échouer. À relever à la
# main quand la suite grandit durablement, jamais à baisser pour faire passer
# une exécution — baisser le plancher, c'est supprimer le garde-fou.
PLANCHER = 525


def _manquant(cle: str) -> bool:
    return not os.environ.get(cle, "").strip()


def _suite_entiere(config: pytest.Config) -> bool:
    """Vrai si l'on demande toute la suite, et non une sélection.

    Le plancher ne vaut que pour une exécution complète : `-k test_le_score`
    collecte légitimement une poignée de tests, et faire échouer ce cas-là
    rendrait le garde-fou pénible, donc contourné.
    """
    if config.option.keyword or config.option.markexpr:
        return False
    # Un argument qui désigne un FICHIER ou un test précis est une sélection ;
    # un dossier, non. C'est pourquoi le plancher s'applique aussi bien à
    # `pytest ai-engine/tests/` qu'à `cd ai-engine && pytest tests/`.
    for argument in config.args:
        normalise = argument.replace("\\", "/")
        if "::" in normalise or normalise.endswith(".py"):
            return False
    return True


def pytest_collection_finish(session: pytest.Session) -> None:
    config = session.config

    gravee = os.environ.get(GRAVEE, "").strip()
    dans_un_conteneur = os.path.exists(MARQUEUR_CONTENEUR)

    # Hors conteneur, on tourne sur les fichiers du dépôt eux-mêmes : le piège
    # n'existe pas et il n'y a rien à vérifier.
    if dans_un_conteneur:
        if not gravee:
            raise pytest.UsageError(
                "Tests lances dans un conteneur dont l'image ne declare AUCUNE "
                "empreinte.\n"
                "Image construite sans EMPREINTE_AI_ENGINE, ou anterieure au "
                "garde-fou -- donc perimee par construction.\n"
                "  py -3 ai-engine/scripts/tests_image.py"
            )

        if _manquant(ATTENDUE):
            raise pytest.UsageError(
                "Tests lances DANS une image sans empreinte attendue.\n"
                f"  image construite sur : {gravee}\n"
                f"  {ATTENDUE} : absente\n"
                "Sans elle, on ne peut pas savoir si l'image est a jour, et une "
                "execution dont on ignore le code teste ne prouve rien.\n"
                "Lancer via :  py -3 ai-engine/scripts/tests_image.py"
            )

        attendue = os.environ[ATTENDUE].strip()
        if gravee != attendue:
            raise pytest.UsageError(
                "IMAGE PERIMEE -- reconstruire `ai` ET `ai-tests`.\n"
                f"  image construite sur `ai-engine/` = {gravee}\n"
                f"  depot actuel                      = {attendue}\n"
                "Les tests de `ai-tests` sont integres a l'image, pas montes : "
                "reconstruire `ai` seul ne les met pas a jour.\n"
                "  py -3 ai-engine/scripts/tests_image.py"
            )

    # `len(session.items)` et NON `session.testscollected` : pytest n'affecte
    # cet attribut qu'APRES ce hook, donc il vaut encore 0 ici. Defaut constate
    # a la premiere execution du garde-fou, qui a declare une suite complete
    # retrecie a zero -- au moins la preuve qu'il se declenche.
    collectes = len(session.items)
    if _suite_entiere(config) and collectes < PLANCHER:
        raise pytest.UsageError(
            "SUITE RETRECIE -- moins de tests que le plancher attendu.\n"
            f"  collectes : {collectes}\n"
            f"  plancher  : {PLANCHER}\n"
            "Une suite qui maigrit sans rien dire est un silence de la meme "
            "nature qu'une image perimee. Causes habituelles : une image non "
            "reconstruite, un fichier de tests absent de l'image, ou une "
            "erreur de collecte masquee.\n"
            "Si la suite a VRAIMENT retreci pour une bonne raison, relever le "
            "plancher dans ai-engine/tests/conftest.py -- jamais l'inverse."
        )

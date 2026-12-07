# =============================================================================
# FastAPI + moteur gelé — image du service `ai`
# =============================================================================
# Contexte de construction : la RACINE du dépôt (voir docker-compose.yml), parce
# que le moteur a besoin de `config/` et de `ai-engine/data/`, qui sont hors de
# `ai-engine/app/`.
#
# DEUX ÉCARTS ASSUMÉS AVEC LA SPÉCIFICATION, à signaler dans le rapport
# ---------------------------------------------------------------------
# 1. La section 15 annonce « FastAPI (Python 3.11) ». L'image utilise
#    **Python 3.14**, la version qui a produit les résultats du rapport
#    (`environment.python: 3.14.0` dans `config/frozen.yaml`). Faire tourner la
#    démonstration sur un autre interpréteur que celui de l'évaluation
#    ajouterait une source d'écart sans aucun bénéfice, alors que la
#    reproductibilité est précisément ce que le gel protège. `requirements.txt`
#    est épinglé pour cette version.
# 2. `torch` est installé depuis l'index **CPU** de PyTorch. La VERSION reste
#    2.11.0, celle du gel ; seule la variante du paquet change (pas de CUDA :
#    l'image passe de plusieurs gigaoctets à une taille tenable, et aucun GPU
#    n'intervient dans ce projet). Conséquence honnête : la bibliothèque
#    numérique sous-jacente n'est pas forcément identique à celle de la machine
#    d'évaluation, donc des écarts en virgule flottante de l'ordre de 10⁻⁹
#    restent possibles — c'est exactement la réserve que la section 25 impose de
#    signaler, et la mesure du 2026-12-05 montre que l'écart le plus serré entre
#    deux scores consécutifs vaut 1,38·10⁻⁵, soit 2 766 fois ce bruit : aucun
#    classement ne peut basculer.
# =============================================================================

FROM python:3.14-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/hf

WORKDIR /srv

# --- dépendances ------------------------------------------------------------
# Copiées seules et en premier : une modification du code ne réinstalle pas
# torch, qui est de loin l'étape la plus longue.
COPY ai-engine/requirements.txt ./requirements.txt

RUN python -m pip install --upgrade pip \
 && python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.11.0 \
 && python -m pip install -r requirements.txt

# =============================================================================
# LE MODÈLE EST INTÉGRÉ À L'IMAGE, PAS TÉLÉCHARGÉ À L'EXÉCUTION
# =============================================================================
# Téléchargé ICI, à la construction, et À LA RÉVISION FIGÉE. Deux raisons, dont
# la seconde est la plus importante :
#   - la démonstration ne dépend pas d'internet le jour de la soutenance ;
#   - un téléchargement implicite à l'exécution CONTOURNERAIT LE GEL : résoudre
#     `main` pourrait rapporter une autre révision que celle évaluée, sans
#     qu'aucun message ne le signale. Au démarrage, `HF_HUB_OFFLINE=1` (posé
#     dans docker-compose.yml) fait échouer toute tentative d'accès réseau au
#     lieu de la laisser réussir silencieusement.
#
# La révision n'est PAS recopiée dans ce Dockerfile : elle est lue dans
# `config/frozen.yaml`, source unique. Une valeur recopiée ici pourrait diverger
# de celle que le moteur vérifie au chargement, et c'est le genre d'écart qui ne
# se voit pas.
COPY config/ ./config/
COPY ai-engine/data/ ./ai-engine/data/

COPY ai-engine/scripts/telecharger_modele.py ./ai-engine/scripts/telecharger_modele.py
RUN python ai-engine/scripts/telecharger_modele.py

# =============================================================================
# ÉTAPE `runtime` — ce qui tourne en démonstration
# =============================================================================
FROM base AS runtime

# =============================================================================
# L'EMPREINTE DE `ai-engine/`, POUR QU'UNE IMAGE PÉRIMÉE SE DÉNONCE
# =============================================================================
# Le 2026-12-06, un test Java a échoué en nommant une compétence alors que le
# code était juste : le conteneur `ai` tournait depuis neuf heures, donc sur
# l'image d'avant la modification. Et reconstruire `ai` ne reconstruit pas
# `ai-tests`, dont les tests sont intégrés à l'image — la suite a tourné sur
# 28 tests au lieu de 33 sans le dire.
#
# L'empreinte est calculée sur l'hôte par `ai-engine/scripts/empreinte.py` et
# passée ici. Elle est posée à DEUX endroits, pour deux usages distincts :
#   * une ÉTIQUETTE, lisible par `docker image inspect` sans démarrer quoi que
#     ce soit — utile pour comprendre après coup ;
#   * une VARIABLE D'ENVIRONNEMENT, lisible par le code qui tourne DANS
#     l'image — c'est elle que `conftest.py` compare, et que `/health` expose
#     pour que la suite Java détecte un `ai` périmé.
#
# La valeur par défaut est `inconnue` et non vide : une image construite sans
# l'argument se signale au lieu de passer pour à jour.
ARG EMPREINTE_AI_ENGINE=inconnue
ENV MATCHMYCV_EMPREINTE_IMAGE=$EMPREINTE_AI_ENGINE
LABEL org.matchmycv.empreinte-ai-engine=$EMPREINTE_AI_ENGINE

# `matching_engine/` est copié TEL QUEL depuis le dépôt : l'image ne contient
# aucune variante du moteur évalué (D-039).
COPY ai-engine/matching_engine/ ./ai-engine/matching_engine/
COPY ai-engine/app/ ./ai-engine/app/

# `matching_engine` et `app` sont importables sans installation : le moteur est
# un paquet du dépôt, pas une dépendance publiée.
ENV PYTHONPATH=/srv/ai-engine

# Le service n'expose aucun port vers l'hôte (section 15) ; 8000 n'est joignable
# que depuis le réseau interne de Docker Compose.
EXPOSE 8000

# Un utilisateur non privilégié : le service ne doit rien écrire, et le dire
# ainsi vaut mieux que le supposer (FastAPI est sans état, section 15).
RUN useradd --create-home --uid 10001 ai && chown -R ai:ai /srv /opt/hf
USER ai

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]


# =============================================================================
# ÉTAPE `tests` — vérifier le moteur DANS l'image, et non seulement à côté
# =============================================================================
# Cette étape n'est PAS construite par `docker compose up` : elle n'est bâtie que
# si on la demande (service `ai-tests`, profil `tests`). L'image de
# démonstration reste donc sans le corpus ni les tests.
#
# POURQUOI ELLE EXISTE
# --------------------
# `torch` est installé ici depuis l'index CPU (voir l'en-tête) : la version est
# celle du gel, la variante non. Tant que le test d'égalité ne tourne que sur la
# machine de développement, cette variante-là n'est **jamais vérifiée**. Exécuter
# les 300 paires DANS l'image est ce qui transforme « des écarts en virgule
# flottante restent possibles » en une mesure.
#
# Le corpus et les CV de développement entrent ici — ce sont des CV
# **synthétiques et versionnés** (D-013). `.dockerignore` exclut
# `dataset/cvs/raw/` et `anonymized/` : aucun vrai CV ne peut entrer dans une
# image, qui se partage encore plus facilement qu'un dépôt.
FROM runtime AS tests

# Ré-déclarée : un `ARG` ne traverse pas une étape. Sans cette ligne, l'image
# de tests porterait l'étiquette de l'étape `runtime` mais pas la sienne, et
# c'est précisément celle-ci qui se périme sans qu'on y pense (ses tests sont
# intégrés à l'image, pas montés).
ARG EMPREINTE_AI_ENGINE=inconnue
LABEL org.matchmycv.empreinte-ai-engine=$EMPREINTE_AI_ENGINE

USER root
COPY ai-engine/tests/ ./ai-engine/tests/
# `scripts/`, le `Dockerfile` et le `docker-compose.yml` entrent ICI et nulle
# part ailleurs : `test_garde_fou_image.py` verifie que l'empreinte est bien
# gravee sur les DEUX etapes et passee aux DEUX services. Un test de la chaine
# de construction qui ne tournerait pas dans l'image serait le genre de test
# qu'on croit vert alors qu'il est absent -- exactement le silence du
# 2026-12-06.
COPY ai-engine/scripts/ ./ai-engine/scripts/
COPY ai-engine/Dockerfile ./ai-engine/Dockerfile
COPY docker-compose.yml ./docker-compose.yml
COPY dataset/ ./dataset/
COPY evaluation/ ./evaluation/
COPY database/seeds/ ./database/seeds/
# Ajoutes le 2026-12-07, quand la suite ENTIERE a tourne dans l'image pour la
# premiere fois : `test_migrations.py` et `test_demo.py` echouaient sur des
# fichiers absents, et non sur un defaut. Les executions precedentes etaient
# toutes filtrees par `-k`, donc ces 20 tests n'avaient jamais tourne ici --
# un troisieme silence de la meme famille.
COPY database/migrations/ ./database/migrations/
# Le generateur, parce que `test_migrations.py` le relance avec `--verifier`
# au lieu de refaire son travail : deux implementations du meme SQL
# divergeraient. Sans lui, le sous-processus echoue sans sortie, et le test
# accuse `V4` de ne plus correspondre a `skills.yaml` -- il nommait donc la
# mauvaise cause, comme l'echec du 2026-12-06.
COPY database/scripts/ ./database/scripts/
COPY demo/ ./demo/
COPY docs/moteur_fige.json ./docs/moteur_fige.json
RUN chown -R ai:ai /srv
USER ai

# `-p no:cacheprovider` : l'image est en lecture seule par discipline, et pytest
# n'a aucune raison d'y écrire un cache.
CMD ["python", "-m", "pytest", "ai-engine/tests/", "-q", "-p", "no:cacheprovider"]

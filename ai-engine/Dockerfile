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

# --- le moteur gelé, puis l'enveloppe ---------------------------------------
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

"""FastAPI — l'enveloppe HTTP du moteur gelé (sections 15 et 17.3).

TROIS ENDPOINTS, PAS QUATRE
===========================
La section 17.3 en prévoit quatre. `POST /ai/embed` n'est pas écrit : la section
28 le classe en **P1** et rien ne l'appelle dans ce périmètre — Spring Boot
n'a besoin d'aucun embedding, puisque le classement se fait en un seul appel à
`/ai/match` et que les colonnes `vector(384)` restent NULL dans le MVP (plan du
backend §1). Écrire un endpoint que personne n'appelle, c'est du code non testé
en production.

CE QUE CE SERVICE NE FAIT PAS
=============================
- Aucune connexion à PostgreSQL, aucune écriture, aucun cache entre deux
  requêtes : il est **sans état** (section 15). Spring Boot est le seul
  propriétaire des données.
- **Aucune requête sortante**, jamais : pas d'URL, pas de scraping (section 28).
  `HF_HUB_OFFLINE=1` au démarrage fait de cette règle une impossibilité
  technique et non une promesse.
- Aucun calcul propre : tout vient de `matching_engine`, figé (D-039).
"""

from __future__ import annotations

import contextlib
import logging
import os
from collections.abc import AsyncIterator

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from matching_engine import skills, text

from app import moteur, schemas

journal = logging.getLogger("matchmycv.ai")

#: 5 Mo, la limite de la section 27. Spring Boot la vérifie aussi : aucun des
#: deux services ne fait confiance à l'autre sur la taille d'une entrée.
TAILLE_MAX_PDF = 5 * 1024 * 1024

#: Signature d'un PDF. La section 27 impose « MIME **et** signature » : un nom
#: de fichier et un en-tête `Content-Type` sont tous deux choisis par le client,
#: donc ni l'un ni l'autre ne prouve quoi que ce soit.
SIGNATURE_PDF = b"%PDF"

@contextlib.asynccontextmanager
async def cycle_de_vie(_app: "FastAPI") -> AsyncIterator[None]:
    """Charge la configuration gelée et le modèle AVANT la première requête.

    Deux raisons de le faire au démarrage plutôt qu'à la première requête :

    1. **Le service doit refuser de démarrer** si `frozen.yaml` ou une empreinte
       de données ne correspond pas (D-039). Une erreur au démarrage est bruyante
       et bloquante ; la même erreur à la première requête passerait pour une
       panne passagère, et la démonstration tournerait peut-être sur un moteur
       qui n'est pas celui du rapport.
    2. Le chargement du modèle prend plusieurs secondes. Le faire une fois évite
       que la première utilisatrice ne paie ce coût (risque du plan : « démarrage
       lent de FastAPI »).
    """
    service = moteur.service()
    journal.info(
        "moteur chargé : configuration %s, modèle %s à la révision %s",
        service.cfg.version,
        service.cfg.modele_embeddings,
        service.cfg.revision_embeddings,
    )
    yield


app = FastAPI(
    title="MatchMyCV — moteur de matching",
    description=(
        "Enveloppe sans état du moteur hybride explicable, figé au tag "
        "`eval-test-v2`. Ce service ne stocke rien et n'émet aucune requête "
        "sortante."
    ),
    version="1.0.0",
    lifespan=cycle_de_vie,
)


@app.get("/health", response_model=schemas.HealthResponse)
def sante() -> schemas.HealthResponse:
    """Prêt à répondre, et sur quelle configuration.

    `config_version` est exposé pour que la démonstration puisse MONTRER que
    l'application tourne sur `frozen-v1`, c'est-à-dire sur le moteur évalué.
    """
    service = moteur.service()
    return schemas.HealthResponse(
        status="ok",
        config_version=service.cfg.version,
        embedding_model=service.cfg.modele_embeddings,
        embedding_revision=service.cfg.revision_embeddings or "",
        frozen=service.cfg.gelee,
        # Gravée dans l'image par le Dockerfile, vide hors conteneur. Exposée
        # pour que la suite Java puisse constater qu'elle parle à un service
        # `ai` périmé, au lieu de chercher la cause dans son propre code
        # (fausse piste du 2026-12-06).
        image_empreinte=os.environ.get("MATCHMYCV_EMPREINTE_IMAGE", ""),
    )


@app.post(
    "/ai/extract-cv",
    response_model=schemas.ExtractCvResponse,
    responses={422: {"description": "PDF inexploitable (section 6.1)"}},
)
async def extraire_cv(file: UploadFile = File(...)) -> schemas.ExtractCvResponse:
    """Compétences, preuves, projets et domaines de formation d'un CV PDF."""
    service = moteur.service()
    contenu = await file.read()

    if len(contenu) > TAILLE_MAX_PDF:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=(
                f"Fichier de {len(contenu) // 1024} Ko : la limite est de 5 Mo "
                "(section 27)."
            ),
        )
    if not contenu.startswith(SIGNATURE_PDF):
        # Le contrôle porte sur la SIGNATURE, pas sur le type déclaré : ce
        # dernier est choisi par le client et ne prouve rien (section 27).
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                "Ce fichier ne commence pas par la signature d'un PDF. "
                "MatchMyCV ne lit que des PDF textuels (section 6.1)."
            ),
        )

    try:
        texte = moteur.extraire_pdf(contenu, file.filename or "cv.pdf")
    except text.PdfInexploitable as erreur:
        # 422, comme la section 17.3 l'impose, avec LE message du moteur : il
        # explique quoi faire (exporter depuis Word plutôt que scanner).
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(erreur)
        ) from erreur

    extraction = skills.extraire_cv(texte, service.dico)
    projets, domaines, formation = moteur.projets_et_domaines(service, texte)
    return moteur.extraction_cv_en_json(
        texte, extraction, projets, domaines, formation
    )


@app.post(
    "/ai/extract-job",
    response_model=schemas.ExtractJobResponse,
    responses={422: {"description": "Moins de 3 compétences extraites (section 7.6)"}},
)
def extraire_offre(requete: schemas.ExtractJobRequest) -> schemas.ExtractJobResponse:
    """Compétences d'une offre, avec REQUIRED / PREFERRED.

    Le moteur ne reçoit que `title` et `description` (section 6.3). Les
    `gold_skills` du corpus ne passent jamais par ici, et le catalogue n'en
    porte pas — un test le vérifie (`test_catalogue.py`).
    """
    service = moteur.service()
    titre = text.normaliser(requete.title)
    description = text.normaliser(requete.description)
    try:
        extraction = skills.extraire_offre(
            titre, description, service.dico, exiger_minimum=requete.require_minimum
        )
    except skills.OffrePauvre as erreur:
        # Le cas réel « chef de projet senior » : une offre qui décrit un poste
        # sans nommer une seule technologie. Le refus est expliqué, parce que
        # l'utilisatrice n'a rien fait de mal (section 7.6).
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(erreur)
        ) from erreur
    return moteur.extraction_offre_en_json(extraction)


@app.post("/ai/match", response_model=schemas.MatchResponse)
def apparier(requete: schemas.MatchRequest) -> schemas.MatchResponse:
    """Classe des offres pour un CV : score, 4 sous-scores, étiquettes, preuves.

    Un seul appel pour tout le catalogue. Avec 7 offres, un appel par offre
    multiplierait par 7 le surcoût réseau pour un gain nul (plan du backend §1).

    Les conditions d'éligibilité n'apparaissent dans aucun argument : la règle de
    la section 14 — elles ne modifient jamais `S_match` — est donc structurelle,
    exactement comme dans `Moteur.apparier`.
    """
    service = moteur.service()
    classement = service.moteur.classer(
        moteur.cv_depuis_json(requete.cv),
        requete.cv.raw_text,
        [
            (
                offre.id,
                moteur.offre_depuis_json(offre),
                moteur.texte_offre(offre),
                offre.domain,
            )
            for offre in requete.jobs
        ],
        projets=list(requete.cv.projects),
        domaines_cv=list(requete.cv.education_domains),
    )
    # La fiabilite du decoupage est lue UNE FOIS sur la charge utile recue, puis
    # transportee telle quelle. Elle n'entre dans aucun calcul : le classement
    # ci-dessus est deja fait quand on la lit.
    fiabilites = moteur.fiabilite_des_sections(requete.cv)
    return schemas.MatchResponse(
        results=[moteur.resultat_en_json(oid, r, fiabilites) for oid, r in classement],
        config_version=service.cfg.version,
    )


@app.exception_handler(ValueError)
def valeur_refusee(_requete, erreur: ValueError) -> JSONResponse:
    """Un refus du moteur est une 422, pas une 500.

    Une compétence inconnue du dictionnaire, une étiquette hors des quatre de la
    section 8 : le moteur lève `ValueError`. C'est une entrée invalide, pas une
    panne du service, et le message du moteur est déjà rédigé pour être lu.
    """
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": str(erreur)}
    )

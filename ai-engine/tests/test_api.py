"""L'API expose le moteur ÉVALUÉ, et rien d'autre (plan du backend, jour 1).

CE QUE CE FICHIER PROTÈGE
=========================
Le danger de l'intégration n'est pas que l'API tombe en panne — ça se voit. Le
danger est qu'elle rende un score **plausible mais différent** de celui du
rapport : une normalisation oubliée, un texte composé dans l'autre ordre, une
configuration de réglage chargée par accident. Aucun de ces écarts ne lève
d'exception, et tous rendraient la démonstration muette sur son propre
désaccord avec le rapport.

Le test central est donc `test_le_score_de_l_api_est_celui_de_l_evaluation` :
il refait le trajet d'`evaluation/run.py` à la main et exige **le même nombre**.
Les autres tests ferment des portes précises.

Les CV lus ici sont des CV de DÉVELOPPEMENT (`SYN-*`). Aucun `CVT-*` n'est
touché : l'évaluation est close (D-039) et le verrou de `split` reste fermé.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# La RACINE du dépôt aussi : ce fichier importe `evaluation.run` pour y lire la
# tolérance de D-035 au lieu de recopier le nombre. Un seuil recopié finit par
# diverger de celui que l'évaluation applique réellement.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from matching_engine import (  # noqa: E402
    config,
    education,
    embeddings,
    scoring,
    sections,
    skills,
    split,
    text,
)

RACINE = Path(__file__).resolve().parents[2]
CATALOGUE = RACINE / "database" / "seeds" / "jobs"
CORPUS = RACINE / "dataset" / "jobs"


@pytest.fixture(scope="module")
def client():
    """Un client en mémoire : aucun port ouvert, aucun uvicorn lancé.

    `with TestClient(...)` déclenche le cycle de vie de l'application, donc le
    chargement du moteur gelé. Un échec de chargement fait donc échouer la
    fixture, ce qui est le comportement voulu.
    """
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def cv_extrait(client):
    chemin = split.cv_path("SYN-01")
    with chemin.open("rb") as f:
        reponse = client.post(
            "/ai/extract-cv", files={"file": ("SYN-01.pdf", f, "application/pdf")}
        )
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


def _charge_cv(extrait: dict) -> dict:
    """Le CV tel que Spring Boot le renverra à `/ai/match`."""
    return {
        cle: extrait[cle]
        for cle in ("raw_text", "skills", "projects", "education_domains", "warnings")
    }


# =============================================================================
# Le moteur chargé est bien le moteur gelé
# =============================================================================


def test_le_service_annonce_la_configuration_gelee(client):
    """`/health` doit MONTRER sur quoi l'application tourne.

    Un score sans son identifiant de configuration n'est pas interprétable
    (section 13). L'exposer ici permet de le vérifier pendant la démonstration,
    sans croire sur parole.
    """
    corps = client.get("/health").json()
    assert corps == {
        "status": "ok",
        "config_version": "frozen-v1",
        "embedding_model": "paraphrase-multilingual-MiniLM-L12-v2",
        "embedding_revision": "e8f8c211226b894fcb81acc59f3b34ba3efd5f42",
        "frozen": True,
        # Vide hors conteneur, l'empreinte gravee a l'interieur. Lue dans
        # l'environnement et non ecrite en dur : ce test tourne aussi DANS
        # l'image, ou le champ est justement renseigne. L'egalite reste
        # stricte sur le dictionnaire entier -- s'il disparaissait du contrat,
        # ce test le dirait, et c'est lui qui a attrape son ajout.
        "image_empreinte": os.environ.get("MATCHMYCV_EMPREINTE_IMAGE", ""),
    }


def test_le_service_refuse_de_demarrer_sans_configuration_gelee(monkeypatch):
    """Si `frozen.yaml` est altéré, le démarrage ÉCHOUE (D-039).

    On simule l'altération là où elle compte : `config.charger(gelee=True)` lève
    déjà si une empreinte de données ne correspond pas. Ce qu'on vérifie ici,
    c'est que l'enveloppe **ne rattrape pas** cette erreur pour démarrer quand
    même — un service qui démarre sur une configuration de réglage afficherait
    des scores qui ne sont pas ceux du rapport, sans rien signaler.
    """
    from app import moteur

    moteur.service.cache_clear()

    def refuser(gelee=None):
        raise config.EmpreinteModifiee("skills.yaml a changé depuis le gel")

    monkeypatch.setattr(config, "charger", refuser)
    try:
        with pytest.raises(config.ConfigurationGelee):
            moteur.service()
    finally:
        # Sans ça, le cache garderait l'échec et les tests suivants
        # échoueraient pour une raison qui n'est pas la leur.
        moteur.service.cache_clear()


def test_le_moteur_n_est_charge_qu_une_fois(client):
    """Le modèle met plusieurs secondes à charger : deux fois serait un défaut."""
    from app import moteur

    assert moteur.service() is moteur.service()


# =============================================================================
# POST /ai/extract-cv
# =============================================================================


def test_un_cv_de_developpement_passe_de_bout_en_bout(cv_extrait):
    """Compétences, preuves, projets et formation, sur un CV réel du dépôt."""
    assert len(cv_extrait["raw_text"]) > 200
    assert cv_extrait["skills"], "aucune compétence extraite de SYN-01"
    # 2 projets : le contrôle indépendant de D-028 a vérifié ce découpage
    # section par section sur les CV de développement à une colonne.
    assert len(cv_extrait["projects"]) == 2
    assert cv_extrait["education_domains"] == ["informatique"]


def test_le_texte_de_formation_est_transporte_sans_etre_recoupe(cv_extrait):
    """`education_text` permet de remplir `education.degree` (section 16).

    Spring Boot ne redécoupe pas le CV : deux segmentations, l'une dans le
    moteur et l'autre en Java, pourraient répondre différemment, et la section
    15 interdit précisément cette seconde implémentation. Le texte voyage donc
    déjà découpé.
    """
    formation = cv_extrait["education_text"]
    assert formation.strip(), "la section Formation de SYN-01 est vide"
    # C'est bien un EXTRAIT du CV, pas une reformulation : chaque ligne non
    # vide doit se retrouver telle quelle dans le texte brut.
    for ligne in formation.splitlines():
        if ligne.strip():
            assert ligne.strip() in cv_extrait["raw_text"]


def test_le_texte_de_formation_n_entre_dans_aucun_calcul():
    """`/ai/match` ne l'accepte même pas : S_education ne lit que les domaines.

    Si le champ pouvait être envoyé au matching, quelqu'un finirait par croire
    qu'il y participe. La section 9.3 est claire : S_education croise le
    domaine de formation et celui de l'offre, rien d'autre.
    """
    from app import schemas

    assert "education_text" not in schemas.CvPayload.model_fields
    assert "education_text" in schemas.ExtractCvResponse.model_fields


def test_les_preuves_sont_transportees_structurees(cv_extrait):
    """Le contrat porte les preuves champ pour champ, pas des phrases toutes faites.

    C'est l'écart assumé avec le plan du 5 décembre (voir `app/schemas.py`) :
    une preuve déjà mise en forme ne peut plus l'être correctement une seconde
    fois par `/ai/match`, et la réserve « section incertaine » serait perdue —
    donc une section incertaine serait affichée comme certaine, ce que la
    section 13 interdit.
    """
    premiere = cv_extrait["skills"][0]["evidence"][0]
    assert set(premiere) == {
        "term",
        "section",
        "section_title",
        "excerpt",
        "position",
        "section_reliable",
    }
    assert premiere["term"]
    assert isinstance(premiere["section_reliable"], bool)


def test_un_pdf_sans_texte_rend_422(client):
    """Section 6.1 : moins de 200 caractères ⇒ refus expliqué, pas une panne.

    Une page vierge est exactement ce que rend un PDF scanné lu sans OCR, et
    MatchMyCV ne fait pas d'OCR (section 28).
    """
    import io

    from pypdf import PdfWriter

    tampon = io.BytesIO()
    ecrivain = PdfWriter()
    ecrivain.add_blank_page(width=595, height=842)  # A4
    ecrivain.write(tampon)

    reponse = client.post(
        "/ai/extract-cv",
        files={"file": ("scanne.pdf", tampon.getvalue(), "application/pdf")},
    )
    assert reponse.status_code == 422
    detail = reponse.json()["detail"]
    # Le message doit nommer LE fichier de l'utilisatrice, pas le fichier
    # temporaire interne, et lui dire quoi faire.
    assert "scanne.pdf" in detail
    assert "televerse" not in detail
    assert "scanné" in detail or "inexploitable" in detail


def test_un_fichier_qui_n_est_pas_un_pdf_est_refuse_sur_sa_signature(client):
    """Section 27 : MIME **et** signature.

    Le nom et le `Content-Type` sont choisis par le client : ici les deux
    mentent, et seule la signature `%PDF` révèle la supercherie.
    """
    reponse = client.post(
        "/ai/extract-cv",
        files={"file": ("cv.pdf", b"\x89PNG\r\n\x1a\n pas un pdf", "application/pdf")},
    )
    assert reponse.status_code == 415
    assert "PDF" in reponse.json()["detail"]


def test_un_fichier_de_plus_de_5_mo_est_refuse(client):
    """La limite de la section 27, vérifiée des deux côtés du contrat."""
    gros = b"%PDF-1.7\n" + b"0" * (5 * 1024 * 1024)
    reponse = client.post(
        "/ai/extract-cv", files={"file": ("gros.pdf", gros, "application/pdf")}
    )
    assert reponse.status_code == 413


# =============================================================================
# POST /ai/extract-job
# =============================================================================


def test_une_offre_du_catalogue_est_extraite(client):
    """Le catalogue de démonstration, et lui seul (R12)."""
    offre = json.loads((CATALOGUE / "JOB-101.json").read_text(encoding="utf-8"))
    reponse = client.post(
        "/ai/extract-job",
        json={"title": offre["title"], "description": offre["description"]},
    )
    assert reponse.status_code == 200, reponse.text
    competences = reponse.json()["skills"]
    assert len(competences) >= 3
    for c in competences:
        assert c["requirement"] in ("REQUIRED", "PREFERRED")


def test_une_offre_trop_pauvre_rend_422(client):
    """Section 7.6 : moins de 3 compétences ⇒ refus expliqué.

    Le texte est INVENTÉ pour ce test, et décrit le cas réel « chef de projet
    senior » : un poste décrit sans qu'une seule technologie soit nommée. On ne
    recopie pas une fixture, pour que le test dise ce qu'il teste.
    """
    reponse = client.post(
        "/ai/extract-job",
        json={
            "title": "Chef de projet confirmé",
            "description": (
                "Vous pilotez une équipe pluridisciplinaire, animez les comités "
                "de suivi et garantissez le respect des délais et du budget. "
                "Excellent relationnel, sens de l'organisation et autonomie "
                "sont attendus. Déplacements ponctuels à prévoir."
            ),
        },
    )
    assert reponse.status_code == 422
    assert "compétence" in reponse.json()["detail"].lower()


def test_le_contrat_refuse_un_champ_inconnu(client):
    """`extra="forbid"` : un `source_url` oublié dans un chargeur ÉCHOUE.

    Le projet n'a aucun champ URL, nulle part (section 28). Si FastAPI acceptait
    silencieusement celui-ci, le chargeur du 7 décembre pourrait l'envoyer des
    mois durant en laissant croire qu'il est pris en compte.
    """
    reponse = client.post(
        "/ai/extract-job",
        json={
            "title": "Développeur backend",
            "description": "Java, Spring Boot, PostgreSQL requis.",
            "source_url": "https://exemple.invalid/offre",
        },
    )
    assert reponse.status_code == 422


# =============================================================================
# POST /ai/match — LE TEST CENTRAL
# =============================================================================


#: Tolérance de D-035, importée et non recopiée : l'encodeur met ses vecteurs en
#: cache par texte et la composition des lots passés à `encode` diffère d'une
#: méthode à l'autre, ce qui déplace les scores de 2 à 5·10⁻⁹. Deux instances de
#: `Moteur` — celle de l'API et celle construite ici — ont donc des caches
#: différents, et c'est exactement ce phénomène-là.
from evaluation.run import TOLERANCE_EGALITE  # noqa: E402

#: L'API rend le JSON de la section 13, qui arrondit à 4 décimales. L'écart
#: maximal dû à cet arrondi vaut donc une demi-unité du dernier chiffre.
QUANTIFICATION_CONTRAT = 0.5e-4


@pytest.fixture(scope="module")
def moteur_direct():
    """Le moteur gelé, instancié HORS de l'API, pour servir de référence."""
    cfg = config.charger(gelee=True)
    dico = skills.Dictionnaire.charger()
    return cfg, dico, scoring.Moteur(
        cfg=cfg, encodeur=embeddings.Encodeur.charger(cfg), dico=dico
    )


@pytest.fixture(scope="module")
def offres_du_corpus(moteur_direct):
    """Les 30 offres du corpus, chargées comme `charger_offres` d'`evaluation/run.py`.

    Même contrôle d'origine, même normalisation, même `exiger_minimum=False`
    (D-024, cas `JOB-04`). Une divergence ici suffirait à faire diverger les
    compétences extraites, donc le score, et le test ne comparerait plus rien.
    """
    _cfg, dico, _moteur = moteur_direct
    offres = []
    for chemin in sorted(CORPUS.glob("JOB-*.json")):
        brut = json.loads(chemin.read_text(encoding="utf-8"))
        assert brut["origin"] == "CORPUS", chemin.name
        titre = text.normaliser(brut["title"])
        description = text.normaliser(brut["description"])
        offres.append(
            {
                "brut": brut,
                "titre": titre,
                "description": description,
                "texte": f"{titre}\n{description}",
                "extraction": skills.extraire_offre(
                    titre, description, dico, exiger_minimum=False
                ),
            }
        )
    assert len(offres) == 30, len(offres)
    return offres


@pytest.mark.parametrize("cv_id", sorted(split.cv_ids("dev")))
def test_le_score_de_l_api_est_celui_de_l_evaluation(
    client, moteur_direct, offres_du_corpus, cv_id
):
    """Même paire, même configuration ⇒ **même score** qu'`evaluation/run.py`.

    POURQUOI TOUTES LES PAIRES ET NON UNE SEULE
    ===========================================
    La première version de ce test portait sur la seule paire
    `SYN-01` × `JOB-01`. Elle passait — et elle **n'aurait pas détecté** le
    défaut qu'une relecture du code a trouvé le même jour : `/ai/match`
    composait le texte de l'offre **sans** la normalisation NFKC. `JOB-01` n'est
    pas écrite en gras Unicode, donc la paire témoin était insensible à
    précisément le genre d'écart qu'on cherche. Un test qui ne peut pas échouer
    sur le défaut qu'on vient de corriger ne protège de rien.

    **Vérifié par mutation, et non supposé.** Le correctif NFKC a été retiré
    temporairement de `app/moteur.py` : les **10 CV échouent**, et pas sur un
    écart de score — sur l'**ordre du classement**. Le défaut était donc
    consécutif, pas cosmétique : il permutait des rangs. Le correctif a ensuite
    été remis et `git diff` vérifié vide. Mesure associée : la normalisation
    change le texte de **29 offres sur 30**, et pour **26** d'entre elles le
    changement touche les **128 premiers tokens**, c'est-à-dire la seule partie
    que `S_global` encode (limite de §31) — d'où un effet mesurable au lieu d'un
    effet masqué par la troncature.

    Le test couvre donc **les 10 CV de développement × les 30 offres du corpus**,
    soit **300 paires**. Au-delà des 210 demandées (les 7 CV annotés), parce que
    l'annotation n'a aucun rôle ici — ce qui est comparé est un calcul, pas une
    pertinence — et que les trois CV non annotés couvrent des chemins que les
    sept autres ne couvrent pas : `SYN-10` n'a **aucun projet** (`S_projects` = 0,
    section 9.2) et est hors domaine (`S_education` = 0), `SYN-07` et `SYN-09`
    sont sur deux colonnes. Aucun CV de test n'est lu : l'évaluation est close
    (D-039) et le verrou de `split` reste fermé.

    CE QUI EST COMPARÉ, ET AVEC QUELLE PRÉCISION
    ============================================
    Trois choses, de la plus faible à la plus forte :

    1. **Le score**, à la précision du contrat : l'arrondi à 4 décimales de la
       section 13, plus la tolérance de D-035 pour le bruit flottant entre deux
       instances de `Moteur` aux caches différents.
    2. **Les quatre sous-scores**, à la même précision. Un score juste obtenu
       avec des sous-scores compensés serait un faux positif.
    3. **L'ordre du classement et les étiquettes, à l'identique.** C'est le
       contrôle le plus fort et il n'est pas affecté par l'arrondi : le moteur
       trie sur les valeurs non arrondies et départage les égalités par
       identifiant d'offre.
    """
    cfg, dico, moteur_reference = moteur_direct

    # --- la référence : le trajet exact de `preparer_candidats` -------------
    chemin = split.cv_path(cv_id)
    texte_cv = text.depuis_pdf(chemin)
    segmentation = sections.decouper(texte_cv)
    attendu = moteur_reference.classer(
        skills.extraire_cv(texte_cv, dico),
        texte_cv,
        [
            (o["brut"]["id"], o["extraction"], o["texte"], o["brut"]["domain"])
            for o in offres_du_corpus
        ],
        projets=list(sections.projets(segmentation)),
        domaines_cv=list(
            education.domaines_de_formation(
                segmentation.texte_de("formation"), cfg.fichier_education
            )
        ),
    )

    # --- le même calcul, par l'API, de bout en bout -------------------------
    with chemin.open("rb") as f:
        extrait = client.post(
            "/ai/extract-cv", files={"file": (f"{cv_id}.pdf", f, "application/pdf")}
        )
    assert extrait.status_code == 200, extrait.text
    extrait = extrait.json()

    offres_json = []
    for o in offres_du_corpus:
        competences = client.post(
            "/ai/extract-job",
            json={
                "title": o["brut"]["title"],
                "description": o["brut"]["description"],
                "require_minimum": False,
            },
        )
        assert competences.status_code == 200, competences.text
        offres_json.append(
            {
                "id": o["brut"]["id"],
                # Le titre et la description sont envoyés BRUTS, non normalisés :
                # c'est ce que fera Spring Boot, qui stocke le texte tel qu'il
                # est arrivé. La normalisation est au moteur, pas à l'appelant.
                "title": o["brut"]["title"],
                "description": o["brut"]["description"],
                "domain": o["brut"]["domain"],
                "skills": competences.json()["skills"],
            }
        )

    reponse = client.post(
        "/ai/match", json={"cv": _charge_cv(extrait), "jobs": offres_json}
    )
    assert reponse.status_code == 200, reponse.text
    obtenu = reponse.json()["results"]

    # --- la comparaison ----------------------------------------------------
    marge = QUANTIFICATION_CONTRAT + TOLERANCE_EGALITE
    assert len(obtenu) == len(attendu) == 30

    assert [r["job_id"] for r in obtenu] == [oid for oid, _ in attendu], (
        f"{cv_id} : l'API ne classe pas les offres dans le même ordre que le "
        "moteur. Le tri se fait sur les valeurs non arrondies et départage par "
        "identifiant d'offre : un ordre différent signifie un score différent, "
        "pas un arrondi."
    )

    for resultat_api, (oid, resultat_direct) in zip(obtenu, attendu, strict=True):
        assert abs(resultat_api["score"] - resultat_direct.score) <= marge, (
            f"{cv_id} × {oid} : API {resultat_api['score']} contre "
            f"{resultat_direct.score} pour le moteur. L'application ne rend plus "
            "le score du rapport."
        )
        for nom, valeur in resultat_direct.subscores.items():
            assert abs(resultat_api["subscores"][nom] - valeur) <= marge, (
                f"{cv_id} × {oid}, sous-score {nom} : "
                f"{resultat_api['subscores'][nom]} contre {valeur}"
            )
        assert [(c["job_skill"], c["label"]) for c in resultat_api["skills"]] == [
            (c.job_skill, c.label) for c in resultat_direct.skills
        ], f"{cv_id} × {oid} : étiquettes différentes"
        assert resultat_api["config_version"] == "frozen-v1"


def test_les_conditions_sont_toujours_vides(client, cv_extrait):
    """Section 14, rendue STRUCTURELLE.

    Le module de conditions est abandonné (D-014), mais la clé reste : une liste
    vide par construction garantit que les conditions ne modifient jamais
    `S_match`, au lieu de le promettre.
    """
    offre = json.loads((CATALOGUE / "JOB-101.json").read_text(encoding="utf-8"))
    competences = client.post(
        "/ai/extract-job",
        json={"title": offre["title"], "description": offre["description"]},
    ).json()["skills"]
    resultat = client.post(
        "/ai/match",
        json={
            "cv": _charge_cv(cv_extrait),
            "jobs": [
                {
                    "id": offre["id"],
                    "title": offre["title"],
                    "description": offre["description"],
                    "domain": offre["domain"],
                    "skills": competences,
                }
            ],
        },
    ).json()["results"][0]
    assert resultat["conditions"] == []


def test_le_classement_est_deterministe_et_trie(client, cv_extrait):
    """Section 7 : même entrée ⇒ même sortie, à l'octet près.

    Et le tri départage les égalités par identifiant d'offre, comme le moteur :
    un tri instable rendrait deux exécutions non identiques.
    """
    offres = []
    for chemin in sorted(CATALOGUE.glob("JOB-1*.json")):
        offre = json.loads(chemin.read_text(encoding="utf-8"))
        reponse = client.post(
            "/ai/extract-job",
            json={"title": offre["title"], "description": offre["description"]},
        )
        if reponse.status_code != 200:
            continue  # offre trop pauvre : refusée par la section 7.6
        offres.append(
            {
                "id": offre["id"],
                "title": offre["title"],
                "description": offre["description"],
                "domain": offre["domain"],
                "skills": reponse.json()["skills"],
            }
        )
    assert len(offres) >= 2, "il faut au moins deux offres pour parler de classement"

    requete = {"cv": _charge_cv(cv_extrait), "jobs": offres}
    premier = client.post("/ai/match", json=requete).json()
    second = client.post("/ai/match", json=requete).json()
    assert premier == second

    scores = [(-r["score"], r["job_id"]) for r in premier["results"]]
    assert scores == sorted(scores)


def test_tout_le_catalogue_envoye_est_classe(client, cv_extrait):
    """Critère d'acceptation de la section 29, reformulé par D-040.

    « Le catalogue entier est classé pour un CV, **quel que soit son effectif** » :
    ce qui doit être vrai, c'est l'**exhaustivité** — aucune offre omise, aucun
    filtre implicite — et non un nombre particulier d'offres. Le test compare
    donc les identifiants envoyés aux identifiants rendus.
    """
    offres = [
        {
            "id": f"JOB-10{n}",
            "title": "Développeur backend Java",
            "description": (
                f"Mission {n} : développement d'API REST avec Java et Spring Boot, "
                "base PostgreSQL, tests automatisés et revues de code."
            ),
            "domain": "backend",
            "skills": [
                {"skill_id": "java", "term": "Java", "requirement": "REQUIRED"},
                {"skill_id": "spring-boot", "term": "Spring Boot", "requirement": "REQUIRED"},
                {"skill_id": "postgresql", "term": "PostgreSQL", "requirement": "PREFERRED"},
            ],
        }
        for n in range(1, 8)
    ]
    rendu = client.post(
        "/ai/match", json={"cv": _charge_cv(cv_extrait), "jobs": offres}
    ).json()["results"]
    assert {r["job_id"] for r in rendu} == {o["id"] for o in offres}
    assert len(rendu) == len(offres)


def test_une_offre_sans_domaine_donne_une_education_nulle(client, cv_extrait):
    """`domain` absent ⇒ `S_education = 0`, comportement prévu (section 9.3).

    Ce n'est pas une erreur : une valeur inventée pour « faire quelque chose »
    serait pire qu'un zéro explicite.
    """
    resultat = client.post(
        "/ai/match",
        json={
            "cv": _charge_cv(cv_extrait),
            "jobs": [
                {
                    "id": "SANS-DOMAINE",
                    "title": "Développeur Java",
                    "description": "Java, Spring Boot et PostgreSQL au quotidien.",
                    "skills": [
                        {"skill_id": "java", "term": "Java", "requirement": "REQUIRED"},
                        {"skill_id": "spring-boot", "term": "Spring Boot", "requirement": "REQUIRED"},
                        {"skill_id": "postgresql", "term": "PostgreSQL", "requirement": "REQUIRED"},
                    ],
                }
            ],
        },
    ).json()["results"][0]
    assert resultat["subscores"]["education"] == 0.0


# =============================================================================
# Ce que l'API ne doit jamais porter
# =============================================================================


def test_aucun_champ_url_dans_tout_le_contrat(client):
    """Section 28 : « hors périmètre M1 : URL d'offre, scraping ».

    Le contrôle porte sur l'OpenAPI **entier**, donc sur tous les schémas à la
    fois : c'est plus sûr que de relire chaque modèle à la main, et ça couvrira
    aussi les schémas ajoutés plus tard.
    """
    schema = client.get("/openapi.json").json()
    interdits = ("url", "uri", "link", "href", "source_url")
    for nom, modele in schema["components"]["schemas"].items():
        for champ in modele.get("properties", {}):
            assert champ.lower() not in interdits, f"{nom}.{champ}"


def test_le_contrat_n_expose_pas_les_verites_terrain(client):
    """Section 6.3 : les `gold_*` ne sont jamais transmis au moteur.

    L'interdiction est tenue par le fait qu'aucun schéma ne les PRÉVOIT, et non
    par la discipline du chargeur : un champ absent du contrat est refusé par
    `extra="forbid"` avant même d'atteindre le moteur.

    Le contrôle porte sur les NOMS DE CHAMPS, pas sur le texte entier de
    l'OpenAPI : les docstrings du contrat citent « gold_skills » précisément
    pour expliquer qu'il est interdit, et un test qui chercherait la chaîne
    partout échouerait sur sa propre documentation.
    """
    schema = client.get("/openapi.json").json()
    interdits = ("gold_skills", "gold_conditions", "relevance", "notes")
    for nom, modele in schema["components"]["schemas"].items():
        for champ in modele.get("properties", {}):
            assert champ.lower() not in interdits, f"{nom}.{champ}"


def test_il_n_y_a_pas_d_endpoint_embed(client):
    """`/ai/embed` est en P1 (section 28) et n'est pas écrit.

    Un endpoint que personne n'appelle est du code non testé en production. S'il
    apparaît un jour, c'est une décision, pas un effet de bord — et ce test le
    rappellera.
    """
    chemins = set(client.get("/openapi.json").json()["paths"])
    assert chemins == {"/health", "/ai/extract-cv", "/ai/extract-job", "/ai/match"}


# =============================================================================
# cv_section_reliable — le champ ajouté le 2026-12-06
# =============================================================================


def _charge_de_match(section_fiable: bool) -> dict:
    """Une paire minimale, écrite ici et non tirée d'une fixture.

    Le CV porte **deux** compétences dont une seule est douteuse : un CV
    entièrement fiable ou entièrement douteux ne distinguerait pas un champ bien
    propagé d'un champ constant.
    """
    return {
        "cv": {
            "raw_text": (
                "Ingénieur logiciel. Formation : Master informatique. "
                "Compétences : Java, Python. Projets : API de gestion."
            ),
            "skills": [
                {
                    "skill_id": "java",
                    "terms": ["Java"],
                    "evidence": [
                        {
                            "term": "Java",
                            "section": "competences",
                            "excerpt": "Compétences : Java",
                            "section_reliable": section_fiable,
                        }
                    ],
                },
                {
                    "skill_id": "python",
                    "terms": ["Python"],
                    "evidence": [
                        {
                            "term": "Python",
                            "section": "competences",
                            "excerpt": "Compétences : Python",
                            "section_reliable": True,
                        }
                    ],
                },
            ],
            "projects": ["API de gestion"],
            "education_domains": ["informatique"],
            "warnings": [],
        },
        "jobs": [
            {
                "id": "JOB-TEST",
                "title": "Développeur",
                "description": "Java et Python requis. Kafka est un plus.",
                "domain": "backend",
                "skills": [
                    {"skill_id": "java", "term": "Java", "requirement": "REQUIRED"},
                    {"skill_id": "python", "term": "Python", "requirement": "REQUIRED"},
                    {"skill_id": "kafka", "term": "Kafka", "requirement": "PREFERRED"},
                ],
            }
        ],
    }


def test_la_reserve_de_decoupage_atteint_le_resultat_du_matching(client):
    """Section 18 : le badge « section incertaine » par compétence.

    Avant ce champ, l'information se perdait : le moteur gelé aplatit les
    preuves d'un résultat en chaînes de caractères, donc `section_reliable`
    arrivait bien sur `/ai/extract-cv` et jamais sur `/ai/match`. L'interface ne
    pouvait pas poser le badge, et la seule réserve disponible était celle du CV
    entier.
    """
    reponse = client.post("/ai/match", json=_charge_de_match(section_fiable=False))
    assert reponse.status_code == 200, reponse.text
    par_competence = {s["job_skill"]: s for s in reponse.json()["results"][0]["skills"]}

    # La competence dont la preuve est douteuse, et elle seule.
    assert par_competence["java"]["cv_section_reliable"] is False
    assert par_competence["python"]["cv_section_reliable"] is True


def test_un_missing_ne_declare_aucune_fiabilite(client):
    """`None`, et surtout pas `True`.

    Sous τ il n'y a aucune compétence du CV en face, donc aucune preuve et aucun
    découpage à qualifier. Mettre `True` affirmerait une sûreté qu'on n'a pas
    mesurée — la même faute que présenter une similarité sous le seuil comme un
    crédit partiel.
    """
    reponse = client.post("/ai/match", json=_charge_de_match(section_fiable=True))
    par_competence = {s["job_skill"]: s for s in reponse.json()["results"][0]["skills"]}

    assert par_competence["kafka"]["label"] == "MISSING"
    assert par_competence["kafka"]["cv_section_reliable"] is None


def test_la_reserve_de_decoupage_ne_change_aucun_score(client):
    """Condition posée avec la décision : champ ajouté, rien d'autre.

    Le même calcul avec une preuve douteuse et avec une preuve sûre doit rendre
    le MÊME score, les mêmes sous-scores et les mêmes étiquettes. C'est la
    vérification locale de ce que les 300 paires vérifient en grand : le moteur
    n'est pas modifié (D-039), l'enveloppe transporte une information de plus.
    """
    douteux = client.post("/ai/match", json=_charge_de_match(False)).json()["results"][0]
    sur = client.post("/ai/match", json=_charge_de_match(True)).json()["results"][0]

    assert douteux["score"] == sur["score"]
    assert douteux["subscores"] == sur["subscores"]
    assert [s["label"] for s in douteux["skills"]] == [
        s["label"] for s in sur["skills"]
    ]

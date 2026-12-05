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
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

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


def test_le_score_de_l_api_est_celui_de_l_evaluation(client, cv_extrait):
    """Même paire, même configuration ⇒ **même score** qu'`evaluation/run.py`.

    On refait ici, à la main, le trajet exact de `preparer_candidats` et de
    `charger_offres` d'`evaluation/run.py`, puis on appelle `Moteur.apparier`
    directement. L'API doit rendre le même nombre.

    C'est le test qui prouve que l'application expose le moteur ÉVALUÉ et non
    une variante : il échouerait sur une normalisation oubliée, sur un texte
    d'offre composé dans l'autre ordre, sur une configuration de réglage
    chargée par accident, ou sur une preuve mal reconstruite qui changerait une
    étiquette.

    La paire est `SYN-01` × `JOB-01` : un CV de **développement** et une offre du
    corpus. Aucun CV de test n'est lu.
    """
    cfg = config.charger(gelee=True)
    dico = skills.Dictionnaire.charger()
    moteur_direct = scoring.Moteur(
        cfg=cfg, encodeur=embeddings.Encodeur.charger(cfg), dico=dico
    )

    chemin = split.cv_path("SYN-01")
    texte_cv = text.depuis_pdf(chemin)
    segmentation = sections.decouper(texte_cv)
    extraction_cv = skills.extraire_cv(texte_cv, dico)
    projets = list(sections.projets(segmentation))
    domaines = list(
        education.domaines_de_formation(
            segmentation.texte_de("formation"), cfg.fichier_education
        )
    )

    offre = json.loads((CORPUS / "JOB-01.json").read_text(encoding="utf-8"))
    titre = text.normaliser(offre["title"])
    description = text.normaliser(offre["description"])
    # `exiger_minimum=False` : le corpus se charge sans le seuil de la
    # section 7.6 (D-024, cas JOB-04). C'est ce que fait `charger_offres`.
    extraction_offre = skills.extraire_offre(
        titre, description, dico, exiger_minimum=False
    )
    attendu = moteur_direct.apparier(
        extraction_cv,
        texte_cv,
        extraction_offre,
        f"{titre}\n{description}",
        projets,
        domaines,
        offre["domain"],
    )

    competences = client.post(
        "/ai/extract-job",
        json={
            "title": offre["title"],
            "description": offre["description"],
            "require_minimum": False,
        },
    ).json()["skills"]
    reponse = client.post(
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
    )
    assert reponse.status_code == 200, reponse.text
    obtenu = reponse.json()["results"][0]

    # L'API rend le JSON de la section 13, qui arrondit à 4 décimales. On
    # compare donc à la même précision que celle du contrat, et non à la
    # précision interne du moteur.
    assert obtenu["score"] == round(attendu.score, 4)
    for nom, valeur in attendu.subscores.items():
        assert obtenu["subscores"][nom] == round(valeur, 4), nom
    assert [(c["job_skill"], c["label"]) for c in obtenu["skills"]] == [
        (c.job_skill, c.label) for c in attendu.skills
    ]
    assert obtenu["config_version"] == "frozen-v1"
    assert obtenu["percentage"] == attendu.pourcentage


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

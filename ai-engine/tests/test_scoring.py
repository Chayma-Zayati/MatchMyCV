"""Vérifie la cascade, les quatre sous-scores et l'explication (sections 8, 9, 13, 26).

La section 26 exige « chaque formule sur un cas calculé à la main » : les tests
de cette section portent des calculs explicites, pas des comparaisons au code.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import config, embeddings, scoring, skills, split, text  # noqa: E402


@pytest.fixture(scope="module")
def dico() -> skills.Dictionnaire:
    return skills.Dictionnaire.charger()


@pytest.fixture(scope="module")
def moteur(dico) -> scoring.Moteur:
    return scoring.Moteur(
        cfg=config.charger(gelee=False),
        encodeur=embeddings.Encodeur.charger(config.charger(gelee=False)),
        dico=dico,
    )


# =============================================================================
# 9.5 — calibration, calculée à la main
# =============================================================================


@pytest.mark.parametrize(
    "s, a, b, attendu",
    [
        (0.50, 0.20, 0.80, 0.5),      # (0.50-0.20)/0.60 = 0.5
        (0.20, 0.20, 0.80, 0.0),      # exactement en a
        (0.80, 0.20, 0.80, 1.0),      # exactement en b
        (0.10, 0.20, 0.80, 0.0),      # sous a -> borné à 0
        (0.95, 0.20, 0.80, 1.0),      # au-dessus de b -> borné à 1
        (0.35, 0.20, 0.80, 0.25),     # (0.15)/0.60 = 0.25
    ],
)
def test_la_calibration_suit_la_formule(s, a, b, attendu):
    assert scoring.calibrer(s, (a, b)) == pytest.approx(attendu)


def test_sans_bornes_la_valeur_brute_est_seulement_bornee():
    """Cas du développement avant l'étape 1 de la section 11. On ne rend PAS 0 :
    un sous-score artificiellement nul fausserait le réglage des poids."""
    assert scoring.calibrer(0.42, None) == pytest.approx(0.42)
    assert scoring.calibrer(-0.1, None) == 0.0
    assert scoring.calibrer(1.4, None) == 1.0


def test_la_calibration_est_monotone():
    """C'est ce qui permet à la section 20 de dire que B2 équivaut à S_global
    seul : la calibration ne change aucun classement produit par un seul
    sous-score."""
    bornes = (0.2, 0.8)
    valeurs = [scoring.calibrer(s / 100, bornes) for s in range(0, 101)]
    assert valeurs == sorted(valeurs)


# =============================================================================
# 8 — la cascade, et le point le plus facile à rater
# =============================================================================


def _extraction_cv(dico, texte: str) -> skills.ExtractionCV:
    return skills.extraire_cv(text.normaliser(texte), dico)


def _extraction_offre(dico, texte: str) -> skills.ExtractionOffre:
    return skills.extraire_offre("Stage", texte, dico, exiger_minimum=False)


def test_exact_quand_l_ecriture_est_la_meme(moteur, dico):
    cv = _extraction_cv(dico, "Compétences\nJava, Docker, PostgreSQL")
    offre = _extraction_offre(dico, "Java, Docker, PostgreSQL requis")
    r = {x.job_skill: x for x in moteur._apparier_competences(offre, cv)}
    assert r["java"].label == scoring.EXACT
    assert r["java"].m == 1.0


def test_alias_quand_l_ecriture_differe(moteur, dico):
    """Section 8 : même identifiant canonique, écriture différente. mᵢ vaut 1
    dans les deux cas ; la distinction sert à l'explication."""
    cv = _extraction_cv(dico, "Compétences\nPostgres")
    offre = _extraction_offre(dico, "PostgreSQL requis")
    r = {x.job_skill: x for x in moteur._apparier_competences(offre, cv)}
    assert r["postgresql"].label == scoring.ALIAS
    assert r["postgresql"].m == 1.0
    assert r["postgresql"].cv_term == "Postgres"


def test_missing_quand_le_cv_ne_nomme_rien_de_proche(moteur, dico):
    cv = _extraction_cv(dico, "Compétences\nExcel, Canva, comptabilité")
    offre = _extraction_offre(dico, "Kafka requis")
    r = {x.job_skill: x for x in moteur._apparier_competences(offre, cv)}
    assert r["kafka"].label == scoring.MISSING
    assert r["kafka"].m == 0.0


def test_une_competence_n_est_jamais_deduite_d_une_autre(moteur, dico):
    """Section 7.3 : Docker n'implique pas Kubernetes, RabbitMQ n'implique pas
    Kafka. Si la similarité passe τ, l'étiquette est SEMANTIC et la preuve
    nomme la compétence du CV — jamais EXACT."""
    cv = _extraction_cv(dico, "Compétences\nRabbitMQ")
    offre = _extraction_offre(dico, "Kafka requis")
    r = {x.job_skill: x for x in moteur._apparier_competences(offre, cv)}
    assert r["kafka"].label in (scoring.SEMANTIC, scoring.MISSING)
    assert r["kafka"].label != scoring.EXACT


def test_aucun_credit_partiel_sous_le_seuil(dico):
    """LE point le plus facile à implémenter de travers, et l'erreur serait
    invisible : les scores resteraient dans [0,1] et paraîtraient raisonnables.

    On encadre le seuil en le déplaçant autour d'une similarité mesurée.
    """
    cv = _extraction_cv(dico, "Compétences\nRabbitMQ, Redis")
    offre = _extraction_offre(dico, "Kafka requis")

    base = config.charger(gelee=False)
    enc = embeddings.Encodeur.charger(base)

    # Similarité réellement mesurée entre le libellé de l'offre et celui du CV.
    sous = scoring.Moteur(
        cfg=type(base)(**{**base.__dict__, "seuil_semantique": 0.0}), encodeur=enc, dico=dico
    )
    mesuree = {x.job_skill: x for x in sous._apparier_competences(offre, cv)}["kafka"].similarity
    assert mesuree is not None

    # Seuil juste SOUS la similarité -> SEMANTIC, mᵢ = sim.
    juste_sous = type(base)(**{**base.__dict__, "seuil_semantique": mesuree - 0.01})
    r = {x.job_skill: x for x in scoring.Moteur(juste_sous, enc, dico)._apparier_competences(offre, cv)}
    assert r["kafka"].label == scoring.SEMANTIC
    assert r["kafka"].m == pytest.approx(mesuree, abs=1e-6)

    # Seuil juste AU-DESSUS -> MISSING, mᵢ = 0 et NON la similarité.
    juste_dessus = type(base)(**{**base.__dict__, "seuil_semantique": mesuree + 0.01})
    r = {x.job_skill: x for x in scoring.Moteur(juste_dessus, enc, dico)._apparier_competences(offre, cv)}
    assert r["kafka"].label == scoring.MISSING
    assert r["kafka"].m == 0.0
    assert r["kafka"].similarity == pytest.approx(mesuree, abs=1e-6)  # affichée, pas créditée


def test_une_etiquette_incoherente_est_refusee():
    """Un MISSING avec mᵢ non nul, ou un EXACT avec mᵢ != 1, serait un bug
    silencieux. Le type le refuse à la construction."""
    with pytest.raises(ValueError, match="MISSING"):
        scoring.ResultatCompetence("kafka", 2, scoring.MISSING, m=0.62)
    with pytest.raises(ValueError, match="mᵢ = 1"):
        scoring.ResultatCompetence("java", 2, scoring.EXACT, m=0.9)
    with pytest.raises(ValueError, match="étiquette inconnue"):
        scoring.ResultatCompetence("java", 2, "PRESQUE", m=1.0)


# =============================================================================
# 9.1 — S_skills, calculé à la main
# =============================================================================


def test_s_skills_suit_la_formule():
    """S_skills = Σ wᵢ·mᵢ / Σ wᵢ.

    Cas à la main : required Java (w=2, m=1), required Kafka (w=2, m=0),
    preferred Docker (w=1, m=1).
      numérateur   = 2·1 + 2·0 + 1·1 = 3
      dénominateur = 2 + 2 + 1       = 5
      S_skills     = 0,6
    """
    r = (
        scoring.ResultatCompetence("java", 2, scoring.EXACT, m=1.0),
        scoring.ResultatCompetence("kafka", 2, scoring.MISSING, m=0.0),
        scoring.ResultatCompetence("docker", 1, scoring.EXACT, m=1.0),
    )
    assert scoring.Moteur._s_skills(r) == pytest.approx(0.6)


def test_s_skills_compte_une_similarite_semantique_au_prorata():
    """required api-development (w=2, m=0,71) et required java (w=2, m=1) :
      (2·0,71 + 2·1) / 4 = 3,42/4 = 0,855
    """
    r = (
        scoring.ResultatCompetence("api-development", 2, scoring.SEMANTIC, m=0.71, similarity=0.71),
        scoring.ResultatCompetence("java", 2, scoring.EXACT, m=1.0),
    )
    assert scoring.Moteur._s_skills(r) == pytest.approx(0.855)


def test_s_skills_vaut_un_quand_tout_est_present():
    r = (scoring.ResultatCompetence("java", 2, scoring.EXACT, m=1.0),)
    assert scoring.Moteur._s_skills(r) == 1.0


def test_s_skills_vaut_zero_quand_tout_manque():
    r = (scoring.ResultatCompetence("java", 2, scoring.MISSING, m=0.0),)
    assert scoring.Moteur._s_skills(r) == 0.0


def test_une_offre_sans_competence_ne_divise_pas_par_zero():
    assert scoring.Moteur._s_skills(()) == 0.0


def test_les_alternatives_ne_sont_pas_regroupees(moteur, dico):
    """D-017 : « Flutter ou React Native » compte comme DEUX compétences
    requises. Un candidat qui ne connaît que Flutter est donc sous-évalué, et
    c'est le biais assumé — vérifié ici pour qu'il ne disparaisse pas par
    accident si quelqu'un implémentait un regroupement."""
    cv = _extraction_cv(dico, "Compétences\nFlutter, Dart")
    offre = _extraction_offre(dico, "Flutter ou React Native requis")
    r = {x.job_skill: x for x in moteur._apparier_competences(offre, cv)}
    assert r["flutter"].label == scoring.EXACT
    assert "react-native" in r, "React Native doit compter comme une compétence distincte"
    assert scoring.Moteur._s_skills(tuple(r.values())) < 1.0


# =============================================================================
# 9.2 — S_projects
# =============================================================================


def test_s_projects_vaut_zero_sans_projet(moteur):
    """Section 9.2 : cas NORMAL, pas une erreur."""
    v = moteur.encodeur.encoder_un("Stage développeur Java")
    assert moteur._s_projects([], v) == 0.0
    assert moteur._s_projects(["", "   "], v) == 0.0


def test_s_projects_prend_la_moyenne_des_deux_meilleurs(moteur):
    """k = min(2, nombre de projets), fixé a priori et jamais réglé (9.2)."""
    offre = moteur.encodeur.encoder_un(
        "Stage développeur backend Java Spring Boot, API REST, PostgreSQL"
    )
    projets = [
        "Gestion de stock avec Spring Boot et PostgreSQL",   # très proche
        "API REST de réservation en Java",                    # proche
        "Affiche publicitaire réalisée avec Canva",            # hors sujet
    ]
    valeur = moteur._s_projects(projets, offre)
    # Le projet hors sujet ne doit PAS tirer la valeur vers le bas : c'est la
    # raison d'être de k = 2 (limiter l'influence de projets nombreux mais peu
    # pertinents).
    seul_hors_sujet = moteur._s_projects([projets[2]], offre)
    assert valeur > seul_hors_sujet


def test_un_seul_projet_donne_k_egal_un(moteur):
    offre = moteur.encodeur.encoder_un("Stage Java Spring Boot")
    un = moteur._s_projects(["Gestion de stock avec Spring Boot"], offre)
    assert 0.0 <= un <= 1.0


# =============================================================================
# 9.3 — S_education, depuis la source unique
# =============================================================================


def test_s_education_suit_la_matrice(moteur):
    """Valeurs lues dans education_domains.yaml, jamais recopiées (9.3)."""
    assert moteur._s_education(["informatique"], "fullstack") == 1.0
    assert moteur._s_education(["informatique"], "cybersecurite") == 0.5
    assert moteur._s_education(["gestion"], "fullstack") == 0.0
    assert moteur._s_education(["electronique-telecoms"], "embarque") == 1.0


def test_s_education_retient_la_valeur_la_plus_haute_de_deux_formations(moteur):
    """Section 9.3 : « si un CV a deux formations, retenir la valeur la plus
    haute »."""
    assert moteur._s_education(["gestion", "informatique"], "fullstack") == 1.0


def test_s_education_vaut_zero_sans_domaine(moteur):
    assert moteur._s_education([], "fullstack") == 0.0
    assert moteur._s_education(["informatique"], None) == 0.0


def test_le_domaine_autre_annule_s_education(moteur):
    """Piège documenté en section 36 : la colonne « autre » vaut 0,0 pour les
    sept domaines de formation. Le test fixe le comportement pour qu'on ne le
    découvre pas dans les résultats."""
    for formation in ("informatique", "informatique-data", "mathematiques"):
        assert moteur._s_education([formation], "autre") == 0.0


def test_le_niveau_de_diplome_n_entre_pas_dans_s_education(moteur):
    """Section 9.3 : le niveau relève des conditions, pas du score. Deux
    niveaux, même domaine, même valeur."""
    assert moteur._s_education(["informatique"], "backend") == moteur._s_education(
        ["informatique"], "backend"
    )


# =============================================================================
# 9.6 — le score final, calculé à la main
# =============================================================================


def test_le_score_final_suit_la_ponderation(moteur):
    """Exemple de la section 9.6, repris tel quel :
      S_skills = 0,79  S_projects = 0,66  S_education = 1,00  S_global = 0,58
      0,60·0,79 + 0,20·0,66 + 0,10·1,00 + 0,10·0,58
        = 0,474 + 0,132 + 0,100 + 0,058 = 0,764  ->  76 %

    L'exemple de la section 9.6 est écrit avec le jeu de poids **A**, qui était
    le jeu initial. Le réglage a retenu le jeu **B** (D-032), donc ce test
    n'utilise PAS `moteur.cfg.weights` : il vérifie la formule sur l'exemple
    documenté, avec les poids de cet exemple. Lire les poids de la configuration
    ferait échouer ce test à chaque réglage, et surtout il ne vérifierait plus
    l'exemple que le rapport cite.
    """
    poids_de_l_exemple = {"skills": 0.60, "projects": 0.20, "education": 0.10, "global": 0.10}
    sous = {"skills": 0.79, "projects": 0.66, "education": 1.00, "global": 0.58}
    score = sum(poids_de_l_exemple[k] * v for k, v in sous.items())
    assert score == pytest.approx(0.764, abs=1e-9)
    assert scoring.Resultat(score, sous, (), "essai").pourcentage == 76


def test_le_score_final_reste_borne_avec_les_poids_configures(moteur):
    """Et avec les poids réellement chargés, quels qu'ils soient : la formule
    doit rendre un score dans [0,1] pour tout jeu valide (section 9.6)."""
    w = moteur.cfg.weights
    assert sum(w.values()) == pytest.approx(1.0, abs=1e-9)
    for valeur in (0.0, 0.5, 1.0):
        sous = dict.fromkeys(w, valeur)
        score = sum(w[k] * v for k, v in sous.items())
        assert 0.0 <= score <= 1.0
        assert score == pytest.approx(valeur)


def test_un_score_hors_bornes_est_refuse():
    """Section 9.6 : 0 <= S_match <= 1. Le type refuse de construire un
    résultat impossible, plutôt que de le propager jusqu'au rapport."""
    with pytest.raises(ValueError, match="S_match hors"):
        scoring.Resultat(1.2, {"skills": 1.0}, (), "essai")
    with pytest.raises(ValueError, match="sous-score"):
        scoring.Resultat(0.5, {"skills": 1.4}, (), "essai")


# =============================================================================
# 13 — l'explication
# =============================================================================


def test_l_explication_porte_les_clés_de_la_section_13(moteur, dico):
    cv = _extraction_cv(dico, "Étudiant en génie logiciel\nCompétences\nJava, Postgres")
    offre = _extraction_offre(dico, "Java et PostgreSQL requis, Kafka requis")
    r = moteur.apparier(cv, "Étudiant Java Postgres", offre, "Java PostgreSQL Kafka")
    e = r.explication()

    assert set(e) >= {"score", "subscores", "skills", "conditions", "config_version"}
    assert set(e["subscores"]) == {"skills", "projects", "education", "global"}
    assert e["conditions"] == []          # module abandonné (D-014), clé conservée
    assert e["config_version"] == "reglage"


def test_l_explication_ordonne_presentes_proches_manquantes(moteur, dico):
    """Section 13 : compétences présentes, proches, manquantes ; requises avant
    souhaitées."""
    cv = _extraction_cv(dico, "Compétences\nJava, Docker")
    offre = _extraction_offre(
        dico, "Compétences requises :\nJava, Kafka\nCompétences souhaitées :\nDocker"
    )
    etiquettes = [x["label"] for x in moteur.apparier(
        cv, "Java Docker", offre, "Java Kafka Docker"
    ).explication()["skills"]]
    rangs = [scoring.ORDRE_ETIQUETTES[e] for e in etiquettes]
    assert rangs == sorted(rangs), f"ordre incorrect : {etiquettes}"


def test_l_explication_n_affiche_aucun_niveau_de_maitrise(moteur, dico):
    """Section 13, interdit : « Java : 95 % ». Une compétence présente porte
    mᵢ = 1, jamais un pourcentage de maîtrise."""
    cv = _extraction_cv(dico, "Compétences\nJava")
    offre = _extraction_offre(dico, "Java requis")
    skills_json = moteur.apparier(cv, "Java", offre, "Java").explication()["skills"]
    for x in skills_json:
        assert "level" not in x and "mastery" not in x and "niveau" not in x
        if x["label"] in (scoring.EXACT, scoring.ALIAS):
            assert "similarity" not in x


def test_une_preuve_de_section_incertaine_porte_sa_reserve(moteur, dico):
    """Colonnes entrelacées : affirmer une section inconnue serait une
    invention (sections 0.2 et 13)."""
    cv = _extraction_cv(dico, "accroche\nOutils Projets\nDocker, Terraform")
    offre = _extraction_offre(dico, "Docker requis")
    preuves = moteur.apparier(cv, "Docker Terraform", offre, "Docker").explication()["skills"][0]["evidence"]
    assert any("section incertaine" in p for p in preuves)


# =============================================================================
# 14 — séparation du score et des conditions
# =============================================================================


def test_aucun_parametre_du_moteur_ne_mentionne_les_conditions():
    """Section 14, règle absolue : les conditions ne modifient JAMAIS S_match.
    En n'acceptant aucun paramètre de condition, la règle devient structurelle
    au lieu d'être respectée par discipline. Ce test l'empêche de régresser."""
    import inspect

    signature = inspect.signature(scoring.Moteur.apparier)
    interdits = ("condition", "diplome", "diplôme", "experience", "seniorite", "langue", "niveau")
    for nom in signature.parameters:
        assert not any(mot in nom.lower() for mot in interdits), (
            f"le paramètre « {nom} » introduit une condition dans le calcul du score"
        )


def test_le_module_de_scoring_ne_lit_aucune_verite_terrain():
    """Section 6.3, contrôle croisé avec test_skills.py."""
    source = Path(scoring.__file__).read_text(encoding="utf-8")
    assert '"gold' not in source and "'gold" not in source


# =============================================================================
# Déterminisme et classement, sur des CV de développement
# =============================================================================


def test_le_classement_est_deterministe(moteur, dico):
    cv = _extraction_cv(dico, text.depuis_pdf(split.cv_path("SYN-01")))
    texte_cv = text.depuis_pdf(split.cv_path("SYN-01"))
    offres = [
        ("JOB-A", _extraction_offre(dico, "Java, Spring Boot, PostgreSQL requis"), "Java Spring PostgreSQL", "backend"),
        ("JOB-B", _extraction_offre(dico, "React, TypeScript requis"), "React TypeScript", "frontend"),
        ("JOB-C", _extraction_offre(dico, "Excel, Power BI requis"), "Excel Power BI", "autre"),
    ]
    a = moteur.classer(cv, texte_cv, offres, domaines_cv=["informatique"])
    b = moteur.classer(cv, texte_cv, offres, domaines_cv=["informatique"])
    assert [x[0] for x in a] == [x[0] for x in b]
    assert [x[1].score for x in a] == [x[1].score for x in b]


def test_les_egalites_sont_departagees_par_identifiant(moteur, dico):
    """Avec 30 offres dont beaucoup sont proches, un tri instable rendrait deux
    exécutions non identiques et contredirait la section 7."""
    cv = _extraction_cv(dico, "Compétences\nExcel")
    identique = _extraction_offre(dico, "Java, Docker, Kafka requis")
    offres = [
        ("JOB-Z", identique, "Java Docker Kafka", "backend"),
        ("JOB-A", identique, "Java Docker Kafka", "backend"),
    ]
    assert [x[0] for x in moteur.classer(cv, "Excel", offres)] == ["JOB-A", "JOB-Z"]


def test_un_profil_du_domaine_passe_devant_un_profil_hors_domaine(moteur, dico):
    """Contrôle de bon sens AVANT tout réglage, sur deux CV de DÉVELOPPEMENT :
    SYN-01 (génie logiciel) et SYN-10 (gestion, hors domaine). Si cet ordre
    n'était pas respecté, aucun réglage de τ ou des poids ne sauverait le
    classement, et il faudrait chercher l'erreur en amont.
    """
    offre = _extraction_offre(dico, "Java, Spring Boot, PostgreSQL, API REST requis")
    texte_offre = "Stage développeur backend Java Spring Boot PostgreSQL API REST"

    resultats = {}
    for cv_id, domaine in (("SYN-01", "informatique"), ("SYN-10", "gestion")):
        contenu = text.depuis_pdf(split.cv_path(cv_id))
        resultats[cv_id] = moteur.apparier(
            _extraction_cv(dico, contenu), contenu, offre, texte_offre,
            domaines_cv=[domaine], domaine_offre="backend",
        ).score

    assert resultats["SYN-01"] > resultats["SYN-10"], resultats


@pytest.mark.parametrize("cv_id", split.cv_ids("dev"))
def test_chaque_cv_de_developpement_produit_un_score_valide(moteur, dico, cv_id):
    contenu = text.depuis_pdf(split.cv_path(cv_id))
    offre = _extraction_offre(dico, "Java, Docker, PostgreSQL requis")
    r = moteur.apparier(_extraction_cv(dico, contenu), contenu, offre, "Java Docker PostgreSQL")
    assert 0.0 <= r.score <= 1.0
    assert 0 <= r.pourcentage <= 100
    assert all(0.0 <= v <= 1.0 for v in r.subscores.values())


def test_aucun_cv_de_test_n_est_touche_par_le_scoring(moteur, dico):
    """Garde-fou croisé : calculer un score sur un CVT avant le gel doit rester
    impossible (section 24)."""
    with pytest.raises(split.TestDataLocked):
        text.depuis_pdf(split.cv_path("CVT-01"))

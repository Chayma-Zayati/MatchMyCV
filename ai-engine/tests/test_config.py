"""Vérifie la lecture de la configuration et les garde-fous du gel (sections 10, 24)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import config, split  # noqa: E402


# --- lecture de config/matching.yaml -----------------------------------------


def test_la_configuration_de_reglage_se_lit():
    cfg = config.charger(gelee=False)
    assert cfg.version == "reglage"
    assert cfg.gelee is False
    # Les poids ne sont pas figés en dur, pour la même raison que τ : le réglage
    # les change (jeu A au départ, jeu B après D-032). Ce qui doit rester vrai,
    # c'est que ce sont bien les quatre composants de la section 9.6, qu'ils
    # somment à 1, et qu'ils correspondent à l'un des trois jeux que la section
    # 11 autorise — un quatrième jeu signifierait qu'on a réglé hors procédure.
    assert set(cfg.weights) == {"skills", "projects", "education", "global"}
    assert sum(cfg.weights.values()) == pytest.approx(1.0, abs=1e-9)
    jeux_autorises = (
        {"skills": 0.60, "projects": 0.20, "education": 0.10, "global": 0.10},  # A
        {"skills": 0.70, "projects": 0.15, "education": 0.05, "global": 0.10},  # B
        {"skills": 0.50, "projects": 0.25, "education": 0.10, "global": 0.15},  # C
    )
    assert any(
        all(abs(cfg.weights[k] - v) < 1e-9 for k, v in jeu.items())
        for jeu in jeux_autorises
    ), (
        f"les poids {cfg.weights} ne sont aucun des trois jeux A, B ou C de la "
        "section 11 : un réglage hors procédure a eu lieu."
    )
    assert cfg.skill_weights == {"required": 2, "preferred": 1}
    # τ n'est PAS figé en dur ici. Il a valu 0,70 avant le réglage, puis 0,85
    # après l'étape 3 (D-031), et il pourrait encore bouger si un verdict de la
    # feuille `semantic_tau_*.csv` changeait. Un test qui recopierait la valeur
    # du moment échouerait à chaque réglage, et surtout il validerait une valeur
    # périmée s'il n'était pas mis à jour. Ce qui doit rester vrai, c'est que τ
    # appartient à la grille figée par D-026 : choisir un τ hors grille
    # reviendrait à étendre la grille après avoir vu les résultats.
    assert cfg.seuil_semantique in cfg.seuils_candidats, (
        f"τ = {cfg.seuil_semantique} n'est pas dans la grille "
        f"{cfg.seuils_candidats} figée par D-026."
    )
    assert cfg.top_k_projets == 2
    # Le nom porte desormais le depot complet, et la revision est figee (D-021).
    assert cfg.modele_embeddings == (
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )
    assert cfg.revision_embeddings == "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"


def test_les_seuils_candidats_sont_ceux_de_la_section_11():
    cfg = config.charger(gelee=False)
    # Grille étendue à 0,85 par D-026, AVANT toute mesure : des sigles courts
    # atteignent 0,73 de similarité sans lien de sens (aws ← UML).
    assert cfg.seuils_candidats == [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85]


def test_le_fichier_education_existe():
    """Section 9.3 : source unique de S_education, jamais recopiée dans le YAML."""
    assert config.charger(gelee=False).fichier_education.exists()


def test_aucun_poids_n_est_code_en_dur():
    """Un défaut écrit en dur masquerait une clé disparue du YAML.

    On inspecte l'arbre syntaxique, pas le texte : chercher « 0.60 » dans la
    source attraperait un commentaire et ferait échouer le test pour rien.
    Seules les constantes réellement évaluées comptent.
    """
    import ast

    arbre = ast.parse(Path(config.__file__).read_text(encoding="utf-8"))
    constantes = {
        n.value
        for n in ast.walk(arbre)
        if isinstance(n, ast.Constant) and isinstance(n.value, float)
    }
    # Tolérés : les bornes de validation (0.0, 1.0) et la tolérance flottante.
    interdites = constantes - {0.0, 1.0, 1e-9}
    assert not interdites, (
        f"constantes flottantes inattendues dans config.py : {sorted(interdites)}. "
        "Les poids, seuils et bornes viennent du YAML, jamais du code."
    )


# --- contrôles de cohérence ---------------------------------------------------


def _doc_valide() -> dict:
    with config.CONFIG_REGLAGE.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_des_poids_qui_ne_somment_pas_a_un_sont_refuses():
    """Sans ce contrôle, la borne 0 <= S_match <= 1 de la section 9.6 tombe."""
    doc = _doc_valide()
    doc["matching"]["weights"]["skills"] = 0.90
    with pytest.raises(ValueError, match="sommer à 1"):
        config._construire(doc, "essai", gelee=False)


def test_un_poids_manquant_est_refuse():
    doc = _doc_valide()
    del doc["matching"]["weights"]["global"]
    with pytest.raises(ValueError, match="exactement"):
        config._construire(doc, "essai", gelee=False)


def test_un_seuil_hors_intervalle_est_refuse():
    doc = _doc_valide()
    doc["matching"]["semantic"]["threshold"] = 1.4
    with pytest.raises(ValueError, match="hors"):
        config._construire(doc, "essai", gelee=False)


def test_requis_ne_peut_pas_peser_moins_que_souhaite():
    """Inverser les deux renverserait le sens de la section 9.1 sans rien casser
    d'autre : le score resterait dans [0,1] et l'erreur passerait inaperçue."""
    doc = _doc_valide()
    doc["matching"]["skill_weights"] = {"required": 1, "preferred": 2}
    with pytest.raises(ValueError, match="requise"):
        config._construire(doc, "essai", gelee=False)


# --- bornes de calibration : la décision 9.5 reste ouverte --------------------


def test_des_bornes_non_calculees_valent_none():
    """Tant que l'étape 1 de la section 11 n'a pas tourné, le moteur doit DIRE
    que les bornes manquent, pas inventer une valeur par défaut.

    Le cas est désormais construit à la main : `config/matching.yaml` porte les
    bornes mesurées depuis le 2026-12-02 (voir le test suivant).
    """
    doc = _doc_valide()
    doc["matching"]["calibration"] = {k: None for k in config.CLES_BORNES}
    cfg = config._construire(doc, "essai", gelee=False)
    assert cfg.bornes("global") is None
    assert cfg.bornes("proj") is None


def test_les_bornes_communes_sont_acceptees():
    doc = _doc_valide()
    doc["matching"]["calibration"] = {"a": 0.10, "b": 0.60}
    cfg = config._construire(doc, "essai", gelee=False)
    assert cfg.bornes("global") == (0.10, 0.60)
    assert cfg.bornes("proj") == (0.10, 0.60)


def test_les_bornes_separees_sont_acceptees_et_l_emportent():
    """Section 9.5, tranchée par D-019 : les bornes séparées l'emportent.
    La forme commune reste tolérée pendant le réglage (voir le test du gel)."""
    doc = _doc_valide()
    doc["matching"]["calibration"] = {
        "a": 0.10, "b": 0.60,
        "a_proj": 0.20, "b_proj": 0.75,
    }
    cfg = config._construire(doc, "essai", gelee=False)
    assert cfg.bornes("global") == (0.10, 0.60)   # retombe sur les communes
    assert cfg.bornes("proj") == (0.20, 0.75)     # les séparées l'emportent


def test_des_bornes_inversees_sont_refusees():
    """b <= a ferait diviser par zéro ou par un négatif dans cal(s) (section 9.5)."""
    doc = _doc_valide()
    doc["matching"]["calibration"] = {"a": 0.80, "b": 0.20}
    with pytest.raises(ValueError, match="invalides"):
        config._construire(doc, "essai", gelee=False).bornes("global")


# --- garde-fou du gel ---------------------------------------------------------


def test_le_reglage_est_refuse_quand_le_verrou_test_est_ouvert():
    """LE garde-fou central : on ne règle jamais en regardant le test
    (section 24, risque R8)."""
    with split.unlock_test("test automatisé du garde-fou de configuration"):
        with pytest.raises(config.ConfigurationGelee, match="refusée"):
            config.charger(gelee=False)


def test_exiger_le_gel_echoue_tant_que_frozen_est_vide():
    """État actuel du projet : frozen.yaml est vide, donc aucune évaluation du
    test n'est possible. Ce test devra être adapté AU MOMENT du gel, et ce
    changement sera visible dans le diff — c'est voulu."""
    if config.CONFIG_GELEE.read_text(encoding="utf-8").strip():
        pytest.skip("frozen.yaml est rempli : le gel a eu lieu")
    with pytest.raises(config.ConfigurationGelee, match="pas encore été gelée"):
        config.charger(gelee=True)


def test_sans_gel_le_defaut_est_le_reglage():
    if config.CONFIG_GELEE.read_text(encoding="utf-8").strip():
        pytest.skip("frozen.yaml est rempli : le gel a eu lieu")
    assert config.charger().version == "reglage"


# --- empreintes des fichiers de données --------------------------------------


def test_les_empreintes_se_calculent_sur_les_vrais_fichiers():
    emp = config.empreintes_actuelles()
    assert set(emp) == {str(p).replace("\\", "/") for p in config.FICHIERS_DONNEES}
    assert all(len(v) == 64 for v in emp.values())  # SHA-256 en hexadécimal


def test_une_configuration_gelee_sans_empreintes_est_refusee():
    """Figer les poids ne suffit pas : skills.yaml décide quelles compétences
    existent (section 24)."""
    doc = _doc_valide()
    cfg = config._construire(doc, "frozen-v1", gelee=True)
    with pytest.raises(config.EmpreinteModifiee, match="data_fingerprints"):
        config.verifier_empreintes(cfg)


def test_une_empreinte_differente_est_detectee():
    """Scénario empêché : ajouter un alias à skills.yaml après avoir vu le test.
    Sans ce contrôle, les scores changeraient et frozen.yaml n'en dirait rien."""
    doc = _doc_valide()
    doc["data_fingerprints"] = {
        str(p).replace("\\", "/"): "0" * 64 for p in config.FICHIERS_DONNEES
    }
    cfg = config._construire(doc, "frozen-v1", gelee=True)
    with pytest.raises(config.EmpreinteModifiee, match="a changé depuis le gel"):
        config.verifier_empreintes(cfg)


def test_les_empreintes_inchangees_passent():
    doc = _doc_valide()
    doc["data_fingerprints"] = config.empreintes_actuelles()
    cfg = config._construire(doc, "frozen-v1", gelee=True)
    config.verifier_empreintes(cfg)  # ne doit rien lever


def test_l_empreinte_est_lue_en_binaire(tmp_path: Path):
    """Lire en texte normaliserait les fins de ligne sous Windows : deux
    fichiers différents auraient la même empreinte."""
    a, b = tmp_path / "a.yaml", tmp_path / "b.yaml"
    a.write_bytes(b"cle: valeur\n")
    b.write_bytes(b"cle: valeur\r\n")
    assert config.empreinte(a) != config.empreinte(b)


def test_une_configuration_gelee_sans_bornes_separees_est_refusee():
    """D-019 est appliquée là où elle compte : au gel. Une configuration gelée
    qui ne porterait que `a` et `b` produirait des résultats rapportés
    contraires à la décision sans qu'aucun contrôle ne le signale."""
    doc = _doc_valide()
    doc["matching"]["calibration"] = {"a": 0.10, "b": 0.60}
    cfg = config._construire(doc, "frozen-v1", gelee=True)
    with pytest.raises(config.ConfigurationGelee, match="D-019"):
        config.verifier_bornes_separees(cfg)


def test_les_quatre_bornes_separees_passent_le_gel():
    doc = _doc_valide()
    doc["matching"]["calibration"] = {
        "a_global": 0.10, "b_global": 0.60, "a_proj": 0.20, "b_proj": 0.75
    }
    cfg = config._construire(doc, "frozen-v1", gelee=True)
    config.verifier_bornes_separees(cfg)  # ne doit rien lever
    assert cfg.bornes("global") == (0.10, 0.60)
    assert cfg.bornes("proj") == (0.20, 0.75)


def test_les_quatre_bornes_mesurees_sont_en_configuration():
    """Étape 1 de la section 11, exécutée le 2026-12-02 sur les 10 CV de
    DÉVELOPPEMENT et les 30 offres (evaluation/results/calibration.json).

    Les valeurs sont contrôlées contre le fichier de résultats plutôt que
    recopiées ici : un chiffre écrit en dur dans un test se désynchroniserait du
    jour où les bornes seraient recalculées, et le test passerait en validant
    une valeur périmée.
    """
    import json

    mesure = json.loads(
        (config.RACINE / "evaluation" / "results" / "calibration.json").read_text(
            encoding="utf-8"
        )
    )["bornes"]

    cfg = config.charger(gelee=False)
    assert set(config.CLES_BORNES) <= set(cfg.calibration)
    assert cfg.bornes("global") == (mesure["a_global"], mesure["b_global"])
    assert cfg.bornes("proj") == (mesure["a_proj"], mesure["b_proj"])
    # D-019 : les deux paires doivent être DIFFÉRENTES, sinon la décision de
    # séparer les bornes n'aurait rien changé et il faudrait le dire.
    assert cfg.bornes("global") != cfg.bornes("proj")


def test_les_bornes_separees_changent_reellement_les_sous_scores():
    """D-019 confirmée par la mesure : avec les bornes du global appliquées aux
    projets, la MÉDIANE des similarités projet calibrerait à 0, donc plus de la
    moitié des projets auraient un sous-score nul et S_projects, qui pèse 0,20,
    ne discriminerait plus rien.
    """
    import json

    from matching_engine import scoring

    mesure = json.loads(
        (config.RACINE / "evaluation" / "results" / "calibration.json").read_text(
            encoding="utf-8"
        )
    )
    mediane_projet = mesure["distribution_projets"]["mediane"]
    communes = (mesure["bornes"]["a_global"], mesure["bornes"]["b_global"])
    separees = (mesure["bornes"]["a_proj"], mesure["bornes"]["b_proj"])

    assert scoring.calibrer(mediane_projet, communes) == 0.0
    assert scoring.calibrer(mediane_projet, separees) > 0.3

"""Vérifie les embeddings : révision figée, déterminisme, cosinus (section 12).

Ces tests chargent le vrai modèle. Ils sont lents la première fois (le modèle se
télécharge), instantanés ensuite. Le modèle reste en cache entre les tests.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import config, embeddings  # noqa: E402


@pytest.fixture(scope="module")
def encodeur() -> embeddings.Encodeur:
    return embeddings.Encodeur.charger()


# --- la révision est figée ET vérifiée ---------------------------------------


def test_la_configuration_fixe_une_revision():
    """Section 12 : « nom et révision fixés ». Sans révision, une mise à jour du
    modèle en ligne changerait les similarités entre le réglage et l'évaluation,
    et aucun message ne le signalerait (section 25)."""
    cfg = config.charger(gelee=False)
    assert cfg.revision_embeddings, "aucune révision dans config/matching.yaml"
    assert len(cfg.revision_embeddings) == 40, "la révision doit être un sha complet"
    assert cfg.modele_embeddings.endswith("paraphrase-multilingual-MiniLM-L12-v2")


def test_une_configuration_sans_revision_est_refusee():
    """Le refus doit être explicite, pas un chargement silencieux de la dernière
    version disponible."""
    cfg = config.charger(gelee=False)
    sans = type(cfg)(**{**cfg.__dict__, "revision_embeddings": None})
    with pytest.raises(embeddings.RevisionInattendue, match="révision"):
        embeddings.Encodeur.charger(sans)


def test_le_modele_charge_porte_la_revision_attendue(encodeur):
    assert encodeur.revision == config.charger(gelee=False).revision_embeddings


def test_l_empreinte_depend_du_nom_et_de_la_revision(encodeur):
    """Deux exécutions d'empreintes différentes ne sont pas comparables, même
    avec des poids identiques : l'empreinte accompagne config_version."""
    autre = type(encodeur)(
        nom=encodeur.nom, revision="0" * 40, _modele=encodeur._modele, _cache={}
    )
    assert encodeur.empreinte() != autre.empreinte()
    assert len(encodeur.empreinte()) == 12


# --- dimension ----------------------------------------------------------------


def test_la_dimension_est_bien_384(encodeur):
    """Section 16 : les colonnes sont `vector(384)`. Une autre dimension
    demanderait une migration Flyway et invaliderait les bornes réglées."""
    v = encodeur.encoder_un("développeur Java")
    assert v.shape == (embeddings.DIMENSIONS_ATTENDUES,)
    assert v.dtype == np.float32


# --- déterminisme (section 7) -------------------------------------------------


def test_le_meme_texte_donne_exactement_le_meme_vecteur(encodeur):
    a = encodeur.encoder_un("développeur Java Spring Boot")
    b = encodeur.encoder_un("développeur Java Spring Boot")
    assert np.array_equal(a, b)


def test_l_ordre_dans_le_lot_ne_change_rien(encodeur):
    """Une erreur d'appariement entre textes et vecteurs produirait des scores
    plausibles mais faux, et aucun test de bornes ne la détecterait."""
    textes = ["Java Spring", "assistante marketing", "Docker Kubernetes"]
    direct = encodeur.encoder(textes)
    inverse = encodeur.encoder(list(reversed(textes)))
    for i, t in enumerate(textes):
        assert np.array_equal(direct[i], inverse[len(textes) - 1 - i]), f"décalage sur {t}"


def test_le_cache_ne_change_pas_le_resultat(encodeur):
    """Le cache existe pour le temps (critère des 30 s de la section 29), jamais
    pour le résultat."""
    texte = "ingénieur en génie logiciel orienté DevOps"
    sans_cache = embeddings.Encodeur(
        nom=encodeur.nom, revision=encodeur.revision, _modele=encodeur._modele, _cache={}
    ).encoder_un(texte)
    assert np.array_equal(encodeur.encoder_un(texte), sans_cache)


def test_la_normalisation_unicode_est_appliquee(encodeur):
    """Même règle d'identité que pour les PDF (section 17.1) : deux écritures
    Unicode du même texte doivent donner le même vecteur."""
    gras = "".join(
        chr(0x1D5EE + ord(c) - ord("a")) if "a" <= c <= "z" else c for c in "java"
    )
    assert gras != "java"
    assert np.array_equal(encodeur.encoder_un(gras), encodeur.encoder_un("java"))


# --- vecteurs normalisés et cosinus ------------------------------------------


def test_les_vecteurs_sont_normalises(encodeur):
    """Normalisés à la source : le cosinus devient un produit scalaire et une
    seule convention vaut pour tout le projet."""
    v = encodeur.encoder(["Java", "Python", "marketing digital"])
    normes = np.linalg.norm(v, axis=1)
    assert np.allclose(normes, 1.0, atol=1e-5)


def test_un_texte_vide_donne_le_vecteur_nul(encodeur):
    """Un CV sans projet est un cas NORMAL : S_projects = 0 (section 9.2). Le
    vecteur nul donne un cosinus de 0, ce qui est exactement le sens voulu."""
    for vide in ("", "   ", "\n"):
        assert np.array_equal(encodeur.encoder_un(vide), np.zeros(384, dtype=np.float32))


def test_le_cosinus_reste_dans_les_bornes(encodeur):
    """L'arithmétique flottante peut rendre 1.0000001 ; une valeur hors bornes
    propagée dans cal(s) donnerait un sous-score hors de [0,1] (section 9.6)."""
    v = encodeur.encoder_un("Java")
    assert -1.0 <= encodeur.cosinus(v, v) <= 1.0
    assert encodeur.cosinus(v, v) == pytest.approx(1.0, abs=1e-5)


def test_le_cosinus_est_symetrique(encodeur):
    a, b = encodeur.encoder(["Java backend", "développeuse Python"])
    assert encodeur.cosinus(a, b) == pytest.approx(encodeur.cosinus(b, a), abs=1e-6)


def test_le_multilingue_rapproche_le_francais_et_l_anglais(encodeur):
    """C'est la raison du choix du modèle (section 12) : le corpus est en
    français et en anglais, et des CV mélangent les deux."""
    fr, en, hors = encodeur.encoder(
        ["développeur backend Java", "Java backend developer", "assistante marketing"]
    )
    assert encodeur.cosinus(fr, en) > encodeur.cosinus(fr, hors)


def test_un_profil_hors_domaine_est_plus_loin_qu_un_profil_proche(encodeur):
    """Contrôle de bon sens avant tout réglage : si cet ordre n'était pas
    respecté, aucun seuil τ ne sauverait le classement."""
    offre = encodeur.encoder_un(
        "Stage développeur backend Java Spring Boot, API REST, PostgreSQL"
    )
    proche = encodeur.encoder_un("Étudiant en génie logiciel, Java, Spring, SQL")
    loin = encodeur.encoder_un("Étudiante en management et marketing digital, Canva")
    assert encodeur.cosinus(offre, proche) > encodeur.cosinus(offre, loin)


# --- cosinus par matrice (branche sémantique, section 8) ---------------------


def test_la_matrice_de_cosinus_correspond_aux_cosinus_un_a_un(encodeur):
    A = encodeur.encoder(["Java", "Docker"])
    B = encodeur.encoder(["Spring Boot", "Kubernetes", "marketing"])
    M = encodeur.cosinus_matrice(A, B)
    assert M.shape == (2, 3)
    for i in range(2):
        for j in range(3):
            assert M[i, j] == pytest.approx(encodeur.cosinus(A[i], B[j]), abs=1e-5)


def test_une_matrice_vide_ne_plante_pas(encodeur):
    """Cas réel : un CV dont aucune compétence n'est reconnue. La branche
    sémantique doit rendre MISSING partout, pas lever une exception."""
    A = encodeur.encoder(["Java"])
    vide = np.zeros((0, 384), dtype=np.float32)
    assert encodeur.cosinus_matrice(A, vide).shape == (1, 0)
    assert encodeur.cosinus_matrice(vide, A).shape == (0, 1)


def test_le_maximum_par_ligne_est_celui_attendu(encodeur):
    """Section 8 : simᵢ = maxⱼ cos(eᵢ, eⱼ). On vérifie que le maximum tombe sur
    la compétence la plus proche, et pas ailleurs par erreur d'axe."""
    offre = encodeur.encoder(["conteneurisation"])
    cv = encodeur.encoder(["comptabilité générale", "Docker", "Canva"])
    M = encodeur.cosinus_matrice(offre, cv)
    assert int(np.argmax(M[0])) == 1, "le maximum ne tombe pas sur Docker"

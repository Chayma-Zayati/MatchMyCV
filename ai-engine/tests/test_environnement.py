"""Vérifie l'empreinte d'environnement (section 25)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import config, environnement  # noqa: E402


def test_la_description_porte_tout_ce_qui_peut_changer_un_resultat():
    d = environnement.decrire("abc123")
    assert d["systeme"] and d["machine"] and d["python"]
    assert d["revision_modele"] == "abc123"
    assert set(d["paquets"]) == set(environnement.PAQUETS_SENSIBLES)
    assert len(d["empreinte"]) == 12


def test_les_paquets_sensibles_sont_tous_installes():
    """Si l'un manquait, l'empreinte le noterait « (absent) » et deux
    environnements incomparables pourraient paraître identiques."""
    assert "(absent)" not in environnement.versions().values()


def test_deux_descriptions_identiques_ont_la_meme_empreinte():
    a = environnement.decrire("rev")
    b = environnement.decrire("rev")
    assert a["empreinte"] == b["empreinte"]


def test_une_revision_de_modele_differente_change_l_empreinte():
    assert environnement.decrire("rev-a")["empreinte"] != environnement.decrire("rev-b")["empreinte"]


def test_comparer_ne_signale_rien_pour_le_meme_environnement():
    reference = environnement.decrire("rev")
    assert environnement.comparer(reference) == []
    assert environnement.texte_d_avertissement([]) == ""


def test_comparer_nomme_precisement_chaque_ecart():
    """Un avertissement qui dirait seulement « environnement différent » ne
    permettrait pas de décider s'il faut refaire l'évaluation."""
    reference = environnement.decrire("rev")
    reference = {
        **reference,
        "systeme": "Linux 6.1",
        "paquets": {**reference["paquets"], "torch": "2.9.0"},
        "empreinte": "0" * 12,
    }
    ecarts = environnement.comparer(reference)
    assert any("systeme" in e for e in ecarts)
    assert any("torch" in e and "2.9.0" in e for e in ecarts)

    message = environnement.texte_d_avertissement(ecarts)
    assert "ATTENTION" in message
    assert "NDCG@5" in message          # dit pourquoi c'est grave
    assert "DÉCLARER" in message        # dit quoi faire


def test_la_revision_du_modele_de_la_configuration_entre_dans_l_empreinte():
    """L'empreinte d'environnement et la révision du modèle doivent voyager
    ensemble : un même environnement avec un autre modèle n'est pas comparable."""
    cfg = config.charger(gelee=False)
    d = environnement.decrire(cfg.revision_embeddings)
    assert d["revision_modele"] == cfg.revision_embeddings

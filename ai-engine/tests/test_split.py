"""Vérifie que le garde-fou développement / test tient réellement.

Un garde-fou non testé ne garde rien. Ces tests sont là pour qu'une modification
future du module ne rouvre pas silencieusement l'accès au test.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import split  # noqa: E402


# --- le découpage lui-même ---------------------------------------------------


def test_le_decoupage_correspond_a_split_json():
    """La source de vérité est split.json, jamais le nom du fichier."""
    doc = json.loads(split.SPLIT_JSON.read_text(encoding="utf-8"))
    assert split.cv_ids("dev") == doc["dev"]
    assert split.cv_ids("test") == doc["test"]
    assert len(split.cv_ids()) == len(doc["dev"]) + len(doc["test"])


def test_dev_et_test_sont_disjoints():
    """Un CV des deux côtés invaliderait toute l'évaluation."""
    assert not set(split.cv_ids("dev")) & set(split.cv_ids("test"))


def test_un_cv_inconnu_est_refuse():
    """Un CV absent du découpage figé n'a rien à faire dans l'évaluation."""
    with pytest.raises(split.UnknownCV):
        split.split_of("CV-42")


def test_le_prefixe_ne_decide_pas_du_decoupage():
    """On ne devine jamais le découpage d'après le nom : split.json fait foi."""
    assert split.split_of("SYN-01") == "dev"
    assert split.split_of("CVT-01") == "test"


# --- le verrou ---------------------------------------------------------------


def test_le_verrou_est_ferme_au_demarrage():
    """Aucun processus ne démarre avec l'accès au test ouvert."""
    assert split.is_test_unlocked() is False


def test_lire_un_cv_de_test_est_refuse_par_defaut():
    with pytest.raises(split.TestDataLocked):
        split.cv_path("CVT-01")


def test_lire_un_cv_de_developpement_est_libre():
    chemin = split.cv_path("SYN-01")
    assert chemin.exists() and chemin.suffix == ".pdf"


def test_le_verrou_s_ouvre_avec_une_raison():
    with split.unlock_test("test automatisé du garde-fou"):
        assert split.is_test_unlocked() is True
        assert split.cv_path("CVT-01").exists()


def test_le_verrou_se_referme_seul():
    """C'est l'avantage du bloc `with` sur une variable d'environnement."""
    with split.unlock_test("test automatisé du garde-fou"):
        pass
    assert split.is_test_unlocked() is False
    with pytest.raises(split.TestDataLocked):
        split.cv_path("CVT-01")


def test_le_verrou_se_referme_meme_en_cas_d_erreur():
    with pytest.raises(ZeroDivisionError):
        with split.unlock_test("test automatisé du garde-fou"):
            1 / 0
    assert split.is_test_unlocked() is False


def test_une_raison_vide_est_refusee():
    """Sans raison, le journal d'accès ne vaudrait rien."""
    for mauvaise in ("", "   "):
        with pytest.raises(ValueError):
            with split.unlock_test(mauvaise):
                pass


# --- le journal d'accès -------------------------------------------------------


def test_chaque_acces_au_test_laisse_une_trace():
    """Le journal est la preuve que le test n'a été lu qu'une fois."""
    avant = split.JOURNAL.read_text(encoding="utf-8").count("\n") if split.JOURNAL.exists() else 0
    with split.unlock_test("test automatisé du garde-fou"):
        split.cv_path("CVT-02")
    lignes = split.JOURNAL.read_text(encoding="utf-8").strip().splitlines()
    assert len(lignes) >= avant + 3  # ouverture, lecture, fermeture

    dernieres = [json.loads(l) for l in lignes[-3:]]
    assert [d["evenement"] for d in dernieres] == ["ouverture", "lecture", "fermeture"]
    for d in dernieres:
        assert d["raison"] == "test automatisé du garde-fou"
        assert d["horodatage"] and d["commit"]


def test_lire_un_cv_de_developpement_ne_journalise_rien():
    """Le journal ne doit contenir que des accès au test, sinon il devient illisible."""
    avant = split.JOURNAL.read_text(encoding="utf-8") if split.JOURNAL.exists() else ""
    split.cv_path("SYN-02")
    apres = split.JOURNAL.read_text(encoding="utf-8") if split.JOURNAL.exists() else ""
    assert avant == apres

"""Le modèle ne peut pas être téléchargé à l'exécution — et c'est le point.

POURQUOI CE FICHIER EXISTE
==========================
La raison la plus visible est pratique : la démonstration ne doit pas dépendre
d'internet le jour de la soutenance. Ce n'est pas la plus importante.

La vraie raison est qu'un **téléchargement implicite contournerait le gel du
moteur** (D-039). `sentence-transformers` résout un nom de modèle en ligne ;
une résolution de la branche `main` pourrait rapporter une révision DIFFÉRENTE
de `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, celle qui a produit les chiffres
du rapport. Le service démarrerait, répondrait, afficherait des scores — et
personne ne saurait qu'ils ne sont plus ceux de l'évaluation.

`HF_HUB_OFFLINE=1` transforme ce risque silencieux en **échec au démarrage**.
Les tests ci-dessous vérifient les trois maillons : la révision vient d'une
source unique, l'image l'intègre à la construction, et le conteneur démarre
hors ligne.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import config  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]
DOCKERFILE = RACINE / "ai-engine" / "Dockerfile"
COMPOSE = RACINE / "docker-compose.yml"


# =============================================================================
# La révision a une source unique
# =============================================================================


def test_la_revision_vient_de_frozen_yaml_et_non_d_une_copie():
    """Le script de construction lit `frozen.yaml`, il ne recopie rien.

    Une valeur recopiée dans un Dockerfile ou dans un script pourrait diverger
    de celle que le moteur exige au chargement, et cet écart-là ne se verrait
    pas : l'image embarquerait un modèle, le moteur en attendrait un autre, et
    le message d'erreur parlerait d'autre chose.
    """
    from scripts.telecharger_modele import revision_figee

    nom, revision = revision_figee(RACINE)
    cfg = config.charger(gelee=True)
    assert nom == cfg.modele_embeddings
    assert revision == cfg.revision_embeddings


def test_aucune_revision_n_est_ecrite_en_dur_dans_le_dockerfile():
    """L'empreinte du modèle n'apparaît pas comme littéral dans l'image.

    Elle peut être CITÉE dans un commentaire d'explication ; ce qui est interdit
    est qu'une instruction la fasse entrer dans l'image, car elle deviendrait
    alors une seconde source de vérité.
    """
    lignes = DOCKERFILE.read_text(encoding="utf-8").splitlines()
    instructions = [
        ligne for ligne in lignes if ligne.strip() and not ligne.lstrip().startswith("#")
    ]
    for ligne in instructions:
        assert "e8f8c211" not in ligne, ligne


def test_l_image_telecharge_le_modele_a_la_construction():
    """Le modèle est intégré à l'image, pas récupéré au démarrage."""
    contenu = DOCKERFILE.read_text(encoding="utf-8")
    assert "RUN python ai-engine/scripts/telecharger_modele.py" in contenu
    # Et il est téléchargé AVANT que le code du moteur ne soit copié : l'ordre
    # n'est pas esthétique, il évite de réinstaller torch et de retélécharger le
    # modèle à chaque modification de l'enveloppe.
    assert contenu.index("telecharger_modele.py") < contenu.index(
        "COPY ai-engine/matching_engine/"
    )


def test_le_telechargement_est_filtre_par_une_liste_blanche():
    """Le filtre énumère des fichiers, il n'écarte pas des formats.

    Une liste noire (« pas d'ONNX, pas d'OpenVINO ») laisserait entrer en
    silence un format publié plus tard. Une liste blanche ne peut que manquer
    un fichier, et ce manque est bruyant : `sentence-transformers` refuse alors
    de charger le modèle.
    """
    from scripts.telecharger_modele import FICHIERS_UTILES, main

    source = Path(main.__code__.co_filename).read_text(encoding="utf-8")
    assert "allow_patterns=list(FICHIERS_UTILES)" in source
    assert "ignore_patterns" not in source, "une liste noire ne protège de rien"

    # Aucun joker : `*.json` ferait entrer les configurations des variantes, et
    # `*` ferait entrer les poids convertis.
    for motif in FICHIERS_UTILES:
        assert "*" not in motif and "?" not in motif, motif

    # Les quatre formats que le moteur n'utilise pas ne doivent apparaître
    # nulle part dans la liste.
    inutiles = ("onnx", "openvino", "tf_model", "rust_model", "pytorch_model.bin")
    for motif in FICHIERS_UTILES:
        assert not any(mot in motif.lower() for mot in inutiles), motif


def test_la_liste_blanche_couvre_ce_que_sentence_transformers_ouvre():
    """Les fichiers énumérés sont ceux du cache dont le moteur évalué se sert.

    Le contrôle est fait contre le cache local présent sur la machine, et non
    contre une liste écrite deux fois : si le cache qui a produit les résultats
    du rapport contient un fichier absent de la liste blanche, l'image allégée
    ne pourrait pas charger le même modèle.
    """
    from huggingface_hub import try_to_load_from_cache  # noqa: F401
    from scripts.telecharger_modele import FICHIERS_UTILES, revision_figee

    nom, revision = revision_figee(RACINE)
    from huggingface_hub.constants import HF_HUB_CACHE

    dossier = (
        Path(HF_HUB_CACHE)
        / f"models--sentence-transformers--{nom}"
        / "snapshots"
        / revision
    )
    if not dossier.exists():
        pytest.skip("pas de cache local du modèle sur cette machine")

    presents = {
        f.relative_to(dossier).as_posix()
        for f in dossier.rglob("*")
        if f.is_file() or f.is_symlink()
    }
    # README.md est la seule exception admise : c'est de la documentation, et
    # `sentence-transformers` ne l'ouvre pas.
    manquants = presents - set(FICHIERS_UTILES) - {"README.md"}
    assert not manquants, (
        "le cache du moteur évalué contient des fichiers que la liste blanche "
        f"n'autorise pas : {sorted(manquants)}"
    )


# =============================================================================
# Le conteneur démarre hors ligne, et n'expose rien
# =============================================================================


@pytest.fixture(scope="module")
def compose() -> dict:
    return yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))


def test_le_service_ai_demarre_hors_ligne(compose):
    """`HF_HUB_OFFLINE=1` est posé sur le service, pas laissé à l'habitude."""
    environnement = compose["services"]["ai"]["environment"]
    assert environnement["HF_HUB_OFFLINE"] == "1"
    assert environnement["TRANSFORMERS_OFFLINE"] == "1"


def test_ni_fastapi_ni_postgresql_n_exposent_de_port(compose):
    """Section 15 : « seuls React et Spring Boot exposent un port ».

    Exposer FastAPI permettrait de contourner Spring Boot, qui est le seul
    propriétaire des données ; exposer PostgreSQL ouvrirait une base sans
    authentification, le MVP n'en ayant pas (section 27).
    """
    for nom in ("ai", "db"):
        assert "ports" not in compose["services"][nom], nom


def test_aucune_variable_ne_permet_de_desactiver_le_gel(compose):
    """Il n'existe pas d'interrupteur pour la configuration de réglage.

    `app/moteur.py` écrit `gelee=True` en dur. Un réglage par variable
    d'environnement serait un trou : la démonstration doit tourner sur le moteur
    évalué, et cette obligation ne doit pas dépendre d'un fichier `.env`.
    """
    for nom, service in compose["services"].items():
        for cle in service.get("environment", {}):
            assert "GEL" not in cle.upper(), f"{nom}.{cle}"
    source = (RACINE / "ai-engine" / "app" / "moteur.py").read_text(encoding="utf-8")
    assert "config.charger(gelee=True)" in source


def test_l_image_de_demonstration_ne_contient_ni_le_corpus_ni_les_tests(compose):
    """`up` construit l'étape `runtime`, pas l'étape `tests`.

    L'étape `tests` embarque `dataset/` et `evaluation/` pour pouvoir exécuter
    les 300 paires dans l'image. Ce contenu n'a rien à faire dans l'image qu'on
    montre : le corpus porte les `gold_skills`, que §6.3 interdit de transmettre
    au moteur, et une image se partage encore plus facilement qu'un dépôt.
    """
    assert compose["services"]["ai"]["build"]["target"] == "runtime"
    dockerfile = DOCKERFILE.read_text(encoding="utf-8")
    runtime = dockerfile[
        dockerfile.index("FROM base AS runtime") : dockerfile.index("FROM runtime AS tests")
    ]
    for interdit in ("COPY dataset/", "COPY evaluation/", "COPY ai-engine/tests/"):
        assert interdit not in runtime, interdit


def test_le_service_de_tests_ne_demarre_jamais_tout_seul(compose):
    """`docker compose up` ne doit pas lancer une suite de tests.

    Le service `ai-tests` est derrière un profil : il n'existe que si on le
    demande. Sans ce garde-fou, `up` construirait une seconde image lourde et la
    démonstration démarrerait en exécutant des tests.
    """
    assert compose["services"]["ai-tests"]["profiles"] == ["tests"]
    assert compose["services"]["ai-tests"]["build"]["target"] == "tests"
    assert "ports" not in compose["services"]["ai-tests"]


# =============================================================================
# Le contrôle décisif : hors ligne et sans cache, le chargement ÉCHOUE
# =============================================================================


def test_sans_cache_local_et_hors_ligne_le_chargement_echoue(tmp_path):
    """Le service **refuse de partir** si le modèle n'est pas déjà présent.

    C'est-à-dire : il n'ira jamais le chercher. Le test tourne dans un
    sous-processus avec un `HF_HOME` vide et `HF_HUB_OFFLINE=1`, parce qu'il
    serait faux de modifier ces variables dans le processus de test — le modèle
    y est déjà chargé, et le cache de `huggingface_hub` est global.

    Si ce test se mettait à PASSER en silence parce que le chargement réussit,
    cela voudrait dire qu'un téléchargement a eu lieu : exactement ce que
    `HF_HUB_OFFLINE=1` doit rendre impossible.
    """
    programme = (
        "import sys; sys.path.insert(0, r'"
        + str(RACINE / "ai-engine")
        + "')\n"
        "from matching_engine import config, embeddings\n"
        "embeddings.Encodeur.charger(config.charger(gelee=True))\n"
        "print('CHARGEMENT REUSSI')\n"
    )
    environnement = dict(os.environ)
    environnement.update(
        {
            "HF_HOME": str(tmp_path / "cache-vide"),
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            # Les caches historiques sont neutralisés aussi : sans ça, le test
            # passerait sur une machine qui en garde un ailleurs.
            "HUGGINGFACE_HUB_CACHE": str(tmp_path / "cache-vide" / "hub"),
            "SENTENCE_TRANSFORMERS_HOME": str(tmp_path / "cache-vide" / "st"),
        }
    )
    execution = subprocess.run(
        [sys.executable, "-c", programme],
        capture_output=True,
        text=True,
        env=environnement,
        cwd=RACINE,
        timeout=300,
    )
    assert execution.returncode != 0, (
        "le modèle a été chargé alors que le cache était vide et le mode hors "
        "ligne actif : un téléchargement a donc eu lieu, et le gel du moteur "
        "(D-039) peut être contourné par le réseau.\n" + execution.stdout
    )
    assert "CHARGEMENT REUSSI" not in execution.stdout

"""Le garde-fou contre une image périmée, et le plancher de la suite.

Ces tests vérifient le garde-fou lui-même. Ils comptent autant que lui : un
garde-fou dont on n'a jamais vu le déclenchement n'est pas un garde-fou, c'est
une intention. Le déclenchement est donc provoqué ici en mémoire, et il l'est
aussi en vrai (`py -3 ai-engine/scripts/tests_image.py --sans-construire` après
avoir modifié un fichier de `ai-engine/`).
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "ai-engine" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import conftest as garde  # noqa: E402
import empreinte as module_empreinte  # noqa: E402

# L'empreinte du depot reel se calcule a partir de `git ls-files`, donc elle
# exige le depot. `.dockerignore` exclut `.git/` -- aucun vrai CV ni secret ne
# doit pouvoir entrer dans une image -- et ces deux tests sont donc ignores a
# l'interieur, comme le fait deja `test_gel_moteur.py` pour son controle git.
# Tout le reste du fichier tourne partout.
depot = pytest.mark.skipif(
    not (RACINE / ".git").is_dir(),
    reason="depot git absent : l'empreinte du depot ne peut pas etre calculee",
)


# -----------------------------------------------------------------------------
# L'empreinte elle-même
# -----------------------------------------------------------------------------


@depot
def test_l_empreinte_du_depot_est_stable_et_lisible() -> None:
    premiere = module_empreinte.empreinte()
    assert premiere == module_empreinte.empreinte()
    assert len(premiere) == module_empreinte.LONGUEUR
    assert all(c in "0123456789abcdef" for c in premiere)


@depot
def test_l_empreinte_couvre_le_moteur_l_enveloppe_les_donnees_et_les_tests() -> None:
    """La portée est le `ai-engine/` entier, pas un sous-ensemble choisi."""
    fichiers = module_empreinte.fichiers_suivis()
    attendus = (
        "ai-engine/matching_engine/scoring.py",
        "ai-engine/app/main.py",
        "ai-engine/data/skills.yaml",
        "ai-engine/tests/test_api.py",
        "ai-engine/requirements.txt",
        "ai-engine/Dockerfile",
    )
    for chemin in attendus:
        assert chemin in fichiers, chemin


def test_modifier_un_contenu_change_l_empreinte(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "ai-engine").mkdir()
    cible = tmp_path / "ai-engine" / "app.py"
    cible.write_text("avant", encoding="utf-8")
    monkeypatch.setattr(
        module_empreinte, "fichiers_suivis", lambda *a, **k: ["ai-engine/app.py"]
    )

    avant = module_empreinte.empreinte(racine=tmp_path)
    cible.write_text("apres", encoding="utf-8")
    assert module_empreinte.empreinte(racine=tmp_path) != avant


def test_renommer_sans_modifier_change_aussi_l_empreinte(tmp_path: Path, monkeypatch) -> None:
    """Le chemin entre dans le condensat, pas seulement le contenu.

    Sans cela, déplacer un fichier laisserait l'empreinte intacte alors que
    l'image, elle, changerait.
    """
    (tmp_path / "ai-engine").mkdir()
    (tmp_path / "ai-engine" / "a.py").write_text("meme contenu", encoding="utf-8")
    (tmp_path / "ai-engine" / "b.py").write_text("meme contenu", encoding="utf-8")

    monkeypatch.setattr(module_empreinte, "fichiers_suivis", lambda *a, **k: ["ai-engine/a.py"])
    sous_a = module_empreinte.empreinte(racine=tmp_path)
    monkeypatch.setattr(module_empreinte, "fichiers_suivis", lambda *a, **k: ["ai-engine/b.py"])
    assert module_empreinte.empreinte(racine=tmp_path) != sous_a


@depot
def test_indexer_un_fichier_ne_change_PAS_l_empreinte(tmp_path: Path) -> None:
    """Le defaut que la premiere version avait, constate en vrai.

    Elle ne retenait que les fichiers indexes. Juste apres le commit qui
    ajoutait le garde-fou, l'empreinte a donc change sans qu'aucun contenu ne
    change, et des images parfaitement a jour ont ete declarees perimees. Un
    garde-fou qui se declenche sur l'acte de commiter est un garde-fou qu'on
    apprend a ignorer.
    """
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "ai-engine").mkdir()
    (tmp_path / "ai-engine" / "nouveau.py").write_text("contenu", encoding="utf-8")

    avant = module_empreinte.empreinte(racine=tmp_path)
    subprocess.run(["git", "-C", str(tmp_path), "add", "ai-engine"], check=True)

    assert module_empreinte.empreinte(racine=tmp_path) == avant


@depot
def test_un_fichier_ignore_ne_change_pas_l_empreinte(tmp_path: Path) -> None:
    """Sinon un cache suffirait a crier au loup."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    (tmp_path / "ai-engine").mkdir()
    (tmp_path / "ai-engine" / "vrai.py").write_text("contenu", encoding="utf-8")

    avant = module_empreinte.empreinte(racine=tmp_path)
    (tmp_path / "ai-engine" / "__pycache__").mkdir()
    (tmp_path / "ai-engine" / "__pycache__" / "vrai.pyc").write_bytes(b"nimporte quoi")

    assert module_empreinte.empreinte(racine=tmp_path) == avant


def test_un_fichier_indexe_mais_absent_ne_fait_pas_exploser_le_calcul(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "ai-engine").mkdir()
    monkeypatch.setattr(
        module_empreinte, "fichiers_suivis", lambda *a, **k: ["ai-engine/disparu.py"]
    )
    attendu = hashlib.sha256()
    attendu.update(b"ai-engine/disparu.py\0")
    attendu.update(hashlib.sha256(b"<absent>").digest())
    assert module_empreinte.empreinte(racine=tmp_path) == (
        attendu.hexdigest()[: module_empreinte.LONGUEUR]
    )


# -----------------------------------------------------------------------------
# Le garde-fou, provoqué
# -----------------------------------------------------------------------------


def session(collectes: int = 10_000, arguments: tuple[str, ...] = ("ai-engine/tests",)):
    # `items` et non `testscollected` : c'est ce que le hook peut lire, pytest
    # n'affectant `testscollected` qu'apres lui.
    return SimpleNamespace(
        items=[None] * collectes,
        config=SimpleNamespace(
            args=list(arguments),
            option=SimpleNamespace(keyword=None, markexpr=None),
        ),
    )


def hors_conteneur(monkeypatch) -> None:
    monkeypatch.setattr(garde, "MARQUEUR_CONTENEUR", str(RACINE / "pas-un-conteneur"))
    monkeypatch.delenv(garde.GRAVEE, raising=False)
    monkeypatch.delenv(garde.ATTENDUE, raising=False)


def dans_un_conteneur(monkeypatch) -> None:
    # N'importe quel chemin qui existe : le marqueur n'est qu'un signal de
    # presence, et le simuler evite de lancer un conteneur pour tester un `if`.
    monkeypatch.setattr(garde, "MARQUEUR_CONTENEUR", str(Path(__file__)))


def test_hors_conteneur_le_garde_fou_ne_dit_rien(monkeypatch) -> None:
    """Sur les fichiers du dépôt, le piège n'existe pas : rien à vérifier."""
    hors_conteneur(monkeypatch)
    garde.pytest_collection_finish(session())


def test_une_image_a_jour_passe(monkeypatch) -> None:
    dans_un_conteneur(monkeypatch)
    monkeypatch.setenv(garde.GRAVEE, "abcdef1234567890")
    monkeypatch.setenv(garde.ATTENDUE, "abcdef1234567890")
    garde.pytest_collection_finish(session())


def test_un_conteneur_sans_empreinte_gravee_refuse_de_tourner(monkeypatch) -> None:
    """LE TROU DE LA PREMIERE VERSION, ferme apres l'avoir constate.

    Teste en vrai sur les images de la veille, le garde-fou n'avait rien dit :
    construites avant l'argument, elles ne gravaient aucune empreinte, et
    « pas d'empreinte » etait lu comme « hors conteneur ». L'image la plus
    perimee de toutes etait donc la seule a passer. Le signal de presence dans
    un conteneur doit etre INDEPENDANT de l'empreinte.
    """
    dans_un_conteneur(monkeypatch)
    monkeypatch.delenv(garde.GRAVEE, raising=False)
    monkeypatch.delenv(garde.ATTENDUE, raising=False)

    with pytest.raises(pytest.UsageError) as leve:
        garde.pytest_collection_finish(session())
    assert "AUCUNE" in str(leve.value)


def test_une_image_perimee_refuse_de_laisser_tourner_la_suite(monkeypatch) -> None:
    dans_un_conteneur(monkeypatch)
    monkeypatch.setenv(garde.GRAVEE, "0000000000000000")
    monkeypatch.setenv(garde.ATTENDUE, "1111111111111111")

    with pytest.raises(pytest.UsageError) as leve:
        garde.pytest_collection_finish(session())

    message = str(leve.value)
    # Le message doit NOMMER la cause et dire quoi faire : c'est tout l'objet du
    # garde-fou. Le 2026-12-06, l'echec nommait une competence.
    assert "IMAGE PERIMEE" in message
    assert "ai-tests" in message
    assert "0000000000000000" in message and "1111111111111111" in message


def test_dans_une_image_sans_empreinte_attendue_la_suite_refuse_aussi(monkeypatch) -> None:
    """Ne pas savoir doit échouer, pas passer.

    Conditionner la vérification à la présence de la variable rendrait le
    garde-fou muet précisément quand on oublie de la passer.
    """
    dans_un_conteneur(monkeypatch)
    monkeypatch.setenv(garde.GRAVEE, "abcdef1234567890")
    monkeypatch.delenv(garde.ATTENDUE, raising=False)

    with pytest.raises(pytest.UsageError) as leve:
        garde.pytest_collection_finish(session())
    assert garde.ATTENDUE in str(leve.value)


def test_une_image_construite_sans_argument_se_signale(monkeypatch) -> None:
    """`inconnue` est la valeur par défaut du Dockerfile : elle ne passe pas."""
    dans_un_conteneur(monkeypatch)
    monkeypatch.setenv(garde.GRAVEE, "inconnue")
    monkeypatch.setenv(garde.ATTENDUE, "1111111111111111")
    with pytest.raises(pytest.UsageError):
        garde.pytest_collection_finish(session())


# -----------------------------------------------------------------------------
# Le plancher
# -----------------------------------------------------------------------------


def test_une_suite_retrecie_echoue(monkeypatch) -> None:
    hors_conteneur(monkeypatch)
    with pytest.raises(pytest.UsageError) as leve:
        garde.pytest_collection_finish(session(collectes=garde.PLANCHER - 1))
    assert "SUITE RETRECIE" in str(leve.value)


def test_le_plancher_ne_s_applique_pas_a_une_selection(monkeypatch) -> None:
    """Sinon `-k` serait pénible, donc contourné, donc inutile."""
    hors_conteneur(monkeypatch)

    filtree = session(collectes=3)
    filtree.config.option.keyword = "test_le_score"
    garde.pytest_collection_finish(filtree)

    un_fichier = session(collectes=3, arguments=("ai-engine/tests/test_api.py",))
    garde.pytest_collection_finish(un_fichier)

    un_test = session(collectes=1, arguments=("ai-engine/tests/test_api.py::test_sante",))
    garde.pytest_collection_finish(un_test)


def test_le_plancher_s_applique_au_dossier_quel_que_soit_le_chemin(monkeypatch) -> None:
    hors_conteneur(monkeypatch)
    for argument in ("ai-engine/tests", "ai-engine/tests/", "tests/", r"ai-engine\tests"):
        with pytest.raises(pytest.UsageError):
            garde.pytest_collection_finish(session(collectes=1, arguments=(argument,)))


# -----------------------------------------------------------------------------
# La chaîne de construction : l'empreinte est bien posée sur les DEUX images
# -----------------------------------------------------------------------------


def test_le_dockerfile_grave_l_empreinte_sur_les_deux_etapes() -> None:
    texte = (RACINE / "ai-engine" / "Dockerfile").read_text(encoding="utf-8")
    # `ARG` ne traverse pas une etape : sans la seconde declaration, l'image de
    # tests -- justement celle qui se perime sans qu'on y pense -- ne porterait
    # pas son etiquette.
    assert texte.count("ARG EMPREINTE_AI_ENGINE") == 2
    assert texte.count("LABEL org.matchmycv.empreinte-ai-engine") == 2
    assert "ENV MATCHMYCV_EMPREINTE_IMAGE=$EMPREINTE_AI_ENGINE" in texte


def test_le_compose_passe_l_empreinte_aux_deux_services_et_l_attend_aux_tests() -> None:
    texte = (RACINE / "docker-compose.yml").read_text(encoding="utf-8")
    assert texte.count("EMPREINTE_AI_ENGINE: ${EMPREINTE_AI_ENGINE:-inconnue}") == 2
    assert "MATCHMYCV_EMPREINTE_ATTENDUE: ${EMPREINTE_AI_ENGINE:-}" in texte
    # `:-` et non `:?` : Compose interpole TOUT le fichier a chaque commande,
    # donc un `:?` ici ferait echouer `docker compose up db ai`, c'est-a-dire la
    # demonstration. L'absence est traitee dans conftest.py, qui echoue.
    assert "MATCHMYCV_EMPREINTE_ATTENDUE: ${EMPREINTE_AI_ENGINE:?" not in texte

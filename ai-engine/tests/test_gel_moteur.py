"""Le moteur évalué ne change plus — décision D-039.

POURQUOI CE TEST EXISTE
=======================
L'évaluation est **close** au tag `eval-test-v2`. Deux risques distincts, que ce
fichier ferme tous les deux :

1. **Un `eval-test-v3`.** D-036 autorisait la correction d'un bug avéré après le
   test ; elle a servi une fois (D-038). D-039 ferme cette porte : tout défaut
   trouvé pendant le développement du backend va dans les perspectives et les
   limites. Sans quoi l'évaluation ne finit jamais.
2. **Une démonstration qui ne correspond plus au rapport.** L'application
   montrée au jury doit tourner sur **exactement** le moteur évalué. Modifier
   `skills.yaml` pour faire joli sur une offre du catalogue, ou retoucher un
   seuil pour une démo, rendrait les chiffres du rapport invérifiables.

CE QUI EST SURVEILLÉ, ET CE QUI NE L'EST PAS
============================================
Surveillés : `ai-engine/matching_engine/`, `config/`, `ai-engine/data/`.
Libres : `backend/`, `frontend/`, `database/`, `ai-engine/app/` (FastAPI),
`ai-engine/tests/`, `evaluation/`, `docs/`. Le travail du 6 au 20 décembre se
fait entièrement dans ces dossiers-là.

Le manifeste `docs/moteur_fige.json` est VOLONTAIREMENT hors des trois dossiers
qu'il décrit : l'y placer modifierait ce qu'il mesure.

SI CE TEST ÉCHOUE
=================
Ce n'est pas au test de céder. Soit la modification est annulée, soit elle est
assumée : nouvelle décision dans `docs/decisions.md`, et le rapport doit alors
dire que l'application montrée n'est pas le moteur évalué. Régénérer le
manifeste pour faire passer le test serait exactement la fraude que D-039
empêche.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "ai-engine"))

MANIFESTE = RACINE / "docs" / "moteur_fige.json"


@pytest.fixture(scope="module")
def manifeste() -> dict:
    assert MANIFESTE.exists(), (
        f"{MANIFESTE.relative_to(RACINE)} est absent : le gel du moteur (D-039) "
        "n'est plus vérifiable."
    )
    return json.loads(MANIFESTE.read_text(encoding="utf-8"))


def _empreinte(chemin: Path) -> str:
    """SHA-256 des octets, fins de ligne normalisées (CRLF -> LF).

    Pourquoi normaliser : le dépôt est cloné avec conversion automatique des
    fins de ligne, donc `scoring.py` pèse 18 555 octets sous Windows et 18 105
    sous Linux pour un texte identique. Une empreinte sur les octets bruts
    échouerait sur toute machine autre que celle du gel — le test ne dirait
    plus « le moteur a changé » mais « vous n'êtes pas sur Windows », et on
    prendrait l'habitude de l'ignorer.

    Le contrôle strict existe par ailleurs : `test_l_arbre_est_identique_au_tag`
    interroge git, qui compare au tag en tenant compte de ses propres
    conversions.
    """
    return hashlib.sha256(chemin.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_aucun_fichier_du_moteur_n_a_change(manifeste):
    """Chaque fichier du moteur évalué a toujours son empreinte du tag."""
    ecarts = []
    for nom, attendue in manifeste["empreintes"].items():
        chemin = RACINE / nom
        if not chemin.exists():
            ecarts.append(f"  {nom} : SUPPRIMÉ")
            continue
        obtenue = _empreinte(chemin)
        if obtenue != attendue:
            ecarts.append(
                f"  {nom}\n"
                f"    {manifeste['tag']} : {attendue[:16]}…\n"
                f"    disque          : {obtenue[:16]}…"
            )
    assert not ecarts, (
        "Le moteur a changé depuis le tag "
        f"{manifeste['tag']}, ce que D-039 interdit :\n"
        + "\n".join(ecarts)
        + "\n\nL'évaluation est close. Un défaut trouvé maintenant va dans les "
        "perspectives et les limites, pas dans un eval-test-v3. Et la "
        "démonstration doit tourner sur le moteur évalué, sinon elle ne "
        "correspond plus aux chiffres du rapport.\n"
        "Ne régénérez PAS le manifeste pour faire passer ce test : annulez la "
        "modification, ou assumez-la par une décision écrite."
    )


def test_aucun_fichier_n_a_ete_ajoute_au_moteur(manifeste):
    """Un fichier AJOUTÉ change le moteur autant qu'un fichier modifié.

    Sans ce test, un `skills_extra.yaml` ou un `scoring_v2.py` passerait
    inaperçu : les empreintes des fichiers connus seraient toutes justes.
    """
    attendus = set(manifeste["empreintes"])
    trouves = set()
    for dossier in manifeste["dossiers_surveilles"]:
        base = RACINE / dossier
        for chemin in base.rglob("*"):
            if not chemin.is_file():
                continue
            # `__pycache__` est produit par l'interpréteur, pas par nous.
            if "__pycache__" in chemin.parts or chemin.suffix == ".pyc":
                continue
            trouves.add(chemin.relative_to(RACINE).as_posix())
    intrus = sorted(trouves - attendus)
    assert not intrus, (
        "Fichiers ajoutés dans le moteur figé, ce que D-039 interdit :\n  "
        + "\n  ".join(intrus)
        + "\n\nLe développement du backend se fait dans backend/, frontend/, "
        "database/ et ai-engine/app/, jamais dans matching_engine/, config/ "
        "ni data/."
    )


def test_le_manifeste_couvre_bien_les_trois_dossiers(manifeste):
    """Garde-fou du garde-fou : un manifeste vidé ne doit pas passer."""
    assert manifeste["tag"] == "eval-test-v2"
    assert set(manifeste["dossiers_surveilles"]) == {
        "ai-engine/matching_engine",
        "config",
        "ai-engine/data",
    }
    # 16 fichiers au tag : 11 modules, 3 fichiers de données, 2 configurations.
    assert len(manifeste["empreintes"]) == 16, len(manifeste["empreintes"])
    for cle in ("skills.yaml", "education_domains.yaml", "frozen.yaml", "scoring.py"):
        assert any(k.endswith(cle) for k in manifeste["empreintes"]), cle


def test_la_configuration_gelee_reste_celle_qui_a_produit_les_resultats(manifeste):
    """Contrôle croisé : les valeurs rapportées, pas seulement les empreintes.

    Deux verrous valent mieux qu'un. Si le manifeste était régénéré par
    inadvertance, ce test continuerait d'échouer dès que τ, les poids ou les
    bornes changent — ce sont les valeurs écrites dans le rapport.
    """
    del manifeste
    from matching_engine import config

    cfg = config.charger(gelee=True)
    assert cfg.version == "frozen-v1"
    assert cfg.seuil_semantique == 0.85
    assert cfg.weights == {
        "skills": 0.70,
        "projects": 0.15,
        "education": 0.05,
        "global": 0.10,
    }
    assert cfg.calibration["a_global"] == 0.2868
    assert cfg.calibration["b_global"] == 0.5596
    assert cfg.calibration["a_proj"] == 0.1093
    assert cfg.calibration["b_proj"] == 0.4207
    assert cfg.revision_embeddings == "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"


def test_l_arbre_est_identique_au_tag():
    """Contrôle strict, par git : aucun écart avec `eval-test-v2`.

    Plus fort que les empreintes — git voit aussi un renommage ou un fichier
    devenu exécutable — mais il exige un dépôt git et le tag. Ignoré quand l'un
    des deux manque (archive téléchargée, clone sans tags), auquel cas les
    empreintes du manifeste restent le filet.
    """
    import subprocess

    try:
        present = subprocess.run(
            ["git", "rev-parse", "--verify", "eval-test-v2"],
            cwd=RACINE, capture_output=True, text=True,
        )
    except FileNotFoundError:  # pragma: no cover — machine sans git
        pytest.skip("git absent : seules les empreintes du manifeste s'appliquent")
    if present.returncode != 0:
        pytest.skip("tag eval-test-v2 absent de ce clone")

    ecart = subprocess.run(
        ["git", "diff", "--stat", "eval-test-v2", "--",
         "ai-engine/matching_engine", "config", "ai-engine/data"],
        cwd=RACINE, capture_output=True, text=True, check=True,
    )
    assert not ecart.stdout.strip(), (
        "git signale un écart entre l'arbre de travail et eval-test-v2 dans le "
        "moteur figé (D-039) :\n" + ecart.stdout
    )

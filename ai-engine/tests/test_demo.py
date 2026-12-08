"""Les CV de démonstration sont des COPIES, pas une seconde source.

`demo/` existe pour la soutenance : quatre PDF renommés d'après ce qu'ils
illustrent, à déposer devant le jury. Le risque est connu et il est le même que
partout ailleurs dans ce dépôt — une copie finit par diverger de son original,
et personne ne s'en aperçoit. Ici la divergence serait sournoise : le jury
verrait des scores calculés sur un CV que l'évaluation n'a jamais vu.

Trois viennent du développement (`SYN-*`) et **un seul** du test (`CVT-01`,
D-045), nommé explicitement. Ces tests n'autorisent aucun autre `CVT-*`, et le
contrôle porte sur le contenu des fichiers, pas sur leurs noms.

Ces tests n'exigent ni base, ni moteur, ni réseau.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
DEMO = RACINE / "demo"
SYNTHETIQUES = RACINE / "dataset" / "cvs" / "synthetic"
TEST = RACINE / "dataset" / "cvs" / "test"

# Le nom affiché face à son original. Ce couple EST la documentation :
# `demo/README.md` le répète pour une lectrice, ce test le vérifie.
COPIES = {
    "CV-demo-fullstack.pdf": "SYN-01.pdf",
    "CV-demo-deux-colonnes.pdf": "SYN-07.pdf",
    "CV-demo-hors-domaine.pdf": "SYN-10.pdf",
}

# Le SEUL CV de test autorisé dans `demo/` (D-045), et il est nommé ici, pas
# détecté par un motif. Mesuré le 2026-12-08 : sur les 12 CV de test, 6 portent
# un avertissement de segmentation, mais `CVT-01` est le **seul** dont une
# preuve porte `section_fiable = false`, donc le seul qui fait apparaître le
# badge « section incertaine » à l'écran. Sans lui, le meilleur argument
# d'explicabilité du projet reste invisible pendant la démonstration.
#
# Ce n'est PAS une réutilisation du test au sens de §24 : l'évaluation est close
# (D-039), le moteur est gelé, et afficher ce CV ne modifie ni `skills.yaml`, ni
# τ, ni les poids, ni une métrique. Afficher un résultat n'est pas régler.
COPIE_DE_TEST = {"CV-demo-section-incertaine.pdf": "CVT-01.pdf"}


def _empreinte(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


@pytest.mark.parametrize(("copie", "original"), sorted(COPIES.items()))
def test_chaque_cv_de_demo_est_son_original_a_l_octet(copie: str, original: str) -> None:
    attendu = SYNTHETIQUES / original
    obtenu = DEMO / copie
    assert obtenu.is_file(), f"{copie} manque dans demo/"
    assert _empreinte(obtenu) == _empreinte(attendu), (
        f"{copie} ne correspond plus à {original}. Une démonstration faite sur un "
        "CV que l'évaluation n'a jamais vu ne prouverait rien."
    )


@pytest.mark.parametrize(("copie", "original"), sorted(COPIE_DE_TEST.items()))
def test_le_cv_de_test_autorise_est_son_original_a_l_octet(copie: str, original: str) -> None:
    """Même contrôle, et il compte davantage ici (D-045).

    Les scores affichés sur ce CV **sont** ceux de l'évaluation : s'il divergeait
    de son original, la démonstration montrerait des chiffres qui ne sont dans
    aucun résultat rapporté.
    """
    attendu = TEST / original
    obtenu = DEMO / copie
    assert obtenu.is_file(), f"{copie} manque dans demo/"
    assert _empreinte(obtenu) == _empreinte(attendu), (
        f"{copie} ne correspond plus à {original}. Les scores de ce CV sont ceux "
        "de l'évaluation ; une copie divergente les rendrait faux."
    )


def test_demo_ne_contient_aucun_autre_cv_de_test() -> None:
    """Un seul `CVT-*` est autorisé, et il est nommé (D-045).

    Les CV de test servent une seule fois, après le gel (§5.3). L'exception de
    D-045 porte sur **un** fichier, pour une raison mesurée ; elle ne rouvre pas
    le dossier aux douze.
    """
    noms = [fichier.name for fichier in DEMO.glob("*.pdf")]
    assert noms, "demo/ ne contient aucun PDF"

    autorises = set(COPIES) | set(COPIE_DE_TEST)
    assert set(noms) == autorises, "un PDF de demo/ n'est pas décrit par ce test"

    venus_du_test = {
        nom for nom in noms if _empreinte(DEMO / nom) in {_empreinte(p) for p in TEST.glob("*.pdf")}
    }
    assert venus_du_test == set(COPIE_DE_TEST), (
        "un CV de test non autorisé se trouve dans demo/ : "
        f"{sorted(venus_du_test - set(COPIE_DE_TEST))}. Le contrôle porte sur le "
        "CONTENU, pas sur le nom : renommer un CVT ne le fait pas passer."
    )

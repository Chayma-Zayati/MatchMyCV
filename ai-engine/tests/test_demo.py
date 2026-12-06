"""Les CV de démonstration sont des COPIES, pas une seconde source.

`demo/` existe pour la soutenance : trois PDF renommés d'après ce qu'ils
illustrent, à déposer devant le jury. Le risque est connu et il est le même que
partout ailleurs dans ce dépôt — une copie finit par diverger de son original,
et personne ne s'en aperçoit. Ici la divergence serait sournoise : le jury
verrait des scores calculés sur un CV que l'évaluation n'a jamais vu.

Ces tests n'exigent ni base, ni moteur, ni réseau.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
DEMO = RACINE / "demo"
SYNTHETIQUES = RACINE / "dataset" / "cvs" / "synthetic"

# Le nom affiché face à son original. Ce couple EST la documentation :
# `demo/README.md` le répète pour une lectrice, ce test le vérifie.
COPIES = {
    "CV-demo-fullstack.pdf": "SYN-01.pdf",
    "CV-demo-deux-colonnes.pdf": "SYN-07.pdf",
    "CV-demo-hors-domaine.pdf": "SYN-10.pdf",
}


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


def test_demo_ne_contient_aucun_cv_de_test() -> None:
    """Les `CVT-*` servent une seule fois, après le gel (§5.3).

    Ils n'ont rien à faire dans un dossier qu'on ouvre devant un jury, et les
    déposer en démonstration reviendrait à les réutiliser.
    """
    noms = [fichier.name for fichier in DEMO.glob("*.pdf")]
    assert noms, "demo/ ne contient aucun PDF"
    assert not [nom for nom in noms if nom.upper().startswith("CVT")]
    assert set(noms) == set(COPIES), "un PDF de demo/ n'est pas décrit par ce test"

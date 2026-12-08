"""Les octets des deux fichiers de données doivent être les mêmes partout.

POURQUOI CE TEST EXISTE. `config/frozen.yaml` enregistre le SHA-256 des
**octets bruts** de `skills.yaml` et `education_domains.yaml`, et
`matching_engine/config.py` les recalcule de la même façon au chargement
(`gelee=True`). Une conversion de fins de ligne change donc l'empreinte sans
changer une seule valeur du dictionnaire.

Ce n'est pas une crainte : le 2026-12-08, l'essai de clone neuf a montré que le
service `ai` REFUSAIT DE DÉMARRER dans un clone propre, le dépôt de travail
portant ces fichiers en CRLF et un clone les recevant en LF. `.gitattributes`
fixe désormais `eol=crlf` pour ces deux chemins précis, et ce test vérifie que la
règle est là ET qu'elle produit l'effet attendu sur le disque.

Pourquoi deux contrôles et non un : `git check-attr` dit ce que Git a l'intention
de faire, les octets disent ce qui est réellement arrivé. Une règle juste sur un
fichier jamais recoché laisserait passer précisément le cas qui a échoué.

Aucune base, aucun moteur, aucun réseau. Le premier contrôle demande `.git` et
s'ignore sans lui (dans une image, `.dockerignore` l'exclut).
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[2]
FROZEN = RACINE / "config" / "frozen.yaml"

# Les chemins dont `frozen.yaml` enregistre l'empreinte. Ils sont écrits ici ET
# relus dans `frozen.yaml` par le dernier test : si le gel en surveillait un
# troisième, ce test le dirait au lieu de l'ignorer.
SURVEILLES = (
    "ai-engine/data/skills.yaml",
    "ai-engine/data/education_domains.yaml",
)


def _empreintes_gelees() -> dict[str, str]:
    contenu = yaml.safe_load(FROZEN.read_text(encoding="utf-8"))
    for cle in ("data_fingerprints",):
        if isinstance(contenu.get(cle), dict):
            return contenu[cle]
    # Repli : la section est trouvée par ses clés, pas par son nom, pour que le
    # test ne dépende pas d'un nom de section qu'il n'a pas choisi.
    for valeur in contenu.values():
        if isinstance(valeur, dict) and set(SURVEILLES).issubset(valeur):
            return valeur
    raise AssertionError(f"aucune section d'empreintes trouvée dans {FROZEN}")


@pytest.mark.parametrize("chemin", SURVEILLES)
def test_git_sort_ces_fichiers_en_crlf(chemin: str) -> None:
    if not (RACINE / ".git").exists() or shutil.which("git") is None:
        pytest.skip("hors dépôt Git : le contrôle des octets ci-dessous suffit")

    resultat = subprocess.run(
        ["git", "-C", str(RACINE), "check-attr", "eol", "--", chemin],
        capture_output=True,
        text=True,
        check=True,
    )
    assert resultat.stdout.strip().endswith("eol: crlf"), (
        f"{chemin} n'est pas fixé en CRLF par .gitattributes : "
        f"« {resultat.stdout.strip()} ». Un clone propre le recevrait en LF, "
        "son SHA-256 ne correspondrait plus à config/frozen.yaml, et le service "
        "`ai` refuserait de démarrer."
    )


@pytest.mark.parametrize("chemin", SURVEILLES)
def test_les_octets_sur_le_disque_portent_bien_des_crlf(chemin: str) -> None:
    octets = (RACINE / chemin).read_bytes()
    crlf = octets.count(b"\r\n")
    lf_seuls = octets.count(b"\n") - crlf

    assert crlf > 0, f"{chemin} ne contient aucun CRLF"
    assert lf_seuls == 0, (
        f"{chemin} contient {lf_seuls} fin(s) de ligne LF isolée(s). Le fichier a "
        "été écrit ou recoché sans la règle de .gitattributes ; son empreinte ne "
        "correspond plus à celle du gel."
    )


@pytest.mark.parametrize("chemin", SURVEILLES)
def test_l_empreinte_sur_le_disque_est_celle_du_gel(chemin: str) -> None:
    """Le contrôle qui compte : c'est celui que le démarrage de `ai` refait.

    Il est ici en plus du chargement du moteur parce qu'il nomme la CAUSE. Un
    échec de `charger(gelee=True)` dit « un fichier de données a changé » ; cette
    assertion dit lequel, et les deux tests ci-dessus disent pourquoi.
    """
    attendu = _empreintes_gelees()[chemin]
    obtenu = hashlib.sha256((RACINE / chemin).read_bytes()).hexdigest()

    assert obtenu == attendu, (
        f"{chemin} : empreinte {obtenu[:12]}… sur le disque, {attendu[:12]}… dans "
        "config/frozen.yaml. Première chose à vérifier : les fins de ligne."
    )


def test_le_gel_ne_surveille_pas_un_troisieme_fichier() -> None:
    """Sinon la règle de fins de ligne ne le couvrirait pas, et en silence."""
    assert set(_empreintes_gelees()) == set(SURVEILLES)

"""Vérifie le rattachement du diplôme à un domaine de formation (section 9.3)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import config, education, sections, split, text  # noqa: E402


@pytest.fixture(scope="module")
def regles() -> Path:
    return config.charger(gelee=False).fichier_education


# --- les dix CV de développement, un par un ---------------------------------
#
# Attendus écrits à la main en lisant la section Formation de chaque CV, pas
# recopiés depuis la sortie du module : un attendu copié depuis le résultat ne
# teste rien.

ATTENDUS = {
    "SYN-01": ("informatique",),                      # Génie logiciel ; Sciences de l'informatique
    "SYN-02": ("informatique",),                      # Sciences de l'informatique
    "SYN-03": ("informatique",),                      # Computer Science (CV en anglais)
    "SYN-04": ("gestion", "informatique", "informatique-data"),  # Data Science + informatique de gestion
    "SYN-05": ("informatique-securite",),             # Sécurité des systèmes ; réseaux
    "SYN-06": ("informatique",),                      # Informatique
    "SYN-07": ("informatique",),                      # Cycle ingénieur en génie logiciel
    "SYN-08": ("mathematiques",),                     # Statistique ; mathématiques appliquées
    "SYN-09": ("electronique-telecoms",),             # Systèmes embarqués ; électronique
    "SYN-10": ("gestion",),                           # Management et marketing ; gestion
}


@pytest.mark.parametrize("cv_id", sorted(ATTENDUS))
def test_chaque_cv_de_developpement_est_rattache(cv_id: str, regles: Path):
    segmentation = sections.decouper(text.depuis_pdf(split.cv_path(cv_id)))
    trouves = education.domaines_de_formation(
        segmentation.texte_de("formation"), regles
    )
    assert trouves == ATTENDUS[cv_id]


def test_aucun_cv_de_developpement_ne_tombe_dans_autre(regles: Path):
    """`autre` vaut 0.0 pour toutes les colonnes (D-016). Si un CV y tombait,
    S_education serait inerte pour lui et il faudrait le savoir, pas le
    découvrir dans les résultats."""
    for cv_id in split.cv_ids("dev"):
        segmentation = sections.decouper(text.depuis_pdf(split.cv_path(cv_id)))
        trouves = education.domaines_de_formation(
            segmentation.texte_de("formation"), regles
        )
        assert education.DOMAINE_INCONNU not in trouves, cv_id


# --- la règle qui compte : spécialité contre générique ----------------------


def test_une_specialite_ecarte_le_generique_sur_la_meme_ligne(regles: Path):
    """« Master Sécurité des systèmes informatiques » contient « informatique ».

    Sans cette règle, le CV serait rattaché à `informatique-securite` ET à
    `informatique`, et comme la section 9.3 garde la valeur la plus haute, une
    offre backend passerait de 0,5 à 1,0 : les lignes spécialisées de la matrice
    perdraient tout effet. C'est le cas réel de SYN-05.
    """
    trouves = education.domaines_de_formation(
        "Master 1 Sécurité des systèmes informatiques", regles
    )
    assert trouves == ("informatique-securite",)


def test_la_specialite_n_ecarte_le_generique_que_sur_sa_propre_ligne(regles: Path):
    """Un CV qui cumule une licence d'informatique générale et un master data
    doit garder les deux : ce sont deux formations distinctes, et la section 9.3
    prévoit explicitement de retenir la meilleure valeur des deux."""
    trouves = education.domaines_de_formation(
        "Master 1 Data Science\nLicence en informatique", regles
    )
    assert set(trouves) == {"informatique-data", "informatique"}


# --- normalisation ----------------------------------------------------------


def test_les_accents_et_la_casse_sont_indifferents(regles: Path):
    for ecriture in ("Électronique", "electronique", "ÉLECTRONIQUE", "Electronique"):
        assert education.domaines_de_formation(ecriture, regles) == (
            "electronique-telecoms",
        )


def test_un_cv_en_anglais_est_rattache(regles: Path):
    """Section 6.1 : les CV peuvent être en anglais. Sans mots-clés anglais,
    SYN-03 tomberait dans `autre`."""
    assert education.domaines_de_formation(
        "Master 1 in Computer Science", regles
    ) == ("informatique",)


# --- l'échec, et ce qu'il coûte ---------------------------------------------


def test_un_diplome_non_reconnu_donne_autre(regles: Path):
    """Et non une liste vide : `scoring._s_education` doit recevoir un domaine
    valide, pas une absence à interpréter."""
    assert education.domaines_de_formation(
        "Master 1 en droit des affaires", regles
    ) == (education.DOMAINE_INCONNU,)


def test_une_section_formation_vide_donne_autre(regles: Path):
    assert education.domaines_de_formation("", regles) == (
        education.DOMAINE_INCONNU,
    )


def test_un_fichier_sans_mots_cles_leve(tmp_path: Path):
    """Le silence serait pire que l'erreur : sans bloc `formation_keywords`,
    S_education vaudrait 0 pour tout le monde sans que rien ne le signale.
    C'est exactement la panne constatée le 2026-12-03."""
    faux = tmp_path / "regles.yaml"
    faux.write_text("version: test\nmatrix: {}\n", encoding="utf-8")
    with pytest.raises(education.ReglesIncompletes, match="formation_keywords"):
        education.charger_mots_cles(faux)


def test_un_fichier_absent_leve(tmp_path: Path):
    with pytest.raises(education.ReglesIntrouvables):
        education.charger_mots_cles(tmp_path / "inexistant.yaml")


# --- provenance des mots-clés ----------------------------------------------


def test_les_mots_cles_sont_dans_le_fichier_de_regles_et_nulle_part_ailleurs(
    regles: Path,
):
    """Section 9.3 : `education_domains.yaml` est la source unique. Un mot-clé
    recopié dans le code Python serait une seconde source, qui divergerait."""
    source = Path(education.__file__).read_text(encoding="utf-8")
    mots_cles = education.charger_mots_cles(regles)
    # Les NOMS de domaine, eux, ont le droit d'apparaître dans le code : la
    # règle « la spécialité écarte le générique » doit bien les nommer. On ne
    # contrôle donc que les mots-clés qui ne sont pas des noms de domaine.
    noms_de_domaine = set(mots_cles)
    for domaine, mots in mots_cles.items():
        for mot in mots:
            if mot in noms_de_domaine:
                continue
            assert f'"{mot}"' not in source, (
                f"« {mot} » ({domaine}) est codé en dur dans education.py : "
                "le fichier de règles doit rester la source unique."
            )


def test_tous_les_domaines_de_la_matrice_ont_des_mots_cles_sauf_autre(regles: Path):
    """Un domaine de la matrice sans mot-clé serait inatteignable, donc une
    ligne morte du tableau."""
    import yaml

    donnees = yaml.safe_load(regles.read_text(encoding="utf-8"))
    de_la_matrice = set(donnees["matrix"])
    avec_mots = set(education.charger_mots_cles(regles))
    assert de_la_matrice - avec_mots == {education.DOMAINE_INCONNU}

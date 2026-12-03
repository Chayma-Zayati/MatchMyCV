"""Même contenu, autre mise en page : le contrôle de robustesse de D-027.

POURQUOI CE FICHIER EXISTE
==========================
Le correctif de détection des colonnes (D-027) n'a pu être développé que sur
SYN-07 et SYN-09, les deux seuls CV de développement à deux colonnes. Or il
comptera sur **8 CV de test sur 12** (7 à deux colonnes, plus CVT-01 en mise en
page mixte), et la section 24 interdit de toucher au moteur après le gel : une
mauvaise surprise découverte au test ne serait plus corrigeable, seulement
rapportable.

Ces tests comblent l'écart sans toucher aux données de test. Les fixtures de
`fixtures/layouts/` sont des CV de DÉVELOPPEMENT à une colonne, dont le
découpage est déjà correct, rendus à nouveau en PDF sur deux colonnes — et un en
mise en page mixte, le cas de CVT-01 que rien ne couvrait. L'extraction doit en
retrouver les mêmes sections, les mêmes projets et les mêmes compétences.

CE QUE CES TESTS ONT TROUVÉ
===========================
Trois défauts réels, tous invisibles sur SYN-07 et SYN-09, tous corrigés :

1. `BLANC_SEPARATEUR` exprimé en fraction de la largeur de page (8 %, soit
   47,6 pt). Dans un CV dont la colonne de gauche est presque pleine, le blanc
   entre colonnes ne fait que 20 pt : le texte de droite FUYAIT dans la colonne
   de gauche (« Outils : Git, Maven, IntelliJ, Postman PostgreSQL »). Le seuil
   est maintenant calibré sur l'espacement entre mots de la page.

2. Détection par regroupement des DÉBUTS de ligne. Elle marchait parce que les
   colonnes de SYN-07 et SYN-09 sont décalées verticalement. Dès que les
   colonnes sont alignées ligne à ligne — la disposition la plus courante —
   aucune ligne ne commence à droite et la détection échouait complètement
   (SYN-08-2col). On cherche maintenant l'abscisse où la colonne de droite
   commence, attestée aussi par les blancs francs au sein des lignes.

3. Les retours à la ligne en colonne étroite créaient de FAUX titres de projet
   (« PostgreSQL », « Express back end », « TypeScript ») : SYN-01 passait de 2
   à 3 projets, SYN-03 de 2 à 4. `S_projects` retenant les deux meilleurs
   (section 9.2), le score en dépendait. Les continuations en retrait sont
   maintenant recollées.

CE QUE CES TESTS NE PROUVENT PAS
================================
Le contrôle est RELATIF : il compare la mise en page B à la mise en page A. Si
le découpage à une colonne était déjà faux, il passerait quand même. Il mesure
la robustesse à la mise en page — le décalage dev / test visé par D-027 — et non
la justesse du découpage, qui relève de `test_sections.py`.

Il reste aussi des cas non couverts, à déclarer dans le rapport : trois colonnes,
une continuation sans retrait, un CV sur deux pages dont la mise en page change
d'une page à l'autre.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import sections, skills, split, text  # noqa: E402

LAYOUTS = Path(__file__).resolve().parent / "fixtures" / "layouts"

#: (fichier de la fixture, CV d'origine). Les fixtures sont commitées : aucun
#: besoin de reportlab pour lancer les tests sur un clone propre.
FIXTURES = [
    ("SYN-01-2col.pdf", "SYN-01"),
    ("SYN-02-2col.pdf", "SYN-02"),
    ("SYN-03-2col.pdf", "SYN-03"),
    ("SYN-04-2col.pdf", "SYN-04"),
    ("SYN-08-2col.pdf", "SYN-08"),
    ("SYN-06-mixte.pdf", "SYN-06"),
]


def _profil(texte: str) -> dict:
    """Ce qui doit survivre à un changement de mise en page.

    On ne compare PAS le texte brut : l'ordre des sections change forcément,
    puisqu'on lit la colonne de gauche entière avant celle de droite. Ce qui
    doit être identique, c'est ce dont le moteur se sert.
    """
    segmentation = sections.decouper(texte)
    dictionnaire = skills.Dictionnaire.charger()
    return {
        "sections": frozenset(
            "+".join(s.canoniques) for s in segmentation.sections
        ),
        "projets": tuple(sorted(sections.projets(segmentation))),
        "competences": frozenset(
            identifiant for _, _, _, identifiant in dictionnaire.occurrences(texte)
        ),
        "fiable": segmentation.est_fiable,
    }


@pytest.fixture(scope="module")
def profils() -> dict:
    return {
        fixture: (
            _profil(text.depuis_pdf(split.cv_path(cv_id))),
            _profil(text.depuis_pdf(LAYOUTS / fixture)),
        )
        for fixture, cv_id in FIXTURES
    }


@pytest.mark.parametrize("fixture", [f for f, _ in FIXTURES])
def test_la_fixture_est_bien_detectee_comme_multi_colonnes(fixture: str):
    """Sans ce test, une régression de la détection se présenterait comme un
    écart de sections, bien plus difficile à diagnostiquer."""
    import pdfplumber

    with pdfplumber.open(LAYOUTS / fixture) as pdf:
        detectee = [
            text._gouttiere(text._lignes_de_mots(p), float(p.width))
            for p in pdf.pages
        ]
    assert any(x is not None for x in detectee), (
        f"{fixture} n'est plus reconnue comme multi-colonnes : la détection a "
        "régressé, et les autres tests de ce fichier passeraient pour la "
        "mauvaise raison."
    )


@pytest.mark.parametrize("fixture", [f for f, _ in FIXTURES])
def test_les_memes_sections_sont_retrouvees(fixture: str, profils: dict):
    une_colonne, autre = profils[fixture]
    assert autre["sections"] == une_colonne["sections"]


@pytest.mark.parametrize("fixture", [f for f, _ in FIXTURES])
def test_les_memes_projets_sont_retrouves(fixture: str, profils: dict):
    """Le test le plus exigeant : titres ET descriptions, à l'identique.

    C'est lui qui a révélé les faux titres de projet issus des retours à la
    ligne. `S_projects` encode les projets en embeddings (section 9.2), donc une
    description tronquée ou recollée au mauvais projet change le sous-score.
    """
    une_colonne, autre = profils[fixture]
    assert autre["projets"] == une_colonne["projets"]


@pytest.mark.parametrize("fixture", [f for f, _ in FIXTURES])
def test_aucune_competence_n_est_perdue(fixture: str, profils: dict):
    """Une compétence perdue ici est perdue définitivement (section 7.1), et se
    paie directement en NDCG — c'est l'objet de la question QR3."""
    une_colonne, autre = profils[fixture]
    assert autre["competences"] == une_colonne["competences"]


@pytest.mark.parametrize("fixture", [f for f, _ in FIXTURES])
def test_le_decoupage_reste_fiable(fixture: str, profils: dict):
    """Aucune section mixte, aucun avertissement : l'explication affichée ne
    doit pas se mettre à dire « section incertaine » à cause d'une mise en
    page (section 13)."""
    une_colonne, autre = profils[fixture]
    assert une_colonne["fiable"], f"{fixture} : le CV d'origine est déjà douteux"
    assert autre["fiable"]


def test_une_mise_en_page_mixte_est_couverte():
    """CVT-01 est en mise en page mixte et rien ne la couvrait. Ce test vérifie
    que la fixture correspondante existe bel et bien dans la liste."""
    assert any(f.endswith("-mixte.pdf") for f, _ in FIXTURES)


def test_les_fixtures_sont_presentes():
    """Les PDF sont commités. S'ils manquent, le message doit dire comment les
    reproduire plutôt que de laisser six tests échouer sans explication."""
    manquantes = [f for f, _ in FIXTURES if not (LAYOUTS / f).exists()]
    assert not manquantes, (
        f"fixtures absentes : {manquantes}. Les régénérer avec "
        "`py ai-engine/tests/fixtures/layouts/generate_layouts.py` "
        "(nécessite reportlab, qui n'est pas une dépendance d'exécution)."
    )

"""Regénère les CV de développement à une colonne dans d'autres mises en page.

POURQUOI CE SCRIPT (D-027, second garde-fou)
--------------------------------------------
Le correctif de détection des colonnes n'a été développé que sur SYN-07 et
SYN-09, les deux seuls CV de développement à deux colonnes. Or il comptera sur
**8 CV de test sur 12** (7 à deux colonnes + CVT-01 en mise en page mixte), et
après le gel du code (section 24) on ne pourra plus le corriger.

Ce script fabrique le contrôle manquant : « même contenu, autre mise en page ».
Il prend des CV à une colonne dont le découpage est déjà correct, les rend à
nouveau en PDF sur deux colonnes (et un en mise en page mixte), et
`test_layouts.py` vérifie que l'extraction retrouve les mêmes sections, les
mêmes projets et les mêmes compétences.

CE QUE CE CONTRÔLE NE PROUVE PAS
--------------------------------
Il est **relatif**, pas absolu : il compare la mise en page B à la mise en page
A. Si le découpage à une colonne était déjà faux, le contrôle passerait quand
même. Il ne mesure donc que la **robustesse à la mise en page**, qui est
exactement le décalage dev / test identifié par D-027 — pas la justesse du
découpage, qui relève des tests de `test_sections.py`.

Ces PDF sont des FIXTURES DE TEST. Ils ne sont ni annotés, ni utilisés pour un
réglage, ni comptés dans aucune métrique, et ils ne vont pas dans `dataset/` :
ce ne sont pas des données du projet, ce sont des entrées de test.

Ils sont **commités**, pour qu'un clone propre puisse lancer les tests sans
reportlab, qui n'est donc pas une dépendance d'exécution.

    py ai-engine/tests/fixtures/layouts/generate_layouts.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[2]))

from matching_engine import sections as mod_sections  # noqa: E402
from matching_engine import split, text  # noqa: E402

# --- géométrie ---------------------------------------------------------------

LARGEUR, HAUTEUR = 595.0, 842.0  # A4 en points
MARGE_X, MARGE_HAUT, MARGE_BAS = 45.0, 60.0, 50.0

#: Abscisse de la colonne de droite. L'écart avec MARGE_X (275 pt, soit 46 % de
#: la largeur) est franc, comme dans un vrai CV à deux colonnes.
COLONNE_DROITE = 320.0

LARGEUR_GAUCHE = COLONNE_DROITE - MARGE_X - 20.0
LARGEUR_DROITE = LARGEUR - COLONNE_DROITE - MARGE_X
LARGEUR_PLEINE = LARGEUR - 2 * MARGE_X

CORPS, CORPS_TITRE = 9.5, 11.0
INTERLIGNE, AVANT_TITRE = 12.0, 8.0

#: Les polices PostScript integrees de reportlab (Helvetica) rendent la puce
#: U+2022 sans table ToUnicode : pdfplumber en lit « (cid:127) », que
#: `text.normaliser` ne reconnait pas comme une puce. Les descriptions de
#: projets passaient alors pour des titres. On utilise donc une TrueType
#: embarquee, ce qui est aussi ce que produit Word - donc plus realiste.
#: Vera est livree avec reportlab : aucune police du systeme n'est requise.
POLICE, POLICE_TITRE = "Vera", "Vera-Gras"


def _enregistrer_polices() -> None:
    import os

    import reportlab
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    dossier = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
    pdfmetrics.registerFont(TTFont(POLICE, os.path.join(dossier, "Vera.ttf")))
    pdfmetrics.registerFont(TTFont(POLICE_TITRE, os.path.join(dossier, "VeraBd.ttf")))


# --- quelles sections dans quelle colonne ------------------------------------
#
# Chaque CV reçoit une répartition DIFFÉRENTE, pour ne pas tester huit fois la
# même disposition. En particulier « projets » est tantôt à gauche, tantôt à
# droite : c'est la section dont `S_projects` dépend.

DEUX_COLONNES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    # (sections de gauche, sections de droite). Toutes les sections du CV
    # doivent apparaitre : `_verifier_couverture` le refuse sinon.
    "SYN-01": (("competences", "langues"), ("projets", "experience", "formation")),
    "SYN-02": (("projets", "competences"), ("formation", "langues", "divers")),
    "SYN-03": (("formation", "competences", "langues"), ("projets", "experience")),
    "SYN-04": (("projets",), ("competences", "formation", "divers")),
    "SYN-08": (("competences", "formation"), ("projets", "langues")),
}

#: Mise en page mixte : un bloc à deux colonnes pris en sandwich entre deux
#: blocs pleine largeur. C'est le cas de CVT-01, que rien ne couvrait.
MIXTE: dict[str, tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = {
    # (pleine largeur en haut, gauche, droite, puis pleine largeur en bas)
    "SYN-06": (("competences",), ("projets",), ("formation", "experience")),
}


# --- lecture du contenu ------------------------------------------------------


def contenu(cv_id: str) -> tuple[list[str], dict[str, tuple[str, list[str]]]]:
    """L'en-tête et les sections d'un CV, telles que l'extraction les voit.

    Retourne (lignes d'en-tête, {canonique: (titre tel qu'écrit, lignes)}).
    """
    segmentation = mod_sections.decouper(text.depuis_pdf(split.cv_path(cv_id)))
    entete: list[str] = []
    corps: dict[str, tuple[str, list[str]]] = {}
    for section in segmentation.sections:
        if not section.fiable:
            raise SystemExit(
                f"{cv_id} a une section mixte {section.canoniques} : ce CV ne peut "
                "pas servir de référence, son découpage à une colonne est déjà "
                "incertain."
            )
        lignes = [l for l in section.texte.splitlines() if l.strip()]
        if section.canonique == mod_sections.ENTETE:
            entete = lignes
        else:
            corps[section.canonique] = (section.titre_brut, lignes)
    return entete, corps


# --- rendu -------------------------------------------------------------------


def _decouper_en_lignes(c, ligne: str, largeur: float) -> list[str]:
    """Coupe une ligne trop longue, comme le ferait un traitement de texte.

    On ne cherche PAS à éviter les retours à la ligne : ils font partie du cas
    réel à tester. Une description de projet revenue à la ligne est exactement
    ce qui avait produit de faux titres de projets avant `_est_une_suite`.
    """
    mots, sorties, courante = ligne.split(), [], ""
    for mot in mots:
        essai = f"{courante} {mot}".strip()
        if courante and c.stringWidth(essai, POLICE, CORPS) > largeur:
            sorties.append(courante)
            courante = mot
        else:
            courante = essai
    if courante:
        sorties.append(courante)
    return sorties or [""]


def _ecrire_bloc(c, x: float, y: float, largeur: float, blocs) -> float:
    """Écrit une suite de (titre, lignes) en colonne. Rend l'ordonnée finale."""
    for titre, lignes in blocs:
        y -= AVANT_TITRE
        c.setFont(POLICE_TITRE, CORPS_TITRE)
        c.drawString(x, y, titre)
        y -= INTERLIGNE
        c.setFont(POLICE, CORPS)
        for ligne in lignes:
            # La puce canonique « - » de `text.normaliser` est rendue comme une
            # vraie puce typographique : c'est ce que fait un vrai CV, et cela
            # vérifie au passage que la normalisation la retrouve.
            brut = ligne[2:] if ligne.startswith("- ") else ligne
            prefixe = "• " if ligne.startswith("- ") else ""
            retrait = c.stringWidth(prefixe, POLICE, CORPS)
            for i, morceau in enumerate(
                _decouper_en_lignes(c, brut, largeur - retrait)
            ):
                c.drawString(x + (0 if i == 0 else retrait), y,
                             f"{prefixe}{morceau}" if i == 0 else morceau)
                y -= INTERLIGNE
    return y


def _blocs(corps, noms):
    return [(corps[n][0], corps[n][1]) for n in noms if n in corps]


def _verifier_couverture(cv_id: str, corps: dict, *groupes) -> None:
    """Refuse de produire une fixture qui PERDRAIT une section.

    Premiere version de ce script : les sections non citees dans la repartition
    etaient simplement omises, et le test signalait un ecart de sections qui
    venait du generateur, pas du moteur. Une fixture doit porter exactement le
    meme contenu que le CV d'origine, sinon elle ne prouve rien.
    """
    places = {n for g in groupes for n in g}
    manquantes = set(corps) - places
    if manquantes:
        raise SystemExit(
            f"{cv_id} : sections non placees {sorted(manquantes)}. Complete la "
            "repartition : une fixture ne doit perdre aucune section."
        )
    inconnues = places - set(corps)
    if inconnues:
        raise SystemExit(f"{cv_id} : sections inexistantes {sorted(inconnues)}.")


def rendre_deux_colonnes(chemin: Path, entete, corps, gauche, droite) -> None:
    from reportlab.pdfgen import canvas

    _enregistrer_polices()
    c = canvas.Canvas(str(chemin), pagesize=(LARGEUR, HAUTEUR))
    y = HAUTEUR - MARGE_HAUT
    c.setFont(POLICE_TITRE, CORPS_TITRE)
    for ligne in entete:
        c.drawString(MARGE_X, y, ligne)
        y -= INTERLIGNE
        c.setFont(POLICE, CORPS)

    haut_colonnes = y - AVANT_TITRE
    _ecrire_bloc(c, MARGE_X, haut_colonnes, LARGEUR_GAUCHE, _blocs(corps, gauche))
    _ecrire_bloc(c, COLONNE_DROITE, haut_colonnes, LARGEUR_DROITE, _blocs(corps, droite))
    c.save()


def rendre_mixte(chemin: Path, entete, corps, haut, gauche, droite) -> None:
    from reportlab.pdfgen import canvas

    _enregistrer_polices()
    c = canvas.Canvas(str(chemin), pagesize=(LARGEUR, HAUTEUR))
    y = HAUTEUR - MARGE_HAUT
    c.setFont(POLICE_TITRE, CORPS_TITRE)
    for ligne in entete:
        c.drawString(MARGE_X, y, ligne)
        y -= INTERLIGNE
        c.setFont(POLICE, CORPS)

    # Bloc 1 : pleine largeur.
    y = _ecrire_bloc(c, MARGE_X, y, LARGEUR_PLEINE, _blocs(corps, haut))

    # Bloc 2 : deux colonnes.
    haut_colonnes = y - AVANT_TITRE
    y_g = _ecrire_bloc(c, MARGE_X, haut_colonnes, LARGEUR_GAUCHE, _blocs(corps, gauche))
    y_d = _ecrire_bloc(
        c, COLONNE_DROITE, haut_colonnes, LARGEUR_DROITE, _blocs(corps, droite)
    )
    c.save()
    del y_g, y_d


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    for cv_id, (gauche, droite) in DEUX_COLONNES.items():
        entete, corps = contenu(cv_id)
        _verifier_couverture(cv_id, corps, gauche, droite)
        chemin = ICI / f"{cv_id}-2col.pdf"
        rendre_deux_colonnes(chemin, entete, corps, gauche, droite)
        print(f"{chemin.name:18} gauche={gauche} droite={droite}")

    for cv_id, (haut, gauche, droite) in MIXTE.items():
        entete, corps = contenu(cv_id)
        _verifier_couverture(cv_id, corps, haut, gauche, droite)
        chemin = ICI / f"{cv_id}-mixte.pdf"
        rendre_mixte(chemin, entete, corps, haut, gauche, droite)
        print(f"{chemin.name:18} haut={haut} gauche={gauche} droite={droite}")


if __name__ == "__main__":
    main()

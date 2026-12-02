"""PDF vers texte, puis normalisation Unicode. Première étape du pipeline (section 7.1).

RAISON D'ÊTRE
=============
Tout le reste du moteur lit le texte que ce module produit. Une compétence perdue
ici est perdue définitivement : ni la normalisation, ni les embeddings, ni le
score ne peuvent la retrouver. Les faux négatifs d'extraction se paient
directement en NDCG, et la question de recherche QR3 porte précisément sur cette
part d'erreur.

LA NORMALISATION NFKC N'EST PAS UN DÉTAIL
=========================================
Des offres réelles du corpus contiennent des lettres « gras Unicode » :

    « 𝗡𝗼𝘂𝘀 recherchons un développeur 𝗝𝗮𝘃𝗮 »

Ces caractères (U+1D5E1 et suivants, MATHEMATICAL SANS-SERIF BOLD) ne sont PAS
les lettres latines. Sans NFKC, `"Java" in texte` est faux, et la compétence est
invisible. NFKC les ramène à « Nous » et « Java ».

NFKC corrige aussi, dans le même passage :
  - les ligatures  : « ﬁ » (U+FB01) -> « fi », donc « identiﬁcation » devient lisible ;
  - les exposants  : « C++²  » -> « C++2 » ;
  - les chiffres et lettres en cercle, les pleines largeurs « Ｊａｖａ » -> « Java ».

On applique la MÊME fonction aux CV, aux offres du corpus, aux offres du
catalogue et aux textes collés. C'est ce qui garantit la règle d'identité de la
section 17.1 : même texte d'offre, même score, quel que soit le parcours.

CE QUE CE MODULE NE FAIT PAS
============================
  - pas d'OCR (hors périmètre, section 28) : un PDF scanné est REFUSÉ, pas devine ;
  - pas de minuscules : la casse sert encore, `aliases_cs` distingue « ML » de « ml » ;
  - pas de suppression de ponctuation : `C++` et `C#` en dépendent ;
  - pas de découpage en sections : c'est `sections.py`.

DÉTERMINISME (section 7)
========================
pdfplumber lit, NFKC normalise, les blancs sont compactés par des règles fixes.
Aucun aléatoire, aucun modèle. Même PDF -> même texte, à chaque exécution.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

#: Sous ce nombre de caractères, le PDF est jugé inexploitable (section 6.1).
#: Un PDF scanné rend typiquement 0 à quelques dizaines de caractères (en-têtes
#: vectoriels, métadonnées). Un vrai CV d'une page en rend plus de 1 500.
#: Le seuil est donc très en dessous du plus maigre CV réel : il ne peut pas
#: refuser un document valide, et il attrape le scan.
MIN_CARACTERES = 200

#: Caractères d'espacement que pdfplumber produit et qui ne sont pas U+0020 :
#: espace insécable (justification Word), espace fine, espace nulle (césure).
#: Non traités, ils cassent la frontière de mot de skills.py et « Spring Boot »
#: cesse d'être reconnu.
_ESPACES = "       ﻿​"
_TRADUCTION_ESPACES = {ord(c): " " for c in _ESPACES}

#: Variantes typographiques d'un même signe. Un CV composé dans Word écrit
#: « Node.js — API REST » avec un tiret cadratin et « l'API » avec une
#: apostrophe courbe. Le dictionnaire, lui, est écrit en ASCII.
_SIGNES = {
    "‘": "'", "’": "'", "‛": "'", "′": "'",
    "“": '"', "”": '"', "„": '"',
    "–": "-", "—": "-", "―": "-", "−": "-",
    "…": "...",
}
_TRADUCTION_SIGNES = {ord(k): v for k, v in _SIGNES.items()}

#: Puces de liste. Les CV listent leurs compétences à la puce ; la puce elle-même
#: ne porte aucune information et gêne le repérage des sections.
_PUCES = "•‣▪●◦⁃⁌⁍∙"

#: Forme canonique d'une puce de liste conservee en debut de ligne. Voir
#: l'etape 4 de `normaliser` : cette marque porte l'information « ceci est une
#: description, pas un titre », dont `sections.projets` a besoin.
MARQUEUR_PUCE = "-"


class PdfInexploitable(ValueError):
    """Levée quand un PDF ne rend pas assez de texte (probablement scanné).

    Remonte en HTTP 422 avec un message lisible (section 17.3). Le message est
    destiné à la candidate : il doit dire quoi faire, pas seulement que ça a raté.
    """


def normaliser(texte: str) -> str:
    """Normalise un texte avant toute extraction. À appliquer SANS EXCEPTION.

    Ordre des opérations, et il compte :
      1. NFKC          — ramène gras Unicode, ligatures, pleines largeurs au latin ;
      2. espaces       — tout blanc exotique devient U+0020 ;
      3. signes        — apostrophes et tirets typographiques vers ASCII ;
      4. puces         — retirées en début de ligne ;
      5. blancs        — espaces multiples compactés, lignes vides limitées à une.

    NFKC vient en premier : il produit lui-même des caractères que les étapes
    suivantes doivent traiter. L'inverse laisserait passer des cas.

    Ce que la fonction NE fait PAS : minuscules, ponctuation, accents. Les trois
    portent du sens pour le dictionnaire (« ML » vs « ml », « C++ », « génie »).
    """
    # 1. Décomposition / recomposition de compatibilité.
    texte = unicodedata.normalize("NFKC", texte)

    # 2. et 3. Une seule passe de translation, c'est équivalent et plus rapide.
    texte = texte.translate(_TRADUCTION_ESPACES).translate(_TRADUCTION_SIGNES)

    # 4. Puces en début de ligne : RAMENÉES À UNE FORME CANONIQUE « - », et non
    #    supprimées.
    #
    #    Pourquoi on les garde. Une première version les retirait. Elle
    #    détruisait une information structurelle réelle : dans les CV, un projet
    #    est un titre SANS puce suivi de descriptions À PUCE.
    #
    #        Bibliothèque en ligne (projet de fin de licence)   <- titre
    #        – Conception d'une API REST ...                    <- description
    #        – Tests unitaires avec JUnit 5 et Mockito          <- description
    #        Gestion de stock                                   <- titre
    #
    #    Sans la puce, « Tests unitaires avec JUnit 5 et Mockito » est une ligne
    #    courte indiscernable d'un titre, et le découpage en projets de
    #    `sections.projets` se trompe — donc S_projects aussi (section 9.2).
    #    Aucune longueur de ligne ne sépare les deux cas : les titres observés
    #    vont de 11 à 47 caractères, les descriptions courtes de 38 à 52.
    #
    #    La forme canonique « - » ne gêne pas l'extraction des compétences : le
    #    caractère qui précède le premier mot est une espace, donc la frontière
    #    de `skills.py` reste libre. Et `sections._cle` retire déjà la
    #    ponctuation de tête, donc un titre à puce reste reconnu.
    #    Ailleurs qu'en début de ligne, un « • » séparant deux mots devient une
    #    espace, ce qui est le comportement voulu.
    lignes = []
    for ligne in texte.split("\n"):
        ligne = ligne.lstrip()
        a_une_puce = False
        while ligne[:1] in tuple(_PUCES) or (
            ligne[:1] in ("-", "*") and ligne[1:2] in (" ", "\t")
        ):
            a_une_puce = True
            ligne = ligne[1:].lstrip()
        for p in _PUCES:
            ligne = ligne.replace(p, " ")
        ligne = ligne.rstrip()
        lignes.append(f"{MARQUEUR_PUCE} {ligne}" if a_une_puce and ligne else ligne)
    texte = "\n".join(lignes)

    # 5. Blancs. On garde les sauts de ligne : sections.py en a besoin pour
    #    repérer les titres. On garde AU PLUS une ligne vide, pour que
    #    « deux lignes vides » ne devienne pas un faux séparateur de section.
    texte = re.sub(r"[ \t]+", " ", texte)
    texte = re.sub(r"\n{3,}", "\n\n", texte)
    return texte.strip()


# =============================================================================
# Détection des colonnes (décision D-027)
# =============================================================================

#: Zone de la page où une gouttière peut se trouver. Plus à gauche ou plus à
#: droite, ce serait une marge, pas une séparation de colonnes.
ZONE_GOUTTIERE = (0.10, 0.80)

#: Écart minimal entre deux débuts de colonne, en fraction de la largeur de page.
#: En dessous, c'est une variation d'indentation, pas une colonne.
ECART_MIN_COLONNES = 0.08

#: Part minimale des lignes que chaque colonne doit porter. C'est le garde-fou
#: décisif : sans lui, un CV à une colonne dont trois dates sont alignées à
#: droite passerait pour un CV à deux colonnes, et le texte des huit CV à une
#: colonne changerait sans raison (garde-fou 2 de D-027).
PART_MIN_PAR_COLONNE = 0.20

#: Écart horizontal, en fraction de la largeur, à partir duquel un blanc entre
#: deux mots d'une même ligne visuelle sépare deux colonnes et non deux mots.
BLANC_SEPARATEUR = 0.08

#: Tolérance verticale pour regrouper des mots sur une même ligne, en points.
TOLERANCE_LIGNE = 3.0


def _lignes_de_mots(page) -> list[dict]:
    """Les lignes visuelles de la page, reconstruites depuis les mots.

    pdfplumber rend les mots avec leurs coordonnées. On les regroupe par
    ordonnée pour retrouver des lignes, puis on trie chaque ligne de gauche à
    droite. Attention : une « ligne visuelle » d'un CV à deux colonnes contient
    les mots des DEUX colonnes — c'est précisément le problème à résoudre.
    """
    mots = page.extract_words(use_text_flow=False, keep_blank_chars=False)
    if not mots:
        return []
    mots.sort(key=lambda m: (round(m["top"] / TOLERANCE_LIGNE), m["x0"]))

    lignes: list[dict] = []
    for mot in mots:
        if lignes and abs(mot["top"] - lignes[-1]["top"]) <= TOLERANCE_LIGNE:
            lignes[-1]["mots"].append(mot)
        else:
            lignes.append({"top": mot["top"], "mots": [mot]})
    for ligne in lignes:
        ligne["mots"].sort(key=lambda m: m["x0"])
        ligne["x0"] = ligne["mots"][0]["x0"]
        ligne["x1"] = max(m["x1"] for m in ligne["mots"])
        ligne["texte"] = " ".join(m["text"] for m in ligne["mots"])
    return lignes


def _gouttiere(lignes: list[dict], largeur: float) -> float | None:
    """L'abscisse qui sépare deux colonnes, ou None s'il n'y en a qu'une.

    MÉTHODE, ET POURQUOI CELLE-LÀ
    -----------------------------
    Une première version cherchait une bande verticale que ne traverse aucune
    ligne. Elle échouait sur SYN-07 et SYN-09 : dans ces PDF, les lignes longues
    de la colonne de gauche DÉBORDENT par-dessus la zone de droite, si bien
    qu'aucune bande n'est vide.

        x0= 45.4 x1=103.3  « • Docker, k8s »                      (gauche)
        x0=219.8 x1=347.0  « Chaîne d'intégration continue »      (droite)
        x0= 45.4 x1=534.3  « • Jenkins, GitLab CI - Pipeline ... » (gauche, déborde)

    On regarde donc les DÉBUTS de ligne, qui restent nets : ici deux groupes,
    autour de 45 et de 220. La gouttière est au milieu du plus grand écart entre
    deux débuts consécutifs.
    """
    if len(lignes) < 6:
        return None

    debuts = sorted({round(l["x0"], 1) for l in lignes})
    borne_min, borne_max = ZONE_GOUTTIERE[0] * largeur, ZONE_GOUTTIERE[1] * largeur

    meilleur_ecart, centre = 0.0, None
    for gauche, droite in zip(debuts, debuts[1:]):
        milieu = (gauche + droite) / 2
        if not (borne_min <= milieu <= borne_max):
            continue
        if (droite - gauche) > meilleur_ecart:
            meilleur_ecart, centre = droite - gauche, milieu

    if centre is None or meilleur_ecart < ECART_MIN_COLONNES * largeur:
        return None

    a_gauche = sum(1 for l in lignes if l["x0"] < centre)
    a_droite = len(lignes) - a_gauche
    if min(a_gauche, a_droite) < PART_MIN_PAR_COLONNE * len(lignes):
        return None
    return centre


def _scinder_ligne(ligne: dict, centre: float, largeur: float) -> tuple[str, str]:
    """Scinde une ligne visuelle en (partie gauche, partie droite).

    La scission n'a lieu que s'il existe un BLANC franc entre deux mots
    consécutifs, de part et d'autre de la gouttière. C'est ce qui distingue les
    deux cas observés :

      « Outils            Projets »   -> deux titres de colonnes, un blanc de
                                         135 points : on scinde ;
      « • Jenkins, GitLab CI - Pipeline de build, tests et ... »
                                      -> texte continu qui déborde : on ne
                                         scinde pas, tout reste à gauche.
    """
    mots = ligne["mots"]
    for precedent, suivant in zip(mots, mots[1:]):
        blanc = suivant["x0"] - precedent["x1"]
        # Le blanc doit être franc, et le mot de droite doit commencer dans la
        # zone de droite. On n'exige PAS que le blanc encadre la gouttière : une
        # entrée longue de la colonne de gauche peut dépasser la gouttière avant
        # le blanc. Cas réel, SYN-09 : « Arduino, Raspberry Pi » s'étend jusqu'à
        # 180 points, au-delà de la gouttière à 135,6, et le blanc de 12,6 % qui
        # le sépare de la colonne de droite commence donc après elle.
        if blanc >= BLANC_SEPARATEUR * largeur and suivant["x0"] >= centre:
            coupe = mots.index(suivant)
            return (
                " ".join(m["text"] for m in mots[:coupe]),
                " ".join(m["text"] for m in mots[coupe:]),
            )
    if ligne["x0"] < centre:
        return ligne["texte"], ""
    return "", ligne["texte"]


def _texte_en_colonnes(page) -> str | None:
    """Le texte d'une page à deux colonnes, dans l'ordre de lecture humaine.

    Retourne None si la page n'a pas deux colonnes — l'appelant garde alors
    `extract_text()`, ce qui garantit zéro changement sur les CV à une colonne
    (garde-fou 2 de D-027).

    On rend la colonne de gauche entière, puis celle de droite, chacune de haut
    en bas. C'est l'ordre de lecture humain d'un CV à deux colonnes, et c'est ce
    qui permet à `sections.py` de retrouver des sections cohérentes.
    """
    lignes = _lignes_de_mots(page)
    if not lignes:
        return None
    largeur = float(page.width)
    centre = _gouttiere(lignes, largeur)
    if centre is None:
        return None

    gauche: list[str] = []
    droite: list[str] = []
    for ligne in lignes:
        g, d = _scinder_ligne(ligne, centre, largeur)
        if g:
            gauche.append(g)
        if d:
            droite.append(d)
    return "\n".join(gauche + droite)


def depuis_pdf(chemin: str | Path) -> str:
    """Le texte normalisé d'un PDF. Lève PdfInexploitable s'il est trop pauvre.

    Les pages sont jointes par une ligne vide : une section ne saute presque
    jamais d'une page à l'autre dans un CV d'une ou deux pages, et le séparateur
    évite de coller la dernière ligne d'une page au premier mot de la suivante.

    Attention : ce module ne contrôle PAS le découpage dev / test. Un appelant
    qui lit un CV passe par `split.cv_path()`, qui lui est ce contrôle.
    """
    import pdfplumber  # import local : le coût d'import ne pèse que si on lit un PDF

    chemin = Path(chemin)
    morceaux: list[str] = []
    with pdfplumber.open(chemin) as pdf:
        for page in pdf.pages:
            # D-027 : on n'utilise la reconstruction par coordonnées QUE si deux
            # colonnes sont détectées. Sinon on garde `extract_text()`, ce qui
            # garantit que le texte des CV à une colonne ne change pas d'un
            # caractère. Un correctif qui améliorerait deux CV en abîmant les
            # huit autres serait une perte nette.
            morceaux.append(_texte_en_colonnes(page) or page.extract_text() or "")

    texte = normaliser("\n\n".join(morceaux))

    if len(texte) < MIN_CARACTERES:
        raise PdfInexploitable(
            f"{chemin.name} ne contient que {len(texte)} caractères de texte "
            f"(minimum {MIN_CARACTERES}). Document probablement scanné ou "
            "inexploitable : MatchMyCV ne lit pas les images. Exportez votre CV "
            "en PDF depuis Word, LibreOffice ou Google Docs plutôt que de le "
            "scanner ou de le photographier."
        )
    return texte

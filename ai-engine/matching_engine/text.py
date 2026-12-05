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

#: Puce NON DÉCODABLE, en début de ligne seulement (bug corrigé par D-038).
#: pdfplumber rend « (cid:N) » quand un glyphe n'a pas de table ToUnicode : le
#: caractère n'existe pas dans le texte extrait, donc NFKC n'y peut rien. En
#: tête de ligne, dans un CV, c'est une puce — et l'étape 4 ci-dessous doit la
#: traiter comme telle, sinon la description devient un faux titre de projet et
#: `S_projects` change (section 9.2). Le numéro n'est pas figé : il dépend de la
#: police du PDF, pas de la nature du caractère.
#: AILLEURS qu'en début de ligne, un (cid:N) est laissé intact : il n'y porte
#: aucune information de structure, et le retirer modifierait le texte soumis à
#: l'extraction des compétences. C'est la limite voulue de ce correctif.
_CID_DE_TETE = re.compile(r"^\(cid:\d+\)")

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
        while True:
            if _CID_DE_TETE.match(ligne):  # puce non décodable, D-038
                a_une_puce = True
                ligne = _CID_DE_TETE.sub("", ligne, count=1).lstrip()
                continue
            if ligne[:1] in tuple(_PUCES) or (
                ligne[:1] in ("-", "*") and ligne[1:2] in (" ", "\t")
            ):
                a_une_puce = True
                ligne = ligne[1:].lstrip()
                continue
            break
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

#: Un blanc entre deux mots sépare deux colonnes s'il vaut au moins ce
#: multiple de l'espacement NORMAL entre mots de la page.
#:
#: La première version exprimait ce seuil en fraction de la largeur de page
#: (8 %, soit 47,6 pt sur A4). C'était une erreur, trouvée par les fixtures de
#: mise en page : dans un CV dont la colonne de gauche est presque pleine, le
#: blanc entre les colonnes ne fait que 20 pt, et le texte de droite FUYAIT
#: dans la colonne de gauche (« Outils : Git, Maven, IntelliJ, Postman
#: PostgreSQL »). Un seuil relatif à l'espacement entre mots s'adapte au corps
#: de la police au lieu de supposer une géométrie.
BLANC_SEPARATEUR = 4.0

#: Plancher absolu du seuil ci-dessus, en points. Protège le cas d'une page dont
#: l'espacement médian serait très petit.
BLANC_MINIMAL = 6.0

#: Tolérance horizontale, en points, pour reconnaître qu'un mot commence « à
#: l'abscisse de la colonne de droite ». Un retrait de continuation (alinéa
#: négatif d'un traitement de texte) décale la ligne de quelques points.
TOLERANCE_COLONNE = 3.0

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


def _seuil_de_blanc(lignes: list[dict]) -> float:
    """Le blanc, en points, à partir duquel deux mots ne sont plus voisins.

    On le calibre sur la page elle-même : la médiane des écarts entre mots
    consécutifs est l'espacement normal, et un blanc de colonne en est un
    multiple franc. Un seuil fixe en fraction de page se trompe dès que le
    corps de la police ou la largeur des colonnes change — ce qui est
    exactement la variabilité que les CV de test apportent.
    """
    ecarts = [
        suivant["x0"] - precedent["x1"]
        for ligne in lignes
        for precedent, suivant in zip(ligne["mots"], ligne["mots"][1:])
        if suivant["x0"] - precedent["x1"] > 0
    ]
    if not ecarts:
        return BLANC_MINIMAL
    ecarts.sort()
    median = ecarts[len(ecarts) // 2]
    return max(BLANC_MINIMAL, BLANC_SEPARATEUR * median)


def _gouttiere(lignes: list[dict], largeur: float) -> float | None:
    """L'abscisse où COMMENCE la colonne de droite, ou None s'il n'y en a qu'une.

    MÉTHODE, ET LES DEUX VERSIONS QU'ELLE REMPLACE
    ----------------------------------------------
    1. Chercher une bande verticale que ne traverse aucune ligne. ÉCHEC sur
       SYN-07 et SYN-09 : les lignes longues de la colonne de gauche DÉBORDENT
       par-dessus la zone de droite, aucune bande n'est vide.

           x0= 45.4 x1=103.3  « • Docker, k8s »                       (gauche)
           x0=219.8 x1=347.0  « Chaîne d'intégration continue »       (droite)
           x0= 45.4 x1=534.3  « • Jenkins, GitLab CI - Pipeline ... » (gauche, déborde)

    2. Regrouper les DÉBUTS de ligne. Marchait sur SYN-07 et SYN-09, où les deux
       colonnes sont décalées verticalement, mais ÉCHOUE dès que les colonnes
       sont alignées ligne à ligne : alors chaque ligne visuelle commence dans la
       colonne de gauche, aucune ne commence à droite, et le signal s'effondre.
       Trouvé par la fixture SYN-08-2col, et c'est la disposition la plus
       courante — donc probablement celle de plusieurs CV de test.

    3. Celle-ci. On cherche l'abscisse où la colonne de droite COMMENCE, et on
       la cherche dans les deux endroits où elle se manifeste : les lignes qui
       commencent à droite (cas 2) ET les mots qui, au sein d'une ligne,
       suivent un blanc franc (cas aligné). Une même abscisse revenant sur au
       moins `PART_MIN_PAR_COLONNE` des lignes est une colonne ; sinon, c'est une
       indentation, une date alignée à droite, ou rien.

    Le garde-fou 2 de D-027 (texte des CV à une colonne inchangé au caractère
    près) repose entièrement sur cette fonction : elle doit rendre None pour
    eux, et `test_text.py` le vérifie CV par CV.
    """
    if len(lignes) < 6:
        return None

    seuil = _seuil_de_blanc(lignes)
    marge_gauche = min(l["x0"] for l in lignes)
    ecart_min = ECART_MIN_COLONNES * largeur

    # Combien de lignes témoignent d'une colonne commençant à chaque abscisse.
    temoins: dict[float, int] = {}

    def noter(x: float) -> None:
        if x - marge_gauche >= ecart_min:
            cle = round(x)
            temoins[cle] = temoins.get(cle, 0) + 1

    for ligne in lignes:
        noter(ligne["x0"])
        for precedent, suivant in zip(ligne["mots"], ligne["mots"][1:]):
            if suivant["x0"] - precedent["x1"] >= seuil:
                noter(suivant["x0"])

    if not temoins:
        return None

    # En cas d'égalité, l'abscisse la plus à gauche : une colonne porte plus de
    # texte que les dates alignées à droite qu'elle pourrait contenir.
    x_droite = min(temoins, key=lambda x: (-temoins[x], x))
    if temoins[x_droite] < PART_MIN_PAR_COLONNE * len(lignes):
        return None
    if not (ZONE_GOUTTIERE[0] * largeur <= x_droite <= ZONE_GOUTTIERE[1] * largeur):
        return None

    # La colonne de gauche doit elle aussi porter sa part : sans ce contrôle, un
    # CV à une colonne dont les dates sont alignées à droite passerait pour un
    # CV à deux colonnes et son texte serait réordonné sans raison.
    a_gauche = sum(1 for l in lignes if l["x0"] < x_droite - TOLERANCE_COLONNE)
    if a_gauche < PART_MIN_PAR_COLONNE * len(lignes):
        return None
    return float(x_droite)


def _scinder_ligne(
    ligne: dict, x_droite: float, seuil: float
) -> tuple[tuple[str, float] | None, tuple[str, float] | None]:
    """Scinde une ligne visuelle en (partie gauche, partie droite).

    Chaque partie est rendue avec son abscisse de départ, dont
    `_recoller_les_retours` a besoin pour reconnaître un retrait.

    On coupe au premier mot qui commence à l'abscisse de la colonne de droite
    ET qui suit un blanc franc. Les deux conditions sont nécessaires :

      « Outils            Projets »
          -> deux titres de colonnes : « Projets » commence à x_droite après un
             blanc de 135 pt, on scinde ;

      « • Jenkins, GitLab CI - Pipeline de build, tests et déploiement ... »
          -> texte continu de la colonne de gauche qui déborde par-dessus la
             zone de droite : aucun de ses mots ne commence à x_droite, on ne
             scinde pas et tout reste à gauche ;

      « • Arduino, Raspberry Pi - Capteurs reliés à un Arduino, envoi ... »
          -> cas réel de SYN-09 : la partie gauche dépasse la gouttière, mais le
             mot « - » de la colonne de droite commence bien à x_droite, donc la
             coupe tombe au bon endroit. Se fier à x_droite plutôt qu'à la
             seule taille du blanc évite de couper sur un blanc interne large.
    """
    mots = ligne["mots"]
    for i, (precedent, suivant) in enumerate(zip(mots, mots[1:]), start=1):
        if (
            suivant["x0"] >= x_droite - TOLERANCE_COLONNE
            and suivant["x0"] - precedent["x1"] >= seuil
        ):
            return (
                (" ".join(m["text"] for m in mots[:i]), mots[0]["x0"]),
                (" ".join(m["text"] for m in mots[i:]), suivant["x0"]),
            )
    if ligne["x0"] < x_droite - TOLERANCE_COLONNE:
        return (ligne["texte"], ligne["x0"]), None
    return None, (ligne["texte"], ligne["x0"])


def _recoller_les_retours(parties: list[tuple[str, float]]) -> list[str]:
    """Recolle les lignes qui ne sont qu'un retour à la ligne de la précédente.

    LE DÉFAUT CORRIGÉ
    -----------------
    Dans une colonne étroite, une description de projet revient à la ligne, et
    un traitement de texte met la suite en RETRAIT (alinéa négatif) :

        x0=320.0  « - Application web Java EE avec JSP et MySQL, »
        x0=328.6  « modélisation UML »

    Sans ce recollage, « modélisation UML » est une ligne nue, et
    `sections.projets` y voit un nouveau titre de projet. Mesuré sur les
    fixtures de mise en page : SYN-01 passait de 2 à 3 projets (« PostgreSQL »)
    et SYN-03 de 2 à 4 (« Express back end », « TypeScript »). Or `S_projects`
    retient les deux meilleurs de la liste (section 9.2) : une liste polluée
    change le score.

    CE QUE CE RECOLLAGE NE CORRIGE PAS
    ----------------------------------
    Il repose sur le retrait. Un CV qui ramènerait ses continuations à la marge
    de la colonne, sans retrait, n'est pas rattrapé : rien ne distingue alors
    une continuation d'un titre. Et il ne s'applique qu'au chemin à deux
    colonnes, le chemin à une colonne restant intact (garde-fou 2 de D-027).
    Limite à déclarer dans le rapport.
    """
    if not parties:
        return []
    base = min(x for _, x in parties)
    lignes: list[str] = []
    for texte, x in parties:
        if lignes and x > base + TOLERANCE_COLONNE:
            lignes[-1] = f"{lignes[-1]} {texte}"
        else:
            lignes.append(texte)
    return lignes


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
    x_droite = _gouttiere(lignes, float(page.width))
    if x_droite is None:
        return None
    seuil = _seuil_de_blanc(lignes)

    gauche: list[tuple[str, float]] = []
    droite: list[tuple[str, float]] = []
    for ligne in lignes:
        g, d = _scinder_ligne(ligne, x_droite, seuil)
        if g and g[0]:
            gauche.append(g)
        if d and d[0]:
            droite.append(d)
    return "\n".join(_recoller_les_retours(gauche) + _recoller_les_retours(droite))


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

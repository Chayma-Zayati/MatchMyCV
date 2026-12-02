"""Découpage d'un CV en sections, par règles sur les titres FR/EN (section 7.2).

RAISON D'ÊTRE
=============
Les sections servent à deux choses :
  - les PREUVES (section 7.5) : « Spring Boot » trouvé dans « Projets » n'a pas
    le même sens que trouvé dans « Compétences » ; l'explication doit le dire ;
  - S_projects (section 9.2) et S_education (section 9.3), qui ont besoin de
    savoir où commencent et où finissent les projets et la formation.

Les sections ne décident JAMAIS si une compétence existe : `skills.py` cherche
dans tout le texte. Une section mal découpée dégrade la preuve affichée, elle ne
fait pas disparaître la compétence. C'est une décision de conception : elle
borne les dégâts du risque R4.

LE PROBLÈME DES DEUX COLONNES — RISQUE R4, RÉALISÉ
==================================================
pdfplumber lit un PDF sur deux colonnes dans l'ordre des objets de la page, pas
dans l'ordre de lecture humaine. Mesuré le 2026-12-02 sur les CV de
développement, qui portent ce piège volontairement (section 5.4) :

    SYN-07 : « Outils Projets »            -> deux titres de colonnes fusionnés
    SYN-09 : « Compétences Projets »       -> idem
    SYN-09 : « Français, anglais Formation » -> titre COLLÉ à la fin d'un contenu

Ce module traite les deux cas, mais ne prétend pas les résoudre :

  - titre collé en fin de ligne  -> détaché, la section s'ouvre, un avertissement
    est enregistré ;
  - deux titres sur une ligne    -> la section suivante est marquée MIXTE : elle
    porte les deux noms canoniques, et `Section.fiable` vaut False. L'explication
    affichera « section incertaine » au lieu d'affirmer une section fausse.

Affirmer une attribution qu'on ne connaît pas serait une forme d'invention
(section 0.2). On préfère dire qu'on ne sait pas.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

#: Noms canoniques de section. `entete` recueille ce qui précède le premier
#: titre : la ligne d'accroche (« Élève ingénieur en 2e année, génie logiciel »),
#: qui porte le domaine de formation et sert donc à S_education.
ENTETE = "entete"
COMPETENCES = "competences"
PROJETS = "projets"
FORMATION = "formation"
EXPERIENCE = "experience"
LANGUES = "langues"
DIVERS = "divers"

#: Variantes de titres RÉELLEMENT observées dans les CV de développement, plus
#: les équivalents anglais de la section 7.2. On n'invente pas de variante :
#: toute entrée ajoutée ici doit avoir été vue dans un CV ou une offre.
#: Les variantes sont comparées sans accents ni casse (voir `_cle`).
_TITRES: dict[str, tuple[str, ...]] = {
    COMPETENCES: (
        "competences", "competences techniques", "competences informatiques",
        "savoir-faire", "savoir faire", "outils", "technologies",
        "skills", "technical skills", "tools",
    ),
    PROJETS: (
        "projets", "projets academiques", "projets personnels", "realisations",
        "projects", "academic projects", "personal projects",
    ),
    FORMATION: (
        "formation", "formations", "parcours", "parcours academique", "diplomes",
        "education", "academic background",
    ),
    EXPERIENCE: (
        "experience", "experiences", "experience professionnelle", "stages",
        "experiences professionnelles",
        "work experience", "professional experience", "internships",
    ),
    LANGUES: ("langues", "languages",),
    DIVERS: (
        "divers", "certifications", "certification", "competitions", "interets",
        "centres d'interet", "centres d'interets", "loisirs", "contact",
        "awards", "interests", "hobbies", "miscellaneous", "other",
    ),
}

#: Mots qui, placés juste avant un titre en fin de ligne, prouvent que le mot
#: n'est PAS un titre mais un nom commun : « a suivi une formation »,
#: « responsable du parcours ». Sans ce filtre, on couperait une phrase en deux.
_AVANT_INTERDIT = frozenset(
    "de du des la le les un une en cette ces ma mon sa son leur a au aux par "
    "pour sur avec sans of the a an in on for with".split()
)

#: Longueur maximale d'une ligne pour qu'elle puisse être un titre. Un titre de
#: section est court ; au-delà, c'est du contenu qui commence par un mot de
#: titre (« Compétences acquises lors de mon stage chez ... »).
_LONGUEUR_MAX_TITRE = 45


def _cle(s: str) -> str:
    """Forme comparable d'un titre : sans accents, sans casse, sans ponctuation.

    Les accents sont retirés ICI et nulle part ailleurs : `text.normaliser` les
    conserve parce que le dictionnaire de compétences en a besoin. Ce n'est que
    pour comparer des titres qu'on peut s'en passer, « Expérience » et
    « Experience » désignant la même section.
    """
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.lower().strip()
    s = s.strip(" :-–—.,;|/•*#")
    return re.sub(r"\s+", " ", s)


_INDEX: dict[str, str] = {
    _cle(variante): canonique
    for canonique, variantes in _TITRES.items()
    for variante in variantes
}


def _canonique(ligne: str) -> str | None:
    """Le nom canonique si cette ligne entière est un titre de section, sinon None."""
    if len(ligne) > _LONGUEUR_MAX_TITRE:
        return None
    return _INDEX.get(_cle(ligne))


def _titres_fusionnes(ligne: str) -> tuple[str, ...] | None:
    """Les noms canoniques si la ligne est EXACTEMENT deux titres accolés.

    Cas des colonnes : « Outils Projets », « Compétences Projets ». On essaie
    chaque point de coupure ; les deux moitiés doivent être des titres connus.
    """
    mots = ligne.split()
    if len(mots) < 2 or len(ligne) > _LONGUEUR_MAX_TITRE:
        return None
    for i in range(1, len(mots)):
        gauche = _canonique(" ".join(mots[:i]))
        droite = _canonique(" ".join(mots[i:]))
        if gauche and droite and gauche != droite:
            return (gauche, droite)
    return None


def _titre_colle_en_fin(ligne: str) -> tuple[str, str, str] | None:
    """Détache un titre collé à la fin d'une ligne de contenu.

    Cas réel, SYN-09 : « Français, anglais Formation ». La colonne de droite
    commence là où la gauche finit, et pdfplumber les met sur la même ligne.

    Retourne (contenu, titre_brut, canonique), ou None. Conditions strictes,
    parce qu'une fausse coupure abîmerait le contenu :
      - le titre détaché commence par une MAJUSCULE dans le texte d'origine ;
      - le mot qui le précède n'est pas un déterminant ou une préposition ;
      - ce qui reste à gauche fait au moins trois caractères.
    """
    mots = ligne.split()
    if len(mots) < 2:
        return None
    # On essaie d'abord le titre le plus long (« Experience professionnelle »
    # avant « Experience ») : correspondance la plus longue prioritaire, même
    # principe que pour les compétences (section 7.3).
    for taille in (3, 2, 1):
        if len(mots) <= taille:
            continue
        queue = mots[-taille:]
        canonique = _canonique(" ".join(queue))
        if not canonique:
            continue
        if not queue[0][:1].isupper():
            continue
        precedent = _cle(mots[-taille - 1])
        if precedent in _AVANT_INTERDIT:
            continue
        contenu = " ".join(mots[:-taille]).rstrip(" ,;:")
        if len(contenu) < 3:
            continue
        return contenu, " ".join(queue), canonique
    return None


@dataclass(frozen=True)
class Section:
    """Une section du CV, et ce qu'on sait de sa fiabilité."""

    canoniques: tuple[str, ...]
    """Un seul nom en cas normal ; deux ou plus si des colonnes ont fusionné."""

    titre_brut: str
    """Le titre tel qu'il est écrit dans le CV, pour l'affichage des preuves."""

    texte: str

    @property
    def fiable(self) -> bool:
        """False quand l'attribution est incertaine (colonnes entrelacées).

        Une preuve issue d'une section non fiable doit être présentée comme
        telle, jamais comme une certitude (sections 0.2 et 13).
        """
        return len(self.canoniques) == 1

    @property
    def canonique(self) -> str:
        """Le nom canonique quand il est unique. Lève sinon : forcer l'appelant
        à traiter le cas mixte plutôt que de prendre le premier au hasard."""
        if not self.fiable:
            raise ValueError(
                f"section mixte {self.canoniques} : attribution incertaine, "
                "utiliser `canoniques` et signaler l'incertitude"
            )
        return self.canoniques[0]


@dataclass(frozen=True)
class Segmentation:
    """Le découpage complet d'un CV."""

    sections: tuple[Section, ...]
    avertissements: tuple[str, ...] = field(default=())

    def avec(self, canonique: str) -> tuple[Section, ...]:
        """Toutes les sections portant ce nom, fiables ou mixtes."""
        return tuple(s for s in self.sections if canonique in s.canoniques)

    def texte_de(self, canonique: str) -> str:
        """Le texte de ce type de section, sections mixtes comprises.

        Les mixtes sont incluses volontairement : les exclure perdrait du
        contenu réel. C'est `Section.fiable` qui porte la réserve, pas une
        omission silencieuse.
        """
        return "\n".join(s.texte for s in self.avec(canonique) if s.texte).strip()

    @property
    def est_fiable(self) -> bool:
        return all(s.fiable for s in self.sections) and not self.avertissements


def decouper(texte: str) -> Segmentation:
    """Découpe un texte de CV déjà normalisé par `text.normaliser`.

    Le texte DOIT être passé par `text.normaliser` d'abord : sans NFKC, un titre
    en gras Unicode ne serait reconnu par aucune règle ici.
    """
    sections: list[Section] = []
    avertissements: list[str] = []

    courant_noms: tuple[str, ...] = (ENTETE,)
    courant_titre = ""
    courant_lignes: list[str] = []

    def cloturer() -> None:
        texte_section = "\n".join(courant_lignes).strip()
        # L'entête vide n'est pas une section ; une autre section vide, si : son
        # titre existe dans le CV, et son absence de contenu est une information.
        if texte_section or courant_noms != (ENTETE,):
            sections.append(Section(courant_noms, courant_titre, texte_section))

    for ligne in texte.split("\n"):
        nue = ligne.strip()
        if not nue:
            courant_lignes.append("")
            continue

        # 1. Deux titres de colonnes fusionnés : « Outils Projets ».
        fusionnes = _titres_fusionnes(nue)
        if fusionnes:
            cloturer()
            courant_noms, courant_titre, courant_lignes = fusionnes, nue, []
            avertissements.append(
                f"« {nue} » réunit les titres {list(fusionnes)} sur une seule ligne : "
                "mise en page sur deux colonnes, attribution des sections incertaine."
            )
            continue

        # 2. Titre de section normal.
        canonique = _canonique(nue)
        if canonique:
            cloturer()
            courant_noms, courant_titre, courant_lignes = (canonique,), nue, []
            continue

        # 3. Titre collé en fin de contenu : « Français, anglais Formation ».
        colle = _titre_colle_en_fin(nue)
        if colle:
            contenu, titre_brut, canonique = colle
            courant_lignes.append(contenu)
            cloturer()
            courant_noms, courant_titre, courant_lignes = (canonique,), titre_brut, []
            avertissements.append(
                f"« {titre_brut} » était collé à la fin de « {nue} » : titre détaché, "
                "mise en page sur deux colonnes."
            )
            continue

        # 4. Contenu ordinaire.
        courant_lignes.append(nue)

    cloturer()
    sections, avertissements = _fusionner_sections_vides(sections, avertissements)
    return Segmentation(tuple(sections), tuple(avertissements))


def _fusionner_sections_vides(
    sections: list[Section], avertissements: list[str]
) -> tuple[list[Section], list[str]]:
    """Traite le cas des titres de colonnes qui se suivent sans contenu entre eux.

    Cas réel, SYN-07, où « Expérience » (colonne gauche) et « Langues » (colonne
    droite) sortent sur deux lignes consécutives, suivies du contenu des DEUX
    colonnes mélangé :

        Expérience
        Langues
        Stage d'été, administration systèmes
        Français, anglais, arabe

    Le découpage naïf donne une section `experience` vide et met le stage dans
    `langues`. Ce n'est pas seulement imprécis, c'est FAUX, et rien ne le
    signalerait.

    On rattache donc la section vide à la suivante, qui devient mixte. Le contenu
    reste entier, et `Section.fiable` dit qu'on ne sait pas lequel est lequel.
    """
    sortie: list[Section] = []
    en_attente: list[Section] = []

    for section in sections:
        if not section.texte and section.canoniques != (ENTETE,):
            en_attente.append(section)
            continue
        if en_attente:
            noms = tuple(
                dict.fromkeys(  # dédoublonne en gardant l'ordre
                    [n for v in en_attente for n in v.canoniques] + list(section.canoniques)
                )
            )
            titres = [v.titre_brut for v in en_attente] + [section.titre_brut]
            avertissements.append(
                f"les titres {titres} se suivent sans contenu intercalé : leur contenu "
                "est mélangé (mise en page sur deux colonnes), attribution incertaine."
            )
            sortie.append(Section(noms, " / ".join(titres), section.texte))
            en_attente = []
            continue
        sortie.append(section)

    # Une section vide en toute fin de CV n'a personne à qui se rattacher : on la
    # garde telle quelle, elle est simplement sans contenu.
    sortie.extend(en_attente)
    return sortie, avertissements


def projets(segmentation: "Segmentation") -> tuple[str, ...]:
    """Les projets du CV, un par entrée, pour S_projects (section 9.2).

    POURQUOI UN DÉCOUPAGE EST NÉCESSAIRE
    ------------------------------------
    La section 9.2 calcule cos(e_p, e_offre) pour CHAQUE projet p, puis garde les
    k = 2 meilleurs. Encoder toute la section « Projets » en un seul bloc
    donnerait un vecteur moyen : un projet très pertinent serait dilué par les
    autres, et k = 2 n'aurait plus aucun effet. L'ablation `- S_projects` de la
    section 23 ne mesurerait alors plus ce qu'elle annonce.

    RÈGLE : LA PUCE, PAS LA LONGUEUR
    --------------------------------
    Un projet est un titre SANS puce suivi de ses descriptions À PUCE. C'est la
    forme réelle des CV de développement, et `text.normaliser` conserve pour
    cela les puces sous la forme canonique « - ».

    Une première version se fondait sur la longueur des lignes. Elle se trompait
    sur trois des huit CV ayant des projets, parce qu'une description peut être
    courte : « Tests unitaires avec JUnit 5 et Mockito » (38 caractères) est
    plus courte que le titre « Bibliothèque en ligne (projet de fin de
    licence) » (47). Aucun seuil ne sépare les deux cas ; la puce, si.

    FIABILITÉ
    ---------
    Sur un CV à deux colonnes, la section « Projets » est mixte (voir
    `Section.fiable`) et ce découpage produit des projets mélangés avec le
    contenu de l'autre colonne. On ne le cache pas : `Segmentation.est_fiable`
    reste False et l'avertissement correspondant est déjà enregistré.
    """
    texte = segmentation.texte_de(PROJETS)
    if not texte:
        return ()

    groupes: list[list[str]] = []
    for ligne in (l.strip() for l in texte.splitlines()):
        if not ligne:
            continue
        if groupes and _est_une_suite(ligne):
            groupes[-1].append(ligne)
        else:
            groupes.append([ligne])
    return tuple("\n".join(g) for g in groupes)


#: En dessous de cette longueur, une ligne sans puce est un reste de retour à la
#: ligne, pas un titre de projet. Les titres observés sur les CV de
#: développement font de 11 à 47 caractères.
LONGUEUR_MIN_TITRE_PROJET = 4


def _est_une_suite(ligne: str) -> bool:
    """La ligne appartient-elle au projet en cours plutôt que d'en ouvrir un ?

    Trois cas, tous observés sur les CV de développement :

    1. **Une puce** : c'est une description du projet en cours.
    2. **Une minuscule initiale** : un titre de projet ne commence pas par une
       minuscule. C'est la fin d'une ligne revenue à la ligne. Cas réel,
       `SYN-07` après le passage en deux colonnes : « sur un cluster Kubernetes
       local » prolonge « - Pipeline de build, tests et déploiement automatique
       d'une application Java ».
    3. **Une ligne très courte** : même raison, quand le fragment commence par
       une majuscule. Cas réel, `SYN-09` : « Pi » est le reste de « Raspberry
       Pi » coupé en fin de ligne, et ce n'est évidemment pas un projet.
    """
    if ligne.startswith("- "):
        return True
    if ligne[:1].islower():
        return True
    return len(ligne) < LONGUEUR_MIN_TITRE_PROJET

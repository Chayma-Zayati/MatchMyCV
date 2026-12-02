"""Extraction et normalisation des compétences (sections 7.3, 7.4, 7.5, 7.6).

RAISON D'ÊTRE
=============
C'est le module le plus déterminant du projet. `S_skills` pèse 0,60 dans
`S_match` (section 9.6), et la question de recherche QR3 porte précisément sur
la part d'erreur due à ce module plutôt qu'au moteur de matching. Un faux négatif
ici coûte directement du NDCG ; un faux positif accorde un crédit immérité.

LES DEUX PROTECTIONS, ET POURQUOI IL EN FAUT DEUX
=================================================
La section 26 exige `C` ≠ `C#` ≠ `C++` et `Java` ≠ `JavaScript`. Deux mécanismes
indépendants s'en chargent, et aucun des deux ne suffit seul :

1. **Correspondance la plus longue prioritaire.** À chaque position du texte, on
   essaie d'abord l'alias le plus long. Dans « C++ », `c++` est reconnu et
   consommé avant qu'on n'essaie `C` ; dans « JavaScript », `javascript` avant
   `java`. Mais cette protection ne joue QUE si le terme long est au
   dictionnaire. Si `javascript` en était absent, « Java » serait extrait de
   « JavaScript ».

2. **Frontières de mot strictes.** Un alias ne correspond pas si un caractère de
   continuation le touche. C'est ce qui protège même quand le terme long est
   inconnu du dictionnaire.

FRONTIÈRES : UN ÉCART ASSUMÉ PAR RAPPORT À LA RÈGLE 2 DE skills.yaml
====================================================================
L'en-tête de `skills.yaml` écrit la règle ainsi : un alias ne correspond que
s'il n'est « ni précédé ni suivi d'une lettre, d'un chiffre ou de + # . - ».

Appliquée à la lettre, cette règle crée un faux négatif évident : dans
« Développeur Java. », le point final interdirait de reconnaître `java`. Même
problème avec « Python, Java - Spring » où le tiret suit un espace.

Ce module applique donc une forme plus précise, de même intention :

    la frontière est violée si le caractère adjacent est
      - une lettre ou un chiffre                       -> « JavaScript »
      - « + » ou « # »                                 -> « C++ », « C# »
      - « . » ou « - » LUI-MÊME suivi (ou précédé) d'une lettre ou d'un chiffre
                                                       -> « Node.js », « ASP.NET »,
                                                          « e-commerce »

Un point ou un tiret de ponctuation ordinaire ne bloque donc plus rien, tandis
que les quatre protections visées par la règle restent entières. L'écart est
signalé à l'étudiante : c'est à elle de décider si l'en-tête de `skills.yaml`
doit être reformulé (section 37).

CASSE : DEUX LISTES, UNE SEULE RÈGLE (D-010)
============================================
`aliases` se compare sans tenir compte de la casse, `aliases_cs` en la tenant.
C'est ce qui permet de reconnaître « Machine Learning » et « Apprentissage
Automatique » tout en refusant « ml » en minuscules, alors que l'ancien drapeau
`case_sensitive` s'appliquait à l'entrée entière et cassait les deux.

CE QUE CE MODULE NE FAIT PAS
============================
- il ne déduit JAMAIS une compétence d'une autre (section 7.3 : PostgreSQL ne
  produit pas SQL) ; le rapprochement est le travail de la branche sémantique ;
- il ne lit JAMAIS `gold_skills`, `gold_conditions` ni `evaluation/gold/` : le
  moteur ne voit que `title` + `description` (section 6.3). Un test l'impose ;
- il ne décide pas du score : il produit des occurrences et des preuves.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import sections as mod_sections
from . import split

CHEMIN_DICTIONNAIRE = split.RACINE / "ai-engine" / "data" / "skills.yaml"

REQUIRED = "REQUIRED"
PREFERRED = "PREFERRED"

#: Nombre minimal de compétences pour qu'une offre soit exploitable (section 7.6).
MIN_COMPETENCES_OFFRE = 3

#: Marqueurs de la section 7.6. Comparés sans accents ni casse.
MARQUEURS_PREFERRED = (
    "souhaite", "souhaitee", "souhaitees", "souhaites",
    "un plus", "atout", "atouts", "nice to have", "preferred",
    "apprecie", "appreciee", "appreciees", "apprecies",
    "serait un avantage", "optionnel", "bonus",
)
MARQUEURS_REQUIRED = (
    "requis", "requise", "requises", "exige", "exigee", "exigees",
    "obligatoire", "obligatoires", "indispensable", "indispensables",
    "required", "must have", "must", "maitrise obligatoire",
)

#: Caractères qui, collés à un alias, interdisent la correspondance quoi qu'il
#: arrive. Voir l'en-tête : « C++ » et « C# » en dépendent.
_CONTINUATION_DURE = frozenset("+#")
#: Caractères qui ne bloquent que s'ils sont eux-mêmes suivis d'un alphanumérique.
_CONTINUATION_CONDITIONNELLE = frozenset(".-_")


def _sans_accents(s: str) -> str:
    import unicodedata

    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


_MARQUEURS_PREFERRED_N = tuple(_sans_accents(m) for m in MARQUEURS_PREFERRED)
_MARQUEURS_REQUIRED_N = tuple(_sans_accents(m) for m in MARQUEURS_REQUIRED)


# =============================================================================
# Le dictionnaire
# =============================================================================


@dataclass(frozen=True)
class Competence:
    """Une entrée du dictionnaire."""

    id: str
    label: str
    category: str
    ambiguous: bool = False
    esco_uri: str | None = None


@dataclass(frozen=True)
class _Entree:
    """Un alias indexé : son identifiant, et s'il est sensible à la casse."""

    alias: str
    skill_id: str
    sensible_casse: bool


class Dictionnaire:
    """Le dictionnaire de compétences, indexé pour la correspondance la plus longue.

    L'index est construit une fois. Les alias sont rangés par leur forme en
    minuscules ; la vérification de casse se fait au moment de la correspondance,
    pour les seuls alias de `aliases_cs`.
    """

    def __init__(self, document: dict) -> None:
        self.version: str = str(document.get("version", "(sans version)"))
        self.competences: dict[str, Competence] = {}
        self._index: dict[str, list[_Entree]] = {}
        self._longueur_max = 0
        problemes: list[str] = []

        for brut in document["skills"]:
            comp = Competence(
                id=brut["id"],
                label=brut["label"],
                category=brut.get("category", "(sans catégorie)"),
                ambiguous=bool(brut.get("ambiguous", False)),
                esco_uri=brut.get("esco_uri"),
            )
            if comp.id in self.competences:
                problemes.append(f"identifiant en double : {comp.id}")
            self.competences[comp.id] = comp

            alias_tous = [(a, False) for a in brut.get("aliases") or []]
            alias_tous += [(a, True) for a in brut.get("aliases_cs") or []]
            if not alias_tous:
                problemes.append(f"{comp.id} n'a aucun alias")
            for alias, sensible in alias_tous:
                alias = str(alias).strip()
                if not alias:
                    continue
                cle = alias.lower()
                self._index.setdefault(cle, []).append(_Entree(alias, comp.id, sensible))
                self._longueur_max = max(self._longueur_max, len(alias))

        if problemes:
            raise ValueError(
                "dictionnaire invalide :\n  " + "\n  ".join(problemes)
            )

    # --- chargement ---------------------------------------------------------

    @classmethod
    def charger(cls, chemin: Path | None = None) -> "Dictionnaire":
        chemin = chemin or CHEMIN_DICTIONNAIRE
        with chemin.open(encoding="utf-8") as f:
            return cls(yaml.safe_load(f))

    def __len__(self) -> int:
        return len(self.competences)

    @property
    def alias_connus(self) -> int:
        return sum(len(v) for v in self._index.values())

    # --- frontières ---------------------------------------------------------

    @staticmethod
    def _frontiere_libre(texte: str, position: int, sens: int) -> bool:
        """La frontière à `position` est-elle libre ? `sens` vaut -1 ou +1.

        `position` est l'index du caractère ADJACENT à l'alias, côté `sens`.
        Voir l'en-tête du module pour la règle exacte et l'écart assumé.
        """
        if position < 0 or position >= len(texte):
            return True  # début ou fin de texte : frontière libre
        c = texte[position]
        if c.isalnum():
            return False
        if c in _CONTINUATION_DURE:
            return False
        if c in _CONTINUATION_CONDITIONNELLE:
            # Bloque seulement si ce point / tiret est lui-même collé à un
            # alphanumérique du même côté : « Node.js », « e-commerce ».
            suivant = position + sens
            if 0 <= suivant < len(texte) and texte[suivant].isalnum():
                return False
        return True

    # --- correspondance -----------------------------------------------------

    def occurrences(self, texte: str) -> list[tuple[int, int, str, str]]:
        """Toutes les occurrences, de gauche à droite, sans chevauchement.

        Retourne (debut, fin, terme_trouvé, skill_id). Le terme est rendu tel
        qu'il est ÉCRIT dans le texte, pas tel qu'il est au dictionnaire : la
        preuve doit citer le CV (section 13).

        Le texte doit avoir été passé par `text.normaliser` : sans NFKC, un
        alias en gras Unicode ne correspondrait à rien.
        """
        trouvees: list[tuple[int, int, str, str]] = []
        i, n = 0, len(texte)
        while i < n:
            if not self._frontiere_libre(texte, i - 1, -1):
                i += 1
                continue
            # Correspondance la plus longue prioritaire : on descend en longueur.
            borne = min(self._longueur_max, n - i)
            for longueur in range(borne, 0, -1):
                candidat = texte[i : i + longueur]
                entrees = self._index.get(candidat.lower())
                if not entrees:
                    continue
                if not self._frontiere_libre(texte, i + longueur, +1):
                    continue
                entree = self._choisir(entrees, candidat)
                if entree is None:
                    # Alias sensible à la casse dont la casse ne convient pas
                    # (« ml » en minuscules) : on n'émet rien, et on continue à
                    # essayer des alias plus courts à la même position.
                    continue
                trouvees.append((i, i + longueur, candidat, entree.skill_id))
                i += longueur
                break
            else:
                i += 1
        return trouvees

    @staticmethod
    def _choisir(entrees: list[_Entree], candidat: str) -> _Entree | None:
        """L'entrée qui convient pour ce texte trouvé, ou None.

        Un alias insensible à la casse l'emporte toujours. Un alias sensible ne
        convient que si la casse correspond exactement.
        """
        for e in entrees:
            if not e.sensible_casse:
                return e
        for e in entrees:
            if e.alias == candidat:
                return e
        return None


# =============================================================================
# Résultats d'extraction
# =============================================================================


@dataclass(frozen=True)
class Preuve:
    """Où et comment une compétence a été trouvée (section 7.5).

    `section_fiable` est False quand le découpage était incertain (colonnes
    entrelacées, voir `sections.py`). L'explication doit alors présenter la
    section avec réserve, jamais comme une certitude.
    """

    terme: str
    """Le terme tel qu'il est écrit dans le document."""

    section: str
    """Nom canonique de la section, ou « ? » si inconnue."""

    titre_section: str
    extrait: str
    position: int
    section_fiable: bool = True


@dataclass(frozen=True)
class CompetenceTrouvee:
    """Une compétence canonique, et toutes ses preuves dans le document."""

    skill_id: str
    preuves: tuple[Preuve, ...]
    ponderation: str = REQUIRED
    """REQUIRED ou PREFERRED. N'a de sens que pour une offre (section 9.1)."""

    @property
    def termes(self) -> tuple[str, ...]:
        """Les écritures distinctes rencontrées, dans l'ordre d'apparition."""
        return tuple(dict.fromkeys(p.terme for p in self.preuves))


@dataclass(frozen=True)
class ExtractionCV:
    competences: tuple[CompetenceTrouvee, ...]
    segmentation: mod_sections.Segmentation
    avertissements: tuple[str, ...] = field(default=())

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(c.skill_id for c in self.competences)


class OffrePauvre(ValueError):
    """Levée quand une offre n'atteint pas MIN_COMPETENCES_OFFRE (section 7.6)."""


@dataclass(frozen=True)
class ExtractionOffre:
    competences: tuple[CompetenceTrouvee, ...]

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(c.skill_id for c in self.competences)

    def poids(self, skill_weights: dict[str, int]) -> dict[str, int]:
        """wᵢ par compétence, d'après `skill_weights` de la configuration."""
        cle = {REQUIRED: "required", PREFERRED: "preferred"}
        return {c.skill_id: skill_weights[cle[c.ponderation]] for c in self.competences}


# =============================================================================
# Extraction
# =============================================================================


def _extrait_autour(texte: str, position: int, largeur: int = 90) -> str:
    """La ligne qui contient `position`, raccourcie si elle est longue.

    On rend la LIGNE et non une fenêtre de caractères : une ligne de CV est une
    unité lisible, une fenêtre coupe les mots et donne une preuve illisible.
    """
    debut = texte.rfind("\n", 0, position) + 1
    fin = texte.find("\n", position)
    ligne = texte[debut : fin if fin != -1 else len(texte)].strip()
    if len(ligne) <= largeur:
        return ligne
    relatif = position - debut
    gauche = max(0, relatif - largeur // 2)
    return ("…" if gauche else "") + ligne[gauche : gauche + largeur].strip() + "…"


def _section_a(segmentation: mod_sections.Segmentation, texte: str, position: int):
    """La section qui contient cette position, par recherche du texte de section.

    On retrouve la section par le contenu plutôt que par des index, parce que le
    découpage a pu détacher ou fusionner des titres : des index calculés sur le
    texte d'origine ne correspondraient plus.
    """
    ligne = _extrait_autour(texte, position, largeur=10_000)
    for sec in segmentation.sections:
        if ligne and ligne in sec.texte:
            noms = "+".join(sec.canoniques)
            return noms, sec.titre_brut, sec.fiable
    return "?", "", False


def extraire_cv(texte: str, dico: Dictionnaire | None = None) -> ExtractionCV:
    """Les compétences d'un CV, avec leurs preuves.

    `texte` doit venir de `text.depuis_pdf` ou `text.normaliser`.
    Le découpage en sections ne filtre RIEN : on cherche dans tout le texte, y
    compris hors des sections reconnues. Une compétence citée seulement dans un
    projet ou dans une ligne d'accroche doit être trouvée (piège volontaire,
    section 5.4).
    """
    dico = dico or Dictionnaire.charger()
    segmentation = mod_sections.decouper(texte)

    par_id: dict[str, list[Preuve]] = {}
    for debut, _fin, terme, skill_id in dico.occurrences(texte):
        nom, titre, fiable = _section_a(segmentation, texte, debut)
        par_id.setdefault(skill_id, []).append(
            Preuve(
                terme=terme,
                section=nom,
                titre_section=titre,
                extrait=_extrait_autour(texte, debut),
                position=debut,
                section_fiable=fiable,
            )
        )

    competences = tuple(
        CompetenceTrouvee(skill_id=sid, preuves=tuple(preuves))
        for sid, preuves in par_id.items()
    )
    return ExtractionCV(
        competences=competences,
        segmentation=segmentation,
        avertissements=segmentation.avertissements,
    )


def _ponderation_par_ligne(texte: str) -> list[str]:
    """La pondération en vigueur pour chaque ligne du texte de l'offre.

    Règle, déterministe et indépendante de la mise en page (D-018) :
      - une ligne qui porte un marqueur `preferred` et aucun marqueur `required`
        passe en PREFERRED ;
      - une ligne qui porte un marqueur `required` passe en REQUIRED ;
      - une ligne qui porte LES DEUX passe en REQUIRED (D-018) ;
      - une ligne sans marqueur HÉRITE de la dernière ligne qui en portait un :
        c'est le cas réel « Compétences requises : » suivi d'une liste à puces ;
      - au départ, et donc en l'absence de tout marqueur : REQUIRED
        (section 7.6, « par défaut : required »).
    """
    courant = REQUIRED
    sortie: list[str] = []
    for ligne in texte.split("\n"):
        n = _sans_accents(ligne)
        a_required = any(m in n for m in _MARQUEURS_REQUIRED_N)
        a_preferred = any(m in n for m in _MARQUEURS_PREFERRED_N)
        if a_required:
            courant = REQUIRED
        elif a_preferred:
            courant = PREFERRED
        sortie.append(courant)
    return sortie


def extraire_offre(
    titre: str,
    description: str,
    dico: Dictionnaire | None = None,
    exiger_minimum: bool = True,
) -> ExtractionOffre:
    """Les compétences d'une offre, avec REQUIRED / PREFERRED.

    Le moteur ne reçoit QUE `titre` et `description` (section 6.3) : ni
    `gold_skills`, ni `gold_conditions`, ni aucune annotation.

    `exiger_minimum=False` sert à l'analyse d'une offre qu'on veut inspecter
    sans la refuser — par exemple pour expliquer à l'utilisatrice pourquoi elle
    est trop pauvre. Le refus de la section 7.6 reste le comportement par défaut.
    """
    dico = dico or Dictionnaire.charger()
    texte = f"{titre}\n{description}"
    ponderations = _ponderation_par_ligne(texte)

    # Index du début de chaque ligne, pour retrouver la pondération d'une position.
    debuts: list[int] = []
    curseur = 0
    for ligne in texte.split("\n"):
        debuts.append(curseur)
        curseur += len(ligne) + 1

    def ponderation_de(position: int) -> str:
        indice = 0
        for k, debut in enumerate(debuts):
            if debut > position:
                break
            indice = k
        return ponderations[indice]

    par_id: dict[str, list[Preuve]] = {}
    poids: dict[str, str] = {}
    for debut, _fin, terme, skill_id in dico.occurrences(texte):
        par_id.setdefault(skill_id, []).append(
            Preuve(
                terme=terme,
                section="offre",
                titre_section="",
                extrait=_extrait_autour(texte, debut),
                position=debut,
            )
        )
        p = ponderation_de(debut)
        # D-018 : une compétence vue au moins une fois comme requise l'est.
        if poids.get(skill_id) != REQUIRED:
            poids[skill_id] = p

    competences = tuple(
        CompetenceTrouvee(
            skill_id=sid, preuves=tuple(preuves), ponderation=poids.get(sid, REQUIRED)
        )
        for sid, preuves in par_id.items()
    )

    if exiger_minimum and len(competences) < MIN_COMPETENCES_OFFRE:
        trouvees = ", ".join(c.skill_id for c in competences) or "aucune"
        raise OffrePauvre(
            f"Cette offre ne nomme que {len(competences)} compétence(s) reconnue(s) "
            f"({trouvees}), minimum {MIN_COMPETENCES_OFFRE} (section 7.6). Elle décrit "
            "probablement un poste en termes de missions ou d'architecture plutôt "
            "qu'en nommant des technologies. MatchMyCV ne peut pas produire de "
            "comparaison fiable à partir de ce texte."
        )
    return ExtractionOffre(competences=competences)

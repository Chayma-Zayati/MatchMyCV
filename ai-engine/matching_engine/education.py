"""Rattachement du diplôme d'un CV à un domaine de formation (section 9.3).

LA PIÈCE QUI MANQUAIT
=====================
`scoring.Moteur.apparier` reçoit `domaines_cv`, et la section 9.3 définit
S_education comme le croisement « domaine de formation du candidat × domaine de
l'offre ». Mais rien ne répondait à la première moitié de la question : à quel
domaine appartient « Master 1 Statistique et analyse de données » ? Sans ce
module, `domaines_cv` restait vide, S_education valait 0 pour tous les candidats
et un dixième de S_match était inerte. Constaté le 2026-12-03, en préparant le
balayage de τ : régler τ sur un moteur dont S_education est mort aurait réglé un
autre moteur que celui qui sera évalué.

D'OÙ VIENNENT LES MOTS-CLÉS
===========================
De `education_domains.yaml`, comme la section 9.3 l'exige — source unique, jamais
recopiée ailleurs. Et dans ce fichier, ils viennent des **descriptions des
domaines déjà écrites**, plus leurs équivalents anglais (section 6.1 : CV en
français ou en anglais). Ils n'ont PAS été relevés dans les CV de développement :
les choisir en lisant les CV aurait ajusté ce composant à l'ensemble de réglage,
et l'aurait fait paraître meilleur qu'il ne l'est.

CE QUE L'ÉCHEC DE RATTACHEMENT COÛTE, EXACTEMENT
================================================
Un diplôme non reconnu donne `autre`, dont la ligne vaut 0.0 partout (piège
documenté en D-016). C'est une perte, mais elle est **neutre pour le classement**
du CV concerné : S_education prend alors la même valeur pour ses 30 offres, donc
leur ordre ne change pas. Elle retire 0,10 à son score absolu sans déplacer une
seule offre. Un rattachement **faux**, en revanche, déplace des offres : c'est
pourquoi la règle préfère la spécialité au générique au lieu d'accumuler.

CE QUE CE MODULE NE FAIT PAS
============================
Il ne lit pas le niveau du diplôme (Licence, Master, ingénieur) : la section 9.3
l'exclut explicitement de S_education, c'est l'affaire du module de conditions.
"""

from __future__ import annotations

import functools
import unicodedata
from pathlib import Path

#: Domaine attribué quand aucun mot-clé n'est reconnu. Sa ligne vaut 0.0 pour
#: toutes les colonnes : voir l'avertissement de D-016.
DOMAINE_INCONNU = "autre"

#: Spécialités de l'informatique. Au sein d'une même ligne de diplôme, elles
#: l'emportent sur `informatique` générique : « Master Sécurité des systèmes
#: informatiques » est une formation en sécurité, et la retenir AUSSI comme
#: informatique générique ferait remonter la valeur de 0,5 à 1,0 pour une offre
#: backend, ce qui viderait les lignes spécialisées de la matrice de leur sens.
SPECIALITES = ("informatique-data", "informatique-securite")

GENERIQUE = "informatique"


class ReglesIntrouvables(FileNotFoundError):
    pass


class ReglesIncompletes(ValueError):
    """Le fichier de règles n'a pas de bloc `formation_keywords`.

    On lève au lieu de rendre une liste vide : une liste vide produirait
    silencieusement S_education = 0 partout, exactement la panne que ce module
    existe pour corriger.
    """


def _sans_accents(texte: str) -> str:
    """Minuscules sans accents, pour comparer « Électronique » à « electronique ».

    C'est le seul endroit du module où les accents sont retirés, comme
    `sections._cle` l'est pour les titres : ailleurs, le texte reste intact.
    """
    decompose = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn")


@functools.lru_cache(maxsize=4)
def charger_mots_cles(chemin: str | Path) -> dict[str, tuple[str, ...]]:
    """Les mots-clés par domaine de formation, normalisés une fois pour toutes."""
    import yaml

    chemin = Path(chemin)
    if not chemin.is_file():
        raise ReglesIntrouvables(
            f"{chemin} est introuvable. C'est la source unique de S_education "
            "(section 9.3) ; sans elle le sous-score ne peut pas être calculé."
        )
    donnees = yaml.safe_load(chemin.read_text(encoding="utf-8")) or {}
    brut = donnees.get("formation_keywords")
    if not brut:
        raise ReglesIncompletes(
            f"{chemin} n'a pas de bloc `formation_keywords`. Sans lui, aucun "
            "diplôme n'est rattaché, S_education vaut 0 pour tous les candidats "
            "et le sous-score est inerte sans que rien ne le signale."
        )
    return {
        domaine: tuple(_sans_accents(m) for m in mots)
        for domaine, mots in brut.items()
    }


def _domaines_d_une_ligne(
    ligne: str, mots_cles: dict[str, tuple[str, ...]]
) -> set[str]:
    cle = _sans_accents(ligne)
    trouves = {
        domaine
        for domaine, mots in mots_cles.items()
        if any(mot in cle for mot in mots)
    }
    # La spécialité l'emporte sur le générique, au sein de cette ligne seulement.
    if trouves & set(SPECIALITES):
        trouves.discard(GENERIQUE)
    return trouves


def domaines_de_formation(
    texte_formation: str, chemin_regles: str | Path
) -> tuple[str, ...]:
    """Les domaines de formation reconnus dans la section Formation d'un CV.

    Rend plusieurs domaines quand le CV cumule des formations de natures
    différentes — c'est voulu : la section 9.3 garde alors la **valeur la plus
    haute** de la matrice, et c'est `scoring._s_education` qui s'en charge. Ce
    module ne choisit pas, il reconnaît.

    Rend `("autre",)` si rien n'est reconnu, ce qui donne S_education = 0 pour
    toutes les offres de ce CV — donc sans effet sur son classement.
    """
    mots_cles = charger_mots_cles(chemin_regles)
    trouves: set[str] = set()
    for ligne in texte_formation.splitlines():
        trouves |= _domaines_d_une_ligne(ligne, mots_cles)
    if not trouves:
        return (DOMAINE_INCONNU,)
    return tuple(sorted(trouves))

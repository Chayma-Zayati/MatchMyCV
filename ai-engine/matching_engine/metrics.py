"""P@5, R@5 et NDCG@5 (section 21). Seul endroit où ces formules existent.

RAISON D'ÊTRE
=============
Ces trois métriques décident de tout ce que le projet affirme : le choix de τ et
des poids (section 11), la comparaison aux baselines B1 et B2 (section 20),
l'ablation (section 23), donc les hypothèses H1 à H3. Une erreur ici ne se verrait
nulle part ailleurs — un classement médiocre paraîtrait bon, ou l'inverse.

C'est pourquoi `test_metrics.py` compare chaque valeur à `ndcg_score` de
scikit-learn sur des exemples jouets, comme la section 26 l'exige. On ne se sert
PAS de scikit-learn ici même : écrire les formules permet de les montrer au
rapport, et la comparaison à une implémentation de référence est un contrôle plus
fort qu'un simple appel.

LES DÉCISIONS QUI SONT ENCODÉES ICI
===================================
- **Pertinente = note ≥ 3** (section 21), pour P@5 et R@5 seulement. Une note
  résolue peut valoir 2,5 (écart de 1 entre annotatrices → moyenne, section 19.3) :
  elle n'est alors PAS pertinente.
- **Gains linéaires** pour le NDCG, et non 2^rel − 1 : c'est le comportement par
  défaut de `ndcg_score`, et la section 21 l'a fixé ainsi.
- **Un CV sans aucune offre pertinente est exclu de P@5 et R@5** (section 21),
  mais pas du NDCG@5 si celui-ci est défini (D-022). La règle de sélection est
  dans `ndcg_est_defini` et `a_une_offre_pertinente`, pas dispersée dans les
  scripts : D-029 impose que le réglage et l'évaluation utilisent la même.
- **R@5 ne peut pas atteindre 1 si le CV a plus de 5 offres pertinentes**
  (section 21) ; `plafond_rappel` le rend explicite au lieu de laisser croire à
  une contre-performance.

CE QUE CE MODULE NE FAIT PAS
============================
Il ne lit aucun fichier, ne connaît ni les CV ni les offres, et ne décide pas
quels CV entrent dans une moyenne : il reçoit des listes de notes et rend des
nombres. Les moyennes et les exclusions sont le travail des scripts
d'`evaluation/`, qui appellent les prédicats définis ici.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Iterable, Sequence

#: Note à partir de laquelle une offre est « pertinente » (section 21). Ne
#: concerne que P@5 et R@5 : le NDCG utilise les notes elles-mêmes comme gains.
SEUIL_PERTINENCE = 3.0

#: Profondeur des métriques (section 21). Toutes les hypothèses sont écrites à 5.
K_DEFAUT = 5


class ClassementVide(ValueError):
    """Un classement sans aucune offre ne produit aucune métrique.

    On lève plutôt que de rendre 0 : un 0 se confondrait avec un classement
    réellement mauvais, alors qu'un classement vide est une panne du moteur ou
    un CV mal chargé. La section 0.2 interdit de présenter une panne comme un
    résultat.
    """


def _verifier(notes_classees: Sequence[float]) -> None:
    if not notes_classees:
        raise ClassementVide(
            "classement vide : aucune offre à évaluer. Vérifier que le moteur a "
            "bien rendu un classement pour ce CV."
        )
    for note in notes_classees:
        if note < 0:
            raise ValueError(f"note négative : {note}. L'échelle est 0 à 4 (section 19.1).")


def precision_at_k(notes_classees: Sequence[float], k: int = K_DEFAUT) -> float:
    """Part d'offres pertinentes parmi les k premières.

    `notes_classees` : les notes humaines des offres DANS L'ORDRE où le moteur
    les a classées. Le dénominateur est k, pas le nombre d'offres examinées :
    c'est la définition de la section 21, et elle pénalise donc un classement
    qui rendrait moins de k offres.
    """
    _verifier(notes_classees)
    pertinentes = sum(1 for n in notes_classees[:k] if n >= SEUIL_PERTINENCE)
    return pertinentes / k


def recall_at_k(notes_classees: Sequence[float], k: int = K_DEFAUT) -> float:
    """Part des offres pertinentes du CV qui apparaissent dans les k premières.

    Lève si le CV n'a aucune offre pertinente : le rappel serait 0/0. La section
    21 exclut ces CV de la moyenne, et c'est à l'appelant de le faire en
    consultant `a_une_offre_pertinente` — rendre 0 silencieusement ferait
    baisser la moyenne pour une raison qui n'a rien à voir avec le moteur.
    """
    _verifier(notes_classees)
    total = sum(1 for n in notes_classees if n >= SEUIL_PERTINENCE)
    if total == 0:
        raise ValueError(
            "ce CV n'a aucune offre pertinente : R@5 n'est pas défini. La section "
            "21 l'exclut de la moyenne — utiliser `a_une_offre_pertinente` avant "
            "d'appeler."
        )
    trouvees = sum(1 for n in notes_classees[:k] if n >= SEUIL_PERTINENCE)
    return trouvees / total


def plafond_rappel(notes_classees: Sequence[float], k: int = K_DEFAUT) -> float:
    """La valeur maximale que R@k peut atteindre pour ce CV.

    Vaut 1 si le CV a au plus k offres pertinentes, et moins sinon. La section 21
    demande de le signaler : sans cela, un R@5 de 0,55 sur un CV qui a 9 offres
    pertinentes passerait pour un échec alors que c'est le maximum possible.
    """
    total = sum(1 for n in notes_classees if n >= SEUIL_PERTINENCE)
    if total == 0:
        return 0.0
    return min(k, total) / total


def dcg_at_k(notes_classees: Sequence[float], k: int = K_DEFAUT) -> float:
    """DCG@k à gains linéaires : Σ rel_i / log2(i + 1), i de 1 à k."""
    _verifier(notes_classees)
    return sum(
        note / math.log2(rang + 1)
        for rang, note in enumerate(notes_classees[:k], start=1)
    )


def ndcg_at_k(notes_classees: Sequence[float], k: int = K_DEFAUT) -> float:
    """NDCG@k = DCG@k / IDCG@k, où IDCG est le DCG du classement idéal.

    Le classement idéal est obtenu en triant les notes par ordre décroissant :
    c'est le meilleur classement atteignable pour ce CV, donc le NDCG mesure la
    distance au mieux possible et non à un idéal abstrait.

    Lève si toutes les notes sont nulles (IDCG = 0). C'est exactement la
    condition de D-022 : `ndcg_est_defini` permet de le vérifier d'abord.
    """
    _verifier(notes_classees)
    idcg = dcg_at_k(sorted(notes_classees, reverse=True), k)
    if idcg == 0:
        raise ValueError(
            "toutes les notes de ce CV sont nulles : IDCG@k = 0 et le NDCG n'est "
            "pas défini. Utiliser `ndcg_est_defini` avant d'appeler (D-022)."
        )
    return dcg_at_k(notes_classees, k) / idcg


# --- qui entre dans quelle moyenne (section 21, D-022, D-029) ----------------


def ndcg_est_defini(notes: Sequence[float], k: int = K_DEFAUT) -> bool:
    """Le NDCG@k de ce CV est-il défini ?

    Oui dès qu'au moins une note est non nulle : l'IDCG@k est alors strictement
    positif, car le classement idéal place cette note au premier rang, dont le
    poids 1/log2(2) = 1 est le plus élevé.

    C'EST LE PRÉDICAT DE SÉLECTION DU RÉGLAGE ET DE L'ÉVALUATION (D-029).
    Les deux doivent utiliser le même, sinon τ est optimisé pour une mesure
    différente de celle qui est rapportée. Il est plus large que
    `a_une_offre_pertinente` : un CV dont les meilleures notes sont des 1 et des
    2 compte ici, et c'est voulu — `SYN-02` au développement, `CVT-02` et
    `CVT-08` au test.
    """
    del k  # la réponse ne dépend pas de k : un seul gain non nul suffit
    return any(note > 0 for note in notes)


def a_une_offre_pertinente(notes: Sequence[float]) -> bool:
    """Ce CV a-t-il au moins une offre de note ≥ 3 ?

    Prédicat de sélection de **P@5 et R@5 seulement** (section 21). Plus étroit
    que `ndcg_est_defini` : ne pas les confondre, c'est précisément l'erreur que
    D-029 corrige.
    """
    return any(note >= SEUIL_PERTINENCE for note in notes)


# =============================================================================
# Évaluation de l'extraction (section 22)
# =============================================================================


@dataclasses.dataclass(frozen=True)
class ScoreExtraction:
    """Précision, rappel et F1 micro d'une campagne d'extraction (section 22)."""

    tp: int
    fp: int
    fn: int

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else 0.0

    @property
    def rappel(self) -> float:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.rappel
        return 2 * p * r / (p + r) if p + r else 0.0

    @property
    def atteint_h4(self) -> bool:
        """F1 ≥ 0,80, le seuil opérationnel fixé d'avance par H4 (section 4)."""
        return self.f1 >= 0.80


def micro_prf(paires: Iterable[tuple[set[str], set[str]]]) -> ScoreExtraction:
    """P, R, F1 en moyenne **micro** sur un ensemble de documents (section 22).

    Chaque paire est (identifiants extraits, identifiants attendus). Micro et
    non macro : la section 22 l'impose, et c'est le bon choix ici parce que les
    documents ont des tailles très différentes — un CV à 19 compétences
    attendues et un CV à 4 ne doivent pas peser pareil dans une mesure
    d'extraction, contrairement au classement où l'unité est le CV (section 5.2).

    Les ensembles sont comparés sur les **identifiants canoniques**, jamais sur
    les termes écrits : « Postgres » et « PostgreSQL » sont la même réponse.
    """
    tp = fp = fn = 0
    for predits, attendus in paires:
        tp += len(predits & attendus)
        fp += len(predits - attendus)
        fn += len(attendus - predits)
    return ScoreExtraction(tp=tp, fp=fp, fn=fn)

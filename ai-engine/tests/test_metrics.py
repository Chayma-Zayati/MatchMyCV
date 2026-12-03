"""Vérifie P@5, R@5 et NDCG@5 (sections 21 et 26).

Deux familles de tests, et les deux sont nécessaires :

1. **Cas calculés à la main**, où la valeur attendue est écrite dans le test avec
   son calcul. Un test qui compare deux implémentations ne détecte pas une erreur
   de DÉFINITION partagée par les deux.

2. **Comparaison à `ndcg_score` de scikit-learn** sur des exemples jouets, comme
   la section 26 l'exige. C'est ce qui attrape les erreurs de définition : si
   notre NDCG utilisait des gains exponentiels ou un IDCG mal construit, l'écart
   apparaîtrait ici.

Attention au piège de `ndcg_score` : il attend (y_true, y_score) et refait le
classement lui-même, alors que `ndcg_at_k` reçoit les notes DÉJÀ classées. Pour
les faire coïncider on fabrique des scores décroissants, ce qui reproduit
exactement l'ordre donné.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import metrics  # noqa: E402


def _ndcg_sklearn(notes_classees: list[float], k: int = 5) -> float:
    """Le NDCG@k de référence, par scikit-learn.

    `ndcg_score` reclasse selon y_score ; on lui donne donc des scores
    strictement décroissants, de sorte que son classement soit exactement
    l'ordre de `notes_classees`.
    """
    from sklearn.metrics import ndcg_score

    scores = [float(len(notes_classees) - i) for i in range(len(notes_classees))]
    return float(ndcg_score([notes_classees], [scores], k=k))


# --- P@5 --------------------------------------------------------------------


def test_precision_cas_calcule_a_la_main():
    """Top 5 = [4, 2, 3, 0, 1] : deux notes ≥ 3 (le 4 et le 3), donc 2/5."""
    assert metrics.precision_at_k([4, 2, 3, 0, 1] + [0] * 25) == pytest.approx(0.4)


def test_precision_le_denominateur_est_k_et_non_le_nombre_d_offres():
    """Section 21 : P@5 = pertinentes / 5. Un classement qui ne rendrait que
    3 offres est donc pénalisé, et c'est voulu : il manque des offres."""
    assert metrics.precision_at_k([4, 4, 4]) == pytest.approx(0.6)


def test_une_note_de_deux_virgule_cinq_n_est_pas_pertinente():
    """La résolution produit des notes à 0,5 (section 19.3). Le seuil reste ≥ 3 :
    2,5 ne compte pas. Sans ce test, un `>= 2.5` passerait inaperçu."""
    assert metrics.precision_at_k([2.5, 2.5, 2.5, 2.5, 2.5]) == 0.0
    assert metrics.precision_at_k([3.0, 2.5, 2.5, 2.5, 2.5]) == pytest.approx(0.2)


def test_precision_ne_peut_pas_depasser_zero_virgule_huit_sur_ce_corpus():
    """Limite structurelle de la section 31 : au plus 4 offres pertinentes par
    CV, donc P@5 ≤ 4/5. Ce test fixe la borne pour qu'un P@5 de 1,0 dans un
    résultat soit immédiatement suspect."""
    assert metrics.precision_at_k([4, 4, 4, 4, 0]) == pytest.approx(0.8)


# --- R@5 --------------------------------------------------------------------


def test_rappel_cas_calcule_a_la_main():
    """3 pertinentes au total, 2 dans le top 5 : 2/3."""
    notes = [4, 1, 3, 0, 1] + [0] * 20 + [3] + [0] * 4
    assert metrics.recall_at_k(notes) == pytest.approx(2 / 3)


def test_le_rappel_d_un_cv_sans_offre_pertinente_leve():
    """0/0. La section 21 exclut ces CV de la moyenne ; rendre 0 ferait baisser
    la moyenne pour une raison étrangère au moteur (cas `CVT-02`, `CVT-08`)."""
    with pytest.raises(ValueError, match="aucune offre pertinente"):
        metrics.recall_at_k([2, 1, 1, 0, 0])


def test_le_plafond_du_rappel_est_signale():
    """Section 21 : avec plus de 5 offres pertinentes, R@5 ne peut pas valoir 1.
    Ici 8 pertinentes, donc le plafond est 5/8."""
    notes = [4] * 8 + [0] * 22
    assert metrics.plafond_rappel(notes) == pytest.approx(0.625)
    assert metrics.recall_at_k(notes) == pytest.approx(0.625)  # le top 5 est parfait


def test_le_plafond_vaut_un_quand_il_y_a_au_plus_cinq_pertinentes():
    assert metrics.plafond_rappel([4, 3, 3] + [0] * 27) == 1.0


# --- NDCG@5 -----------------------------------------------------------------


def test_ndcg_classement_parfait_vaut_un():
    assert metrics.ndcg_at_k([4, 3, 2, 1, 0] + [0] * 25) == pytest.approx(1.0)


def test_ndcg_cas_calcule_a_la_main():
    """Classement [0, 4] contre l'idéal [4, 0].

        DCG  = 0/log2(2) + 4/log2(3) = 4 / 1,584963 = 2,523719
        IDCG = 4/log2(2) + 0/log2(3) = 4
        NDCG = 0,630930
    """
    attendu = (4 / math.log2(3)) / 4
    assert metrics.ndcg_at_k([0, 4], k=5) == pytest.approx(attendu)
    assert attendu == pytest.approx(0.6309298, abs=1e-7)


def test_ndcg_les_gains_sont_lineaires_et_non_exponentiels():
    """Section 21 : gains linéaires, comme `ndcg_score`. Avec des gains 2^rel − 1,
    le classement [0, 4] donnerait (2^4−1)/log2(3) / (2^4−1) = la même valeur ici,
    donc on utilise un cas où les deux diffèrent : [1, 4] contre l'idéal [4, 1].

        linéaire    : (1 + 4/log2(3))  / (4  + 1/log2(3)) = 0,7609096
        exponentiel : (1 + 15/log2(3)) / (15 + 1/log2(3)) = 0,6694385

    Les deux bornes sont calculées dans le test lui-même et non recopiées : une
    valeur écrite de tête se trompe sur les derniers chiffres, ce qui est arrivé
    à la première rédaction de ce test.
    """
    racine = math.log2(3)
    attendu_lineaire = (1 + 4 / racine) / (4 + 1 / racine)
    attendu_exponentiel = (1 + 15 / racine) / (15 + 1 / racine)
    assert attendu_lineaire != pytest.approx(attendu_exponentiel, abs=1e-3)

    valeur = metrics.ndcg_at_k([1, 4], k=5)
    assert valeur == pytest.approx(attendu_lineaire)
    assert valeur != pytest.approx(attendu_exponentiel, abs=1e-3)


def test_ndcg_d_un_cv_aux_notes_toutes_nulles_leve():
    """IDCG = 0. C'est le cas que D-022 écarte, et il ne doit pas rendre 0 : un
    0 se confondrait avec un classement réellement mauvais."""
    with pytest.raises(ValueError, match="toutes les notes"):
        metrics.ndcg_at_k([0] * 30)


def test_ndcg_ne_regarde_que_les_k_premieres():
    """Déplacer une offre du rang 6 au rang 30 ne change pas NDCG@5 : l'IDCG, lui,
    dépend de toutes les notes, donc ce test vérifie que les deux sont cohérents."""
    a = [4, 0, 0, 0, 0, 3] + [0] * 24
    b = [4, 0, 0, 0, 0] + [0] * 24 + [3]
    assert metrics.ndcg_at_k(a) == pytest.approx(metrics.ndcg_at_k(b))


# --- comparaison à scikit-learn (exigence de la section 26) -----------------

EXEMPLES_JOUETS = [
    [4, 3, 2, 1, 0, 0, 0, 0],      # parfait
    [0, 0, 0, 0, 1, 2, 3, 4],      # inversé
    [0, 4],                        # le cas calculé à la main
    [1, 4],                        # celui qui distingue les gains
    [2, 2, 2, 2, 2, 2],            # toutes égales
    [4, 0, 0, 0, 0, 3, 0, 0],      # une pertinente hors du top 5
    [0.5, 1.5, 2.5, 3.0, 1.0],     # notes fractionnaires de la résolution
    [3, 0, 0, 0, 0],               # une seule note non nulle
    [1] * 30,                      # le profil faible : que des 1 (cas `SYN-02`)
    [0] * 25 + [1, 2, 1, 1, 2],    # pertinence tardive, NDCG@5 nul mais défini
]


@pytest.mark.parametrize("notes", EXEMPLES_JOUETS)
def test_notre_ndcg_coincide_avec_scikit_learn(notes: list[float]):
    """LE test de référence de la section 26.

    Une erreur de définition — gains exponentiels, IDCG construit sur les k
    premières notes au lieu de toutes, logarithme en base e — serait invisible
    dans les tests calculés à la main si je l'avais faite deux fois. Elle
    apparaît ici.
    """
    assert metrics.ndcg_at_k(notes, k=5) == pytest.approx(_ndcg_sklearn(notes, k=5))


@pytest.mark.parametrize("k", [1, 2, 3, 5, 8])
def test_la_coincidence_tient_a_toutes_les_profondeurs(k: int):
    """k = 5 partout dans le projet, mais si cela changeait un jour, le test
    doit déjà couvrir le cas plutôt que de donner une fausse assurance."""
    notes = [2, 0, 4, 1, 3, 0, 1, 2]
    assert metrics.ndcg_at_k(notes, k=k) == pytest.approx(_ndcg_sklearn(notes, k=k))


# --- les prédicats de sélection (D-022, D-029) ------------------------------


def test_un_cv_sans_offre_pertinente_garde_un_ndcg_defini():
    """LE CŒUR DE D-022 ET D-029.

    `SYN-02` au développement, `CVT-02` et `CVT-08` au test : aucune offre notée
    ≥ 3, mais des notes 1 et 2, donc un IDCG positif. Ils comptent dans le
    NDCG@5 et pas dans P@5 / R@5. Confondre les deux prédicats reviendrait à
    régler τ sur une mesure différente de celle qu'on publie.
    """
    notes = [2, 1, 1, 0, 2] + [1] * 25
    assert metrics.ndcg_est_defini(notes)
    assert not metrics.a_une_offre_pertinente(notes)
    assert 0 < metrics.ndcg_at_k(notes) <= 1


def test_les_deux_predicats_ne_sont_pas_le_meme():
    """Garde-fou contre une « simplification » qui les unifierait."""
    assert metrics.ndcg_est_defini([1]) and not metrics.a_une_offre_pertinente([1])
    assert metrics.ndcg_est_defini([4]) and metrics.a_une_offre_pertinente([4])
    assert not metrics.ndcg_est_defini([0, 0])
    assert not metrics.a_une_offre_pertinente([0, 0])


def test_une_note_fractionnaire_sous_le_seuil_ne_rend_pas_pertinent():
    assert not metrics.a_une_offre_pertinente([2.5, 1.5, 0.5])
    assert metrics.a_une_offre_pertinente([3.0])


# --- pannes plutôt que faux résultats ---------------------------------------


def test_un_classement_vide_leve_au_lieu_de_rendre_zero():
    """Section 0.2 : ne jamais présenter une panne comme un résultat. Un
    classement vide signale un moteur en échec, pas un mauvais classement."""
    for fonction in (metrics.precision_at_k, metrics.recall_at_k, metrics.ndcg_at_k):
        with pytest.raises(metrics.ClassementVide):
            fonction([])


def test_une_note_negative_est_refusee():
    """L'échelle est 0 à 4 (section 19.1). Une note négative viendrait d'un
    fichier d'annotation abîmé, et donnerait un NDCG silencieusement faux."""
    with pytest.raises(ValueError, match="négative"):
        metrics.ndcg_at_k([4, -1, 2])

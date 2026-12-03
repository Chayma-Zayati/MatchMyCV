"""B2, la baseline sémantique : `S_global` seul (section 20).

DÉFINITION, ET POURQUOI ELLE IMPORTE LE MOTEUR
==============================================
La section 20 définit B2 comme « cosinus entre embedding du CV et embedding de
l'offre = **S_global seul** ». Ce module n'implémente donc aucun calcul : il
appelle le même `Encodeur` que l'hybride, avec le même modèle et la **même
révision figée** (D-021). Recalculer un cosinus ici créerait une seconde
implémentation qui pourrait dériver — un modèle différent, un texte nettoyé
autrement, une normalisation L2 oubliée — et la comparaison de la section 20
perdrait tout sens sans que rien ne le signale.

LA CALIBRATION N'EST PAS APPLIQUÉE, ET C'EST VOULU
==================================================
La section 20 le dit : « la calibration est monotone : même classement ».
`cal(s) = min(1, max(0, (s − a)/(b − a)))` est croissante en s, donc elle ne
change aucun ordre — elle ne fait que ramener les valeurs dans [0,1]. L'appliquer
ou non donne exactement le même NDCG, la même P@5 et la même R@5.

On ne l'applique pas, pour deux raisons :
  - un écrasement aux bornes (tout ce qui dépasse b vaut 1) créerait des égalités
    artificielles entre offres, que le départage par identifiant trancherait au
    lieu de la similarité réelle ;
  - B2 doit rester la méthode la plus simple possible : un cosinus, rien d'autre.

Le score rendu est donc le cosinus brut, dans [−1, 1]. Il n'est pas comparable
en valeur absolue à `S_match`, et il n'a pas à l'être : seules les métriques de
classement sont comparées (section 21).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from matching_engine import embeddings


@dataclass
class B2Semantique:
    """Classe des offres pour un CV par cosinus d'embeddings.

    L'encodeur est **celui de l'hybride**, passé en argument : c'est ce qui
    garantit le même modèle et la même révision.
    """

    encodeur: "embeddings.Encodeur"
    nom: str = "B2 (sémantique, S_global seul)"

    def classer(
        self, texte_cv: str, offres: list[tuple[str, str]]
    ) -> list[tuple[str, float]]:
        """(identifiant, cosinus) des offres, du plus proche au plus lointain.

        Égalités départagées par l'identifiant, comme partout ailleurs, pour que
        deux exécutions soient identiques (section 7).
        """
        vecteur_cv = self.encodeur.encoder_un(texte_cv)
        scores = [
            (
                identifiant,
                float(
                    self.encodeur.cosinus(
                        vecteur_cv, self.encodeur.encoder_un(texte)
                    )
                ),
            )
            for identifiant, texte in offres
        ]
        return sorted(scores, key=lambda couple: (-couple[1], couple[0]))

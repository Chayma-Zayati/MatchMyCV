"""Les deux méthodes auxquelles l'hybride est comparé (section 20).

Elles sont ici, et non dans `matching_engine/`, pour une raison : ce ne sont pas
des composants du produit, mais des points de comparaison expérimentaux. Les y
mettre laisserait croire que l'application peut classer par TF-IDF.

En revanche, **B2 importe le moteur** plutôt que de recalculer un cosinus : la
section 20 la définit comme `S_global` seul, donc elle doit utiliser le même
modèle, la même révision et le même encodeur. Une seconde implémentation du
cosinus rendrait la comparaison fausse sans que rien ne le signale.
"""

from .lexical import B1Lexicale
from .semantic import B2Semantique

__all__ = ["B1Lexicale", "B2Semantique"]

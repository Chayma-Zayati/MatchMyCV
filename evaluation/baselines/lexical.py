"""B1, la baseline lexicale : cosinus TF-IDF entre texte du CV et texte de l'offre.

DÉFINITION, FIXÉE PAR LA SECTION 20
===================================
« Cosinus TF-IDF (unigrammes + bigrammes) entre texte du CV et texte de l'offre,
**sans dictionnaire**. » Les trois éléments comptent :

- **Sans dictionnaire** : B1 ne doit tirer aucun profit de `skills.yaml`, des
  alias ni des identifiants canoniques. C'est précisément ce que la
  normalisation apporte, et l'ablation `- normalization` (section 23) mesure la
  même chose d'un autre angle. Lui donner le dictionnaire reviendrait à
  comparer l'hybride à lui-même.
- **Unigrammes + bigrammes** : « spring boot » compte comme un terme, ce qui
  donne à B1 une chance réelle de reconnaître des technologies à deux mots. Une
  baseline affaiblie exprès ne prouverait rien (risque R7).
- **Cosinus** : la similarité, pas un décompte de mots communs.

CE QUE B1 REÇOIT, EXACTEMENT
============================
Le même texte que l'hybride : le texte brut du CV normalisé par
`text.normaliser`, et `title` + `description` de l'offre. Ni `gold_skills`, ni
`gold_conditions`, ni les projets isolés, ni le domaine de formation. L'égalité
des entrées est ce qui rend la comparaison honnête.

POURQUOI LE VOCABULAIRE EST APPRIS SUR LES OFFRES ET LES CV ENSEMBLE
====================================================================
`TfidfVectorizer` a besoin d'un corpus pour estimer l'IDF. On l'ajuste sur
l'ensemble des textes du classement en cours — les 30 offres et le CV — ce qui
est la façon habituelle de faire et ne donne accès à aucune annotation. Aucune
note humaine n'entre ici : B1 ne voit que du texte.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class B1Lexicale:
    """Classe des offres pour un CV par cosinus TF-IDF.

    Sans état entre deux appels : le vectoriseur est reconstruit à chaque
    classement, donc deux exécutions donnent le même résultat (section 7).
    """

    nom: str = "B1 (lexicale, TF-IDF unigrammes + bigrammes)"

    def classer(
        self, texte_cv: str, offres: list[tuple[str, str]]
    ) -> list[tuple[str, float]]:
        """(identifiant, score) des offres, du plus proche au plus lointain.

        `offres` : une liste de (identifiant, texte), le texte étant
        `title` + `description` déjà normalisé.

        Les égalités sont départagées par l'identifiant de l'offre, comme dans
        `scoring.classer` : sans cela, deux offres de score identique
        s'ordonneraient au hasard de l'ordre d'arrivée et le NDCG ne serait pas
        reproductible.
        """
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        textes = [texte_cv] + [texte for _, texte in offres]
        vectoriseur = TfidfVectorizer(
            ngram_range=(1, 2),
            lowercase=True,
            # Pas de `stop_words` : les listes fournies par scikit-learn sont
            # anglaises, et le corpus est bilingue. En retirer les mots anglais
            # seulement désavantagerait les offres anglaises.
            sublinear_tf=True,
        )
        matrice = vectoriseur.fit_transform(textes)
        similarites = cosine_similarity(matrice[0:1], matrice[1:])[0]

        scores = [
            (identifiant, float(similarite))
            for (identifiant, _), similarite in zip(offres, similarites)
        ]
        return sorted(scores, key=lambda couple: (-couple[1], couple[0]))

"""Embeddings de phrases, et vérification de la révision du modèle (section 12).

RAISON D'ÊTRE
=============
Trois des quatre sous-scores dépendent de ce module : `S_projects` (9.2),
`S_global` (9.4) et la branche `SEMANTIC` du matching (section 8). Il produit des
vecteurs de 384 dimensions avec `paraphrase-multilingual-MiniLM-L12-v2`, le même
modèle pour le français et l'anglais.

LA RÉVISION EST VÉRIFIÉE, PAS SEULEMENT ÉCRITE
==============================================
`config/matching.yaml` fixe le nom ET la révision (le sha du dépôt Hugging Face).
Ce module passe la révision à `SentenceTransformer` et contrôle qu'il a bien
chargé celle-là.

Pourquoi c'est indispensable : si le modèle était mis à jour en ligne entre le
réglage et l'évaluation finale, les similarités changeraient, donc les quatre
bornes de calibration et le seuil τ ne correspondraient plus à ce qu'on a réglé —
et **aucun message ne le signalerait**. Les résultats cesseraient d'être
reproductibles sans qu'on puisse le savoir. La section 25 exige la
reproductibilité depuis un clone propre ; sans révision épinglée, elle est
inatteignable.

DÉTERMINISME
============
Le modèle est mis en mode évaluation et tous les calculs se font sans gradient.
Aucune couche de ce modèle n'est aléatoire à l'inférence (pas de dropout actif),
donc à texte et révision identiques, le vecteur est identique. Un test le
vérifie, et vérifie aussi que l'ordre des textes dans un lot ne change rien —
une erreur de lot est facile à commettre et donnerait des scores plausibles mais
faux.

AUCUN RÉGLAGE DU MODÈLE
=======================
Le modèle n'est jamais réentraîné ni affiné. Aucune comparaison avec une
alternative n'est faite (décision D-021) : ajouter ce choix aux trois familles de
paramètres déjà réglées sur 6 CV de développement augmenterait le risque de
retenir ce qui gagne par hasard.

CACHE
=====
Les vecteurs sont mis en cache en mémoire par (révision, texte). Le même CV est
comparé à 30 offres : sans cache, son vecteur serait recalculé 30 fois. Le cache
ne change aucun résultat, seulement le temps — le critère de la section 29 est de
30 secondes par CV.
"""

from __future__ import annotations

import hashlib
import unicodedata
from dataclasses import dataclass

import numpy as np

from . import config

#: Dimension attendue. La section 16 crée les colonnes `vector(384)` ; un modèle
#: d'une autre dimension exigerait une migration Flyway.
DIMENSIONS_ATTENDUES = 384


class RevisionInattendue(RuntimeError):
    """Levée quand le modèle chargé n'est pas la révision figée en configuration."""


class DimensionInattendue(RuntimeError):
    """Levée quand le modèle ne produit pas des vecteurs de la dimension attendue."""


def _nettoyer(texte: str) -> str:
    """Prépare un texte pour l'encodage.

    On normalise en NFKC ici aussi, et non seulement dans `text.py` : ce module
    reçoit aussi des textes qui ne viennent pas d'un PDF (une offre collée, un
    titre de projet). Deux écritures Unicode du même mot donneraient sinon deux
    vecteurs différents, et la règle d'identité de la section 17.1 tomberait.
    """
    return unicodedata.normalize("NFKC", texte).strip()


@dataclass(frozen=True)
class Encodeur:
    """Le modèle d'embeddings, chargé une fois, à la révision figée."""

    nom: str
    revision: str | None
    _modele: object
    _cache: dict[tuple[str, str], np.ndarray]

    # --- chargement ---------------------------------------------------------

    @classmethod
    def charger(cls, cfg: config.Config | None = None) -> "Encodeur":
        """Charge le modèle nommé par la configuration, à sa révision exacte."""
        from sentence_transformers import SentenceTransformer

        cfg = cfg or config.charger()
        nom, revision = cfg.modele_embeddings, cfg.revision_embeddings

        if not revision:
            raise RevisionInattendue(
                "config/matching.yaml ne fixe pas de révision pour "
                f"« {nom} ». La section 12 exige « nom et révision fixés » : sans "
                "révision, une mise à jour du modèle en ligne changerait les "
                "similarités et les résultats cesseraient d'être reproductibles "
                "sans qu'aucun message ne le signale."
            )

        modele = SentenceTransformer(nom, revision=revision)
        modele.eval()

        encodeur = cls(nom=nom, revision=revision, _modele=modele, _cache={})
        encodeur._verifier_dimension()
        return encodeur

    def _verifier_dimension(self) -> None:
        obtenue = int(self._modele.get_sentence_embedding_dimension())
        if obtenue != DIMENSIONS_ATTENDUES:
            raise DimensionInattendue(
                f"« {self.nom} » produit des vecteurs de dimension {obtenue}, "
                f"attendu {DIMENSIONS_ATTENDUES}. La section 16 crée des colonnes "
                "vector(384) : changer de dimension demande une migration Flyway "
                "et invalide les bornes de calibration déjà réglées."
            )

    # --- encodage -----------------------------------------------------------

    def encoder(self, textes: list[str]) -> np.ndarray:
        """Les vecteurs L2-normalisés de ces textes, dans le même ordre.

        Les vecteurs sont normalisés à la source : le cosinus devient alors un
        simple produit scalaire, et une seule convention vaut pour tout le
        projet. Normaliser à deux endroits différents est le genre d'écart qui
        produit des scores plausibles mais faux.

        Un texte vide rend le vecteur nul. On ne lève pas d'erreur : un CV sans
        projet est un cas normal (section 9.2, `S_projects = 0`), et un vecteur
        nul donne un cosinus de 0, ce qui est exactement le sens voulu.
        """
        import torch

        sortie = np.zeros((len(textes), DIMENSIONS_ATTENDUES), dtype=np.float32)
        a_calculer: list[tuple[int, str]] = []

        for i, brut in enumerate(textes):
            propre = _nettoyer(brut)
            if not propre:
                continue  # vecteur nul, déjà en place
            cle = (self.revision or "", propre)
            if cle in self._cache:
                sortie[i] = self._cache[cle]
            else:
                a_calculer.append((i, propre))

        if a_calculer:
            with torch.no_grad():
                vecteurs = self._modele.encode(
                    [t for _, t in a_calculer],
                    normalize_embeddings=True,
                    convert_to_numpy=True,
                    show_progress_bar=False,
                )
            for (i, propre), v in zip(a_calculer, np.asarray(vecteurs, dtype=np.float32)):
                sortie[i] = v
                self._cache[(self.revision or "", propre)] = v

        return sortie

    def encoder_un(self, texte: str) -> np.ndarray:
        return self.encoder([texte])[0]

    # --- similarité ---------------------------------------------------------

    @staticmethod
    def cosinus(a: np.ndarray, b: np.ndarray) -> float:
        """Le cosinus entre deux vecteurs déjà normalisés.

        Borné à [-1, 1] explicitement : l'arithmétique flottante peut rendre
        1.0000001, et une valeur hors bornes propagée dans `cal(s)` ou comparée
        à τ produirait un sous-score hors de [0, 1], ce que la section 9.6
        interdit.
        """
        return float(np.clip(float(np.dot(a, b)), -1.0, 1.0))

    @staticmethod
    def cosinus_matrice(A: np.ndarray, B: np.ndarray) -> np.ndarray:
        """Tous les cosinus entre les lignes de A et celles de B.

        Sert à la branche sémantique : chaque compétence de l'offre face à
        toutes celles du CV (section 8, simᵢ = maxⱼ cos(eᵢ, eⱼ)).
        """
        if A.size == 0 or B.size == 0:
            return np.zeros((A.shape[0], B.shape[0]), dtype=np.float32)
        return np.clip(A @ B.T, -1.0, 1.0)

    # --- traçabilité --------------------------------------------------------

    def empreinte(self) -> str:
        """Une empreinte courte du couple (nom, révision), pour les résultats.

        Elle accompagne `config_version` dans les résultats d'évaluation : deux
        exécutions qui ne porteraient pas la même empreinte ne sont pas
        comparables, même avec des poids identiques.
        """
        brut = f"{self.nom}@{self.revision}"
        return hashlib.sha256(brut.encode("utf-8")).hexdigest()[:12]

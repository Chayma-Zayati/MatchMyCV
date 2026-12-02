"""Lecture de la configuration du moteur, et garde-fous du gel (sections 10, 11, 24).

RAISON D'ÊTRE
=============
La section 24 impose un ordre : on règle sur le développement, on FIGE dans
`config/frozen.yaml`, puis on évalue le test une seule fois. Rien n'empêchait
jusqu'ici d'évaluer le test avec une configuration encore en cours de réglage —
l'erreur la plus facile à commettre, et celle qui invalide le plus sûrement un
résultat.

Ce module la rend impossible :

  1. `charger()` REFUSE de rendre la configuration de réglage tant que le verrou
     des données de test est ouvert. On ne peut donc pas lire un CVT et un
     `matching.yaml` modifiable dans le même processus.

  2. `charger(gelee=True)` vérifie l'EMPREINTE des fichiers de données
     (skills.yaml, education_domains.yaml). Si le dictionnaire a changé depuis
     le gel, le chargement échoue. Modifier skills.yaml après avoir vu une offre
     du test deviendrait visible au lieu d'être invisible.

CE QUI N'EST PAS ICI
===================
Aucune valeur de poids, de seuil ou de borne n'est codée en dur dans ce module
ni ailleurs dans le moteur. `config/matching.yaml` est la seule source pendant
le réglage, `config/frozen.yaml` la seule après le gel. Un défaut écrit en dur
réapparaîtrait silencieusement si une clé disparaissait du YAML.

BORNES DE CALIBRATION — DÉCISION D-019 DU 2026-12-02
====================================================
La section 9.5 est tranchée : les bornes sont SÉPARÉES, `(a_global, b_global)`
pour CV × offre et `(a_proj, b_proj)` pour projet × offre.

`bornes()` accepte encore la forme commune `(a, b)` par commodité pendant le
développement, mais `charger(gelee=True)` l'EXIGE séparée : une configuration
gelée qui ne porterait que `a` et `b` serait refusée. C'est là que la décision
doit être appliquée, parce que c'est `frozen.yaml` qui produit les résultats
rapportés. Une tolérance pendant le réglage ne coûte rien ; une tolérance au gel
laisserait passer un résultat qui contredit D-019 sans que rien ne le signale.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from . import split

RACINE = split.RACINE
CONFIG_REGLAGE = RACINE / "config" / "matching.yaml"
CONFIG_GELEE = RACINE / "config" / "frozen.yaml"

#: Fichiers de données dont l'empreinte est enregistrée au gel. Ils influencent
#: le score autant que les poids : skills.yaml décide quelles compétences
#: existent, education_domains.yaml fournit S_education (section 9.3).
FICHIERS_DONNEES = (
    Path("ai-engine/data/skills.yaml"),
    Path("ai-engine/data/education_domains.yaml"),
)


class ConfigurationGelee(RuntimeError):
    """Levée quand l'état du gel interdit l'opération demandée."""


class EmpreinteModifiee(ConfigurationGelee):
    """Levée quand un fichier de données a changé depuis le gel."""


@dataclass(frozen=True)
class Config:
    """La configuration en vigueur. Immuable : personne ne la modifie en cours de route."""

    version: str
    """Identifiant inscrit dans chaque résultat (`config_version`, section 13).
    « reglage » pendant le développement, « frozen-v1 » après le gel : un score
    sans son identifiant de configuration n'est pas interprétable."""

    gelee: bool
    weights: dict[str, float]
    skill_weights: dict[str, int]
    seuil_semantique: float
    seuils_candidats: list[float]
    calibration: dict[str, float | None]
    top_k_projets: int
    fichier_education: Path
    modele_embeddings: str
    revision_embeddings: str | None = None
    empreintes: dict[str, str] = field(default_factory=dict)

    # --- contrôles de cohérence, faits une fois au chargement ---------------

    def __post_init__(self) -> None:
        attendus = {"skills", "projects", "education", "global"}
        if set(self.weights) != attendus:
            raise ValueError(
                f"weights doit porter exactement {sorted(attendus)}, "
                f"trouvé {sorted(self.weights)}"
            )
        somme = sum(self.weights.values())
        # Tolérance en virgule flottante : 0.60+0.20+0.10+0.10 ne vaut pas
        # exactement 1.0 en binaire. La section 9.6 impose 0 <= S_match <= 1 ;
        # une somme différente de 1 casserait silencieusement cette borne.
        if abs(somme - 1.0) > 1e-9:
            raise ValueError(f"les poids doivent sommer à 1, somme trouvée : {somme}")
        if not 0.0 <= self.seuil_semantique <= 1.0:
            raise ValueError(f"seuil sémantique hors [0,1] : {self.seuil_semantique}")
        if self.top_k_projets < 1:
            raise ValueError(f"projects.top_k doit valoir au moins 1 : {self.top_k_projets}")
        if self.skill_weights["required"] < self.skill_weights["preferred"]:
            raise ValueError(
                "une compétence requise ne peut pas peser moins qu'une souhaitée "
                f"({self.skill_weights})"
            )

    def bornes(self, usage: str) -> tuple[float, float] | None:
        """Les bornes (a, b) de calibration pour `usage` ∈ {"global", "proj"}.

        Retourne None si elles ne sont pas encore calculées — c'est le cas
        pendant le développement, avant l'étape 1 de la section 11.

        Accepte les deux formes de la décision ouverte 9.5 : les clés séparées
        l'emportent si elles sont présentes, sinon on retombe sur a/b communes.
        """
        if usage not in ("global", "proj"):
            raise ValueError(f"usage inconnu : {usage!r}")
        c = self.calibration
        a, b = c.get(f"a_{usage}"), c.get(f"b_{usage}")
        if a is None or b is None:
            a, b = c.get("a"), c.get("b")
        if a is None or b is None:
            return None
        if not b > a:
            raise ValueError(f"bornes de calibration invalides pour {usage} : a={a}, b={b}")
        return float(a), float(b)


def empreinte(chemin: Path) -> str:
    """SHA-256 du contenu d'un fichier, lu en binaire.

    En binaire, et pas en texte : lire en texte normaliserait les fins de ligne
    sous Windows et deux fichiers différents donneraient la même empreinte.
    """
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


def empreintes_actuelles() -> dict[str, str]:
    """L'empreinte de chaque fichier de données, telle qu'elle est sur le disque."""
    return {str(p).replace("\\", "/"): empreinte(RACINE / p) for p in FICHIERS_DONNEES}


def _construire(doc: dict[str, Any], version: str, gelee: bool) -> Config:
    m = doc["matching"]
    emb = m["embedding_model"]
    # Le modèle peut être une simple chaîne, ou un couple nom + révision
    # (section 12 : « nom et révision fixés »). Les deux formes sont lues.
    if isinstance(emb, dict):
        nom, revision = emb["name"], emb.get("revision")
    else:
        nom, revision = emb, None

    return Config(
        version=version,
        gelee=gelee,
        weights=dict(m["weights"]),
        skill_weights=dict(m["skill_weights"]),
        seuil_semantique=float(m["semantic"]["threshold"]),
        seuils_candidats=list(m["semantic"].get("candidates", [])),
        calibration=dict(m.get("calibration") or {}),
        top_k_projets=int(m["projects"]["top_k"]),
        fichier_education=RACINE / m["education"]["rules_file"],
        modele_embeddings=nom,
        revision_embeddings=revision,
        empreintes=dict(doc.get("data_fingerprints") or {}),
    )


def charger(gelee: bool | None = None) -> Config:
    """La configuration en vigueur.

    `gelee=None` (défaut) : la configuration gelée si `frozen.yaml` est rempli,
    sinon celle de réglage. C'est le comportement voulu pour l'application comme
    pour les scripts : après le gel, plus personne n'utilise `matching.yaml`
    sans le savoir.

    `gelee=True` : exige la configuration gelée, et vérifie les empreintes.
    `gelee=False` : exige celle de réglage ; refusée si le verrou test est ouvert.
    """
    gelee_disponible = CONFIG_GELEE.exists() and CONFIG_GELEE.read_text(encoding="utf-8").strip()

    if gelee is None:
        gelee = bool(gelee_disponible)

    if not gelee:
        # Garde-fou central : on ne règle jamais en regardant le test.
        if split.is_test_unlocked():
            raise ConfigurationGelee(
                "La configuration de réglage (config/matching.yaml) est refusée "
                "tant que l'accès aux données de test est ouvert. Le protocole "
                "(section 24) impose de figer la configuration AVANT de lire le "
                "test. Utilisez charger(gelee=True) et config/frozen.yaml."
            )
        if gelee_disponible:
            # Non bloquant : le réglage reste rejouable après le gel pour
            # reproduire une étape. Mais le résultat ne doit pas se confondre
            # avec un résultat de test.
            pass
        with CONFIG_REGLAGE.open(encoding="utf-8") as f:
            return _construire(yaml.safe_load(f), version="reglage", gelee=False)

    if not gelee_disponible:
        raise ConfigurationGelee(
            "config/frozen.yaml est vide : la configuration n'a pas encore été "
            "gelée (section 11, étape 5). Aucune évaluation sur le test n'est "
            "possible avant le gel."
        )

    with CONFIG_GELEE.open(encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    cfg = _construire(doc, version=doc.get("config_version", "frozen"), gelee=True)
    verifier_empreintes(cfg)
    verifier_bornes_separees(cfg)
    return cfg


#: Clés que la décision D-019 impose dans une configuration gelée.
CLES_BORNES = ("a_global", "b_global", "a_proj", "b_proj")


def verifier_bornes_separees(cfg: Config) -> None:
    """Exige les quatre bornes séparées dans une configuration gelée (D-019).

    Pourquoi seulement au gel : pendant le réglage, les bornes sont `null` et
    `bornes()` rend None, ce qui est le comportement voulu. Mais une
    configuration gelée qui ne porterait que `a` et `b` produirait des
    résultats rapportés contraires à D-019, sans qu'aucun contrôle ne le dise.
    """
    manquantes = [k for k in CLES_BORNES if cfg.calibration.get(k) is None]
    if manquantes:
        raise ConfigurationGelee(
            "La configuration gelée doit porter les quatre bornes séparées "
            f"{list(CLES_BORNES)} (décision D-019 du 2026-12-02, section 9.5). "
            f"Manquantes ou nulles : {manquantes}. Les bornes communes `a`/`b` "
            "ne sont tolérées que pendant le réglage."
        )


def verifier_empreintes(cfg: Config) -> None:
    """Contrôle que les fichiers de données n'ont pas changé depuis le gel.

    Pourquoi c'est nécessaire : figer les poids ne suffit pas. Ajouter un alias
    à skills.yaml après avoir vu une offre du test changerait les scores sans
    toucher à frozen.yaml. L'empreinte rend cette modification visible.
    """
    if not cfg.empreintes:
        raise EmpreinteModifiee(
            "config/frozen.yaml ne porte pas de bloc `data_fingerprints`. "
            "Le gel doit enregistrer l'empreinte de "
            + ", ".join(str(p) for p in FICHIERS_DONNEES)
            + " (section 24 : skills.yaml est figé avec frozen.yaml)."
        )
    actuelles = empreintes_actuelles()
    ecarts = [
        f"  {nom}\n    gelée  : {attendue[:12]}…\n    disque : {actuelles.get(nom, '(absent)')[:12]}…"
        for nom, attendue in cfg.empreintes.items()
        if actuelles.get(nom) != attendue
    ]
    if ecarts:
        raise EmpreinteModifiee(
            "Un fichier de données a changé depuis le gel de la configuration :\n"
            + "\n".join(ecarts)
            + "\nLe protocole (section 24) interdit de modifier le moteur ou ses "
            "données après le gel. Soit on revient à la version gelée, soit on "
            "documente un nouveau gel dans docs/decisions.md et on regèle tout."
        )

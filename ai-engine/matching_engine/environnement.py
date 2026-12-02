"""Empreinte de l'environnement d'exécution (section 25).

RAISON D'ÊTRE
=============
Les quatre bornes de calibration et le seuil τ sont réglés sur des similarités
mesurées dans UN environnement. Si l'évaluation finale tournait dans un autre —
autre système, autre version de torch, autre bibliothèque de calcul — les
similarités pourraient différer de quelques millièmes. Sur un classement où
beaucoup d'offres sont proches, quelques millièmes suffisent à inverser deux
rangs, donc à changer un NDCG@5.

La section 25 annonce déjà ces « écarts minimes en virgule flottante » d'une
machine à l'autre. Ce module fait la seule chose qui rende l'avertissement utile
dans la pratique : il enregistre l'environnement AVEC les résultats, de sorte
qu'un changement devienne **visible** au lieu de passer inaperçu.

CE QU'IL NE FAIT PAS
====================
Il n'empêche rien et ne refuse rien. Régler sur Windows et évaluer dans Docker
reste possible ; simplement, les deux exécutions ne porteront pas la même
empreinte et la comparaison sera signalée comme suspecte au lieu d'être
présentée comme valide.
"""

from __future__ import annotations

import hashlib
import platform
import sys

#: Paquets dont la version peut changer un embedding, donc un classement.
#: numpy et scipy n'encodent rien mais interviennent dans les similarités et les
#: métriques. Les versions des autres paquets ne changent aucun résultat.
PAQUETS_SENSIBLES = (
    "torch",
    "sentence-transformers",
    "transformers",
    "tokenizers",
    "numpy",
    "scipy",
    "scikit-learn",
)


def versions() -> dict[str, str]:
    import importlib.metadata as meta

    sortie: dict[str, str] = {}
    for nom in PAQUETS_SENSIBLES:
        try:
            sortie[nom] = meta.version(nom)
        except Exception:
            sortie[nom] = "(absent)"
    return sortie


def decrire(revision_modele: str | None = None) -> dict:
    """L'environnement d'exécution, sous une forme à écrire dans les résultats."""
    description = {
        "systeme": f"{platform.system()} {platform.release()}",
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "paquets": versions(),
        "revision_modele": revision_modele,
    }
    description["empreinte"] = _empreinte(description)
    return description


def _empreinte(description: dict) -> str:
    """Empreinte courte de ce qui peut changer un résultat.

    Le nom de la machine n'y entre PAS : deux machines identiques doivent
    produire la même empreinte, sinon elle alerterait sans raison à chaque
    changement de poste.
    """
    morceaux = [
        description["systeme"],
        description["machine"],
        description["python"],
        *(f"{k}={v}" for k, v in sorted(description["paquets"].items())),
        str(description["revision_modele"]),
    ]
    return hashlib.sha256("|".join(morceaux).encode("utf-8")).hexdigest()[:12]


def comparer(reference: dict, courant: dict | None = None) -> list[str]:
    """Les différences entre deux environnements, en clair.

    Retourne une liste vide si les deux empreintes concordent. Sert à comparer
    l'environnement du réglage, enregistré dans `frozen.yaml`, à celui de
    l'évaluation finale.
    """
    courant = courant or decrire(reference.get("revision_modele"))
    if reference.get("empreinte") == courant["empreinte"]:
        return []

    ecarts: list[str] = []
    for cle in ("systeme", "machine", "python", "revision_modele"):
        if reference.get(cle) != courant.get(cle):
            ecarts.append(f"{cle} : réglage « {reference.get(cle)} » "
                          f"vs exécution « {courant.get(cle)} »")
    ref_p, cur_p = reference.get("paquets") or {}, courant["paquets"]
    for nom in sorted(set(ref_p) | set(cur_p)):
        if ref_p.get(nom) != cur_p.get(nom):
            ecarts.append(f"{nom} : réglage {ref_p.get(nom)} vs exécution {cur_p.get(nom)}")
    if not ecarts:
        ecarts.append("empreintes différentes sans écart identifiable (cas inattendu)")
    return ecarts


def texte_d_avertissement(ecarts: list[str]) -> str:
    """Le message à faire figurer dans les résultats quand l'environnement diffère."""
    if not ecarts:
        return ""
    return (
        "ATTENTION — l'évaluation ne tourne pas dans l'environnement où la "
        "configuration a été réglée. Les quatre bornes de calibration et le seuil τ "
        "ont été ajustés sur des similarités mesurées ailleurs ; quelques millièmes "
        "d'écart suffisent à inverser deux rangs voisins, donc à changer un NDCG@5. "
        "Écarts constatés :\n  - " + "\n  - ".join(ecarts) + "\n"
        "Soit refaire l'évaluation dans l'environnement du réglage, soit mesurer et "
        "DÉCLARER l'écart sur quelques paires de développement avant de rapporter "
        "le moindre chiffre (section 25)."
    )

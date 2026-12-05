"""Télécharge le modèle d'embeddings À LA RÉVISION FIGÉE.

Appelé à la CONSTRUCTION de l'image Docker (`ai-engine/Dockerfile`), et
utilisable à la main pour préchauffer un cache local.

POURQUOI CE SCRIPT EXISTE
=========================
Le service démarre avec `HF_HUB_OFFLINE=1` : aucun téléchargement n'est
possible à l'exécution. C'est voulu, et pour une raison plus forte que la
disponibilité du réseau le jour de la soutenance — un téléchargement implicite
**contournerait le gel du moteur** (D-039). Résoudre la branche `main` du
dépôt de modèles pourrait rapporter une révision différente de celle évaluée,
et le score affiché ne serait plus celui du rapport, sans qu'aucun message ne
le signale.

La révision n'est écrite nulle part ici : elle est **lue dans
`config/frozen.yaml`**, qui est la source unique et dont l'empreinte est
vérifiée au chargement du moteur. Une valeur recopiée dans ce script pourrait
diverger de celle que le moteur exige, et cet écart-là ne se verrait pas.
"""

from __future__ import annotations

import pathlib
import sys

import yaml

RACINE = pathlib.Path(__file__).resolve().parents[2]


def revision_figee(racine: pathlib.Path = RACINE) -> tuple[str, str]:
    """(nom, révision) du modèle, d'après `config/frozen.yaml`."""
    chemin = racine / "config" / "frozen.yaml"
    contenu = chemin.read_text(encoding="utf-8")
    doc = yaml.safe_load(contenu)
    modele = doc["matching"]["embedding_model"]
    nom, revision = modele["name"], modele.get("revision")
    if not revision:
        raise SystemExit(
            f"{chemin} ne fixe aucune révision pour « {nom} ». La section 12 "
            "exige « nom et révision fixés » : sans révision, une mise à jour "
            "du modèle en ligne changerait les similarités et les résultats "
            "cesseraient d'être reproductibles."
        )
    return nom, revision


def main() -> int:
    nom, revision = revision_figee()
    from huggingface_hub import snapshot_download

    print(f"téléchargement de sentence-transformers/{nom} à la révision {revision}")
    chemin = snapshot_download(
        repo_id=f"sentence-transformers/{nom}", revision=revision
    )
    print(f"présent dans le cache : {chemin}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

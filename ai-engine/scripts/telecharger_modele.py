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

POURQUOI UNE LISTE BLANCHE DE FICHIERS
======================================
Le dépôt du modèle contient 28 fichiers : les poids `safetensors` que
`sentence-transformers` charge, mais aussi les mêmes poids convertis en ONNX,
OpenVINO, TensorFlow et Rust. Sans filtre, `snapshot_download` rapatrie tout,
et l'image pesait 8,35 Go dont 4,1 Go de variantes jamais utilisées.

Le filtre est une liste **blanche** et non une liste noire : si le dépôt
publiait demain un format de plus, une liste noire le laisserait entrer sans
qu'on s'en aperçoive. Chaque entrée est un fichier que `sentence-transformers`
ouvre réellement au chargement — si l'un manquait, le modèle **refuserait de
se charger**, ce qui est le bon comportement : un démarrage bruyant vaut mieux
qu'un modèle incomplet qui calculerait autre chose.

La révision étant figée, le contenu du dépôt ne peut pas changer sous nos
pieds : la liste reste valide aussi longtemps que `frozen.yaml` ne change pas.
"""

from __future__ import annotations

import pathlib
import sys

import yaml

RACINE = pathlib.Path(__file__).resolve().parents[2]

#: Les seuls fichiers que `sentence-transformers` ouvre pour ce modèle. Pas de
#: joker : un motif large ferait rentrer les variantes ONNX / OpenVINO /
#: TensorFlow / Rust, qui pèsent 4,1 Go et ne servent à rien ici.
FICHIERS_UTILES = (
    # L'architecture du modèle et les poids.
    "config.json",
    "model.safetensors",
    # Le montage sentence-transformers : la liste des modules, puis le pooling.
    "modules.json",
    "config_sentence_transformers.json",
    "sentence_bert_config.json",
    "1_Pooling/config.json",
    # Le tokenizer rapide. `tokenizer.json` suffit : le cache local du moteur
    # évalué ne contient pas `sentencepiece.bpe.model` et fonctionne.
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
)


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
    print(f"liste blanche : {len(FICHIERS_UTILES)} fichiers")
    chemin = snapshot_download(
        repo_id=f"sentence-transformers/{nom}",
        revision=revision,
        allow_patterns=list(FICHIERS_UTILES),
    )
    print(f"présent dans le cache : {chemin}")

    # Un fichier absent du dépôt serait ignoré en silence par `allow_patterns`,
    # et le modèle échouerait plus tard, au démarrage du service. Mieux vaut
    # que la CONSTRUCTION de l'image échoue, ici et tout de suite.
    manquants = [f for f in FICHIERS_UTILES if not (pathlib.Path(chemin) / f).exists()]
    if manquants:
        raise SystemExit(
            "fichiers attendus et non téléchargés : "
            + ", ".join(manquants)
            + f"\nLa liste blanche de ce script ne correspond plus au dépôt à la "
            f"révision {revision}."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

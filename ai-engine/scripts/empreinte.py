"""Empreinte du contenu de `ai-engine/`, pour détecter une image périmée.

POURQUOI CE FICHIER EXISTE
--------------------------
Le 2026-12-06, un test Java a échoué en nommant une compétence. La cause
n'était ni la jointure ni les données : le conteneur `ai` tournait depuis neuf
heures, donc sur l'image d'avant la modification. Même piège sur `ai-tests`,
dont les tests sont **intégrés à l'image** et non montés : reconstruire la
cible `ai` ne reconstruit pas `ai-tests`, et la suite a tourné sur 28 tests au
lieu de 33 sans le dire.

Le consigner ne suffit pas : le matin de la soutenance, personne ne pensera à
reconstruire les deux cibles. L'empreinte calculée ici est posée en étiquette
et en variable d'environnement sur les deux images, puis **comparée au début
des tests conteneurisés** (`ai-engine/tests/conftest.py` côté Python,
`ImageAiAJourTest` côté Java). Si elle diffère, les tests refusent de tourner.

CE QU'ELLE COUVRE, ET POURQUOI AINSI
------------------------------------
Tous les fichiers de `ai-engine/` que Git **connaît ou accepterait**
(`--cached --others --exclude-standard`), lus **sur le disque**. Les deux choix
comptent, et le second a été corrigé après l'avoir vu échouer :

  * non ignorés par Git — un fichier ignoré (cache `__pycache__`, sortie de
    script) ne doit pas faire basculer l'empreinte, sinon le garde-fou
    crierait au loup et on finirait par le désactiver ;
  * lus sur le disque, **indexés ou non** — c'est le cas NORMAL de l'oubli : on
    modifie un fichier, on ne le commite pas encore, et on relance les tests.
    Une empreinte prise sur le dernier commit (`git rev-parse HEAD:ai-engine`)
    ne verrait rien.

La première version ne retenait que les fichiers **indexés**, et le défaut s'est
montré tout seul : juste après le commit qui ajoutait ces fichiers, l'empreinte
a changé **sans qu'aucun contenu ne change**, et le garde-fou a déclaré périmées
des images parfaitement à jour. Un garde-fou qui se déclenche sur l'acte de
commiter est un garde-fou qu'on apprend à ignorer.

La portée est `ai-engine/` entier : le moteur gelé, l'enveloppe, les données,
les tests, les scripts et `requirements.txt`. Tout cela entre dans l'une des
deux images, donc tout cela doit la périmer.

Les chemins viennent de Git, donc en séparateurs `/` sur toutes les
plates-formes, et `.gitattributes` fige les fins de ligne en LF : l'empreinte
est la même sous Windows et dans le conteneur.

DEUX IMPRÉCISIONS ASSUMÉES, ET ELLES NE VONT PAS DANS LE MÊME SENS
------------------------------------------------------------------
1. La portée est **plus large que l'image** : ce fichier-ci, par exemple, n'est
   copié dans aucune image, et le modifier périmera pourtant les deux. C'est
   volontaire. Un faux positif coûte une reconstruction ; un faux négatif
   coûte une conclusion tirée d'un code qui n'a pas tourné. Les deux ne se
   valent pas.
2. La portée est **plus étroite que l'image** sur un point : `config/` est
   copié dans les images et n'entre pas dans l'empreinte. Ce n'est pas un trou,
   parce que ce cas est déjà couvert ailleurs, et plus durement : le moteur
   vérifie les SHA-256 de `frozen.yaml` et des fichiers de données au
   chargement, et **refuse de démarrer** si l'un a changé (D-039). Une
   divergence sur `config/` ne produit pas un résultat faux, elle produit un
   service qui ne démarre pas.
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
PORTEE = "ai-engine"

# Seize caractères hexadécimaux : assez pour qu'une collision ne soit pas un
# risque sérieux, assez court pour tenir dans un message d'erreur lisible et
# dans une étiquette d'image qu'on lit à l'œil.
LONGUEUR = 16


def fichiers_suivis(racine: Path = RACINE, portee: str = PORTEE) -> list[str]:
    """Les chemins que Git connaît ou accepterait sous `portee`, triés.

    `--cached` : les fichiers indexés. `--others --exclude-standard` : ceux qui
    sont présents mais pas encore indexés, SAUF ceux que `.gitignore` exclut.
    L'empreinte ne dépend donc pas de ce qui a été commité, mais de ce qui est
    là.
    """
    sortie = subprocess.run(
        [
            "git", "-C", str(racine), "ls-files", "-z",
            "--cached", "--others", "--exclude-standard",
            "--", portee,
        ],
        capture_output=True,
        check=True,
    ).stdout
    # `--cached` et `--others` peuvent nommer le meme chemin : dedupliquer,
    # sinon son contenu entrerait deux fois dans le condensat.
    return sorted({c.decode("utf-8") for c in sortie.split(b"\0") if c})


def empreinte(racine: Path = RACINE, portee: str = PORTEE) -> str:
    """SHA-256 des couples (chemin, contenu), tronqué à `LONGUEUR`.

    Le chemin entre dans l'empreinte en plus du contenu : sans lui, renommer
    un fichier sans le modifier ne changerait rien, alors que l'image, elle,
    changerait.
    """
    condensat = hashlib.sha256()
    for chemin in fichiers_suivis(racine, portee):
        fichier = racine / chemin
        # Un fichier supprimé mais encore dans l'index : l'empreinte doit
        # bouger, et le dire plutôt que de lever une exception obscure.
        octets = fichier.read_bytes() if fichier.is_file() else b"<absent>"
        condensat.update(chemin.encode("utf-8"))
        condensat.update(b"\0")
        condensat.update(hashlib.sha256(octets).digest())
    return condensat.hexdigest()[:LONGUEUR]


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--detail",
        action="store_true",
        help="liste les fichiers pris en compte, pour comprendre une différence",
    )
    arguments = analyseur.parse_args()

    if arguments.detail:
        fichiers = fichiers_suivis()
        for chemin in fichiers:
            print(chemin)
        print(f"--- {len(fichiers)} fichiers", file=sys.stderr)

    print(empreinte())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Construit les DEUX images et lance les tests dans `ai-tests`.

POURQUOI PASSER PAR UN LANCEUR
------------------------------
Parce que le piège du 2026-12-06 était un piège de procédure, pas de code :
reconstruire `ai` ne reconstruit pas `ai-tests`, dont les tests sont intégrés à
l'image. Un lanceur qui fait les deux, toujours, supprime l'occasion de
l'oublier — et il calcule l'empreinte de `ai-engine/` **une seule fois**, qu'il
passe à la construction (où elle est gravée) et à l'exécution (où
`conftest.py` la compare). Il ne peut donc pas y avoir deux valeurs.

    py -3 ai-engine/scripts/empreinte.py          # juste l'empreinte
    py -3 ai-engine/scripts/tests_image.py        # construire les deux, tester
    py -3 ai-engine/scripts/tests_image.py --sans-construire   # provoquer l'atteinte
    py -3 ai-engine/scripts/tests_image.py -- -k test_le_score # arguments pytest

`--sans-construire` existe pour VÉRIFIER le garde-fou : on modifie un fichier
de `ai-engine/`, on relance sans reconstruire, et les tests doivent refuser de
tourner. Un garde-fou qu'on n'a pas vu se déclencher n'est pas un garde-fou.

Pour la suite Java, qui parle au service `ai` et non à `ai-tests`, l'empreinte
se passe de la même façon : voir `docs/architecture/plan-backend.md`.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from empreinte import empreinte  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]

# Les images que Compose construit pour ce projet (`name: matchmycv` dans
# docker-compose.yml, et le nom du service).
IMAGES = ("matchmycv-ai", "matchmycv-ai-tests")
ETIQUETTE = "org.matchmycv.empreinte-ai-engine"

# Docker Desktop s'installe PAR UTILISATEUR sur cette machine : il est donc
# absent du `PATH` d'un shell déjà ouvert et du registre machine. On le cherche
# là où il est plutôt que d'exiger un shell neuf.
REPLIS = [
    Path(os.environ.get("LOCALAPPDATA", ""))
    / "Programs"
    / "DockerDesktop"
    / "resources"
    / "bin"
    / "docker.exe",
    Path("/usr/bin/docker"),
]


def docker() -> str:
    trouve = shutil.which("docker")
    if trouve:
        return trouve
    for repli in REPLIS:
        if repli.is_file():
            return str(repli)
    raise SystemExit("docker introuvable : Docker Desktop est-il démarré ?")


def etiquette_de(exe: str, image: str) -> str | None:
    """L'empreinte gravée sur une image, ou `None` si l'image n'existe pas."""
    resultat = subprocess.run(
        [exe, "image", "inspect", image, "--format", "{{index .Config.Labels " f'"{ETIQUETTE}"' "}}"],
        capture_output=True,
        text=True,
    )
    if resultat.returncode != 0:
        return None
    return resultat.stdout.strip()


def verifier_les_etiquettes(exe: str, courante: str) -> int:
    """LE CONTRÔLE DEPUIS L'HÔTE, et c'est le seul qui couvre tous les cas.

    `conftest.py` compare aussi les empreintes, mais il tourne DANS l'image :
    une image périmée embarque un garde-fou périmé. Mesuré, non supposé — le
    contrôle interne, lancé sur les images de la veille, les a laissées passer
    deux fois : d'abord parce qu'elles ne gravaient aucune empreinte, puis,
    le trou comblé, parce qu'elles ne contenaient pas encore le `conftest.py`
    qui l'aurait vu. Un garde-fou intégré à ce qu'il surveille ne peut pas
    détecter sa propre absence.

    Celui-ci lit l'étiquette depuis l'extérieur, donc il fonctionne même sur
    une image construite avant qu'il n'existe.
    """
    probleme = False
    for image in IMAGES:
        gravee = etiquette_de(exe, image)
        if gravee is None:
            print(f"  {image} : absente (sera construite)")
            continue
        if gravee == courante:
            print(f"  {image} : a jour ({gravee})")
            continue
        probleme = True
        print(
            f"  {image} : PERIMEE -- gravee {gravee or '(aucune etiquette)'}, "
            f"depot {courante}"
        )

    if probleme:
        print(
            "\nIMAGE PERIMEE. Les tests qui tourneraient la-dedans ne diraient rien "
            "du code actuel.\n"
            "Reconstruire les DEUX cibles -- les tests de `ai-tests` sont integres a "
            "l'image, pas montes :\n"
            "  py -3 ai-engine/scripts/tests_image.py\n",
            file=sys.stderr,
        )
        return 1
    return 0


def executer(commande: list[str], environnement: dict[str, str]) -> int:
    print("$ " + " ".join(commande), flush=True)
    return subprocess.run(commande, cwd=RACINE, env=environnement).returncode


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--sans-construire",
        action="store_true",
        help="ne reconstruit rien : sert à vérifier que le garde-fou se déclenche",
    )
    analyseur.add_argument(
        "arguments",
        nargs="*",
        help="arguments passés à pytest (après --)",
    )
    options = analyseur.parse_args()

    courante = empreinte()
    print(f"empreinte de ai-engine/ : {courante}")

    environnement = dict(os.environ)
    environnement["EMPREINTE_AI_ENGINE"] = courante

    exe = docker()

    if not options.sans_construire:
        # LES DEUX CIBLES, dans le même appel : c'est tout l'objet du lanceur.
        code = executer(
            [exe, "compose", "--profile", "tests", "build", "ai", "ai-tests"],
            environnement,
        )
        if code != 0:
            return code

    # Après la construction comme sans elle : construire puis vérifier, c'est
    # aussi contrôler que l'argument est bien arrivé jusqu'à l'étiquette.
    code = verifier_les_etiquettes(exe, courante)
    if code != 0:
        return code

    commande = [exe, "compose", "--profile", "tests", "run", "--rm", "ai-tests"]
    if options.arguments:
        commande += [
            "python",
            "-m",
            "pytest",
            "ai-engine/tests/",
            "-q",
            "-p",
            "no:cacheprovider",
            *options.arguments,
        ]

    return executer(commande, environnement)


if __name__ == "__main__":
    raise SystemExit(main())

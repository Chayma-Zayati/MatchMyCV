"""Garde-fou du découpage développement / test.

RAISON D'ÊTRE
=============
Le protocole de la section 24 interdit de regarder les données de test avant le
gel de la configuration. Jusqu'ici, cette interdiction ne reposait que sur la
discipline de l'étudiante. Ce module la fait reposer sur du code : tout accès à un
CV passe par ici, et un CV de test est REFUSÉ tant que le verrou n'est pas levé
explicitement.

Lever le verrou exige une RAISON ÉCRITE, et chaque accès est journalisé avec son
horodatage et le commit Git courant. Le journal devient une preuve vérifiable :
on peut montrer que les CV de test n'ont été lus qu'une seule fois, le jour de
l'évaluation finale.

CE QUE CE MODULE EMPÊCHE
========================
- régler τ, les poids ou les bornes de calibration sur le test (surapprentissage) ;
- enrichir skills.yaml depuis un CV de test (fuite du vocabulaire) ;
- regarder un score de test avant le gel, puis « ajuster un détail » ;
- l'oubli : un script écrit à la hâte qui boucle sur tous les CV du dossier.

USAGE
=====
    from matching_engine import split

    # développement : aucune précaution à prendre
    for cv in split.cv_ids("dev"):
        chemin = split.cv_path(cv)

    # test : refusé par défaut
    split.cv_path("CVT-01")            # -> TestDataLocked

    # évaluation finale, une seule fois, avec trace
    with split.unlock_test("évaluation finale après gel de frozen.yaml"):
        for cv in split.cv_ids("test"):
            chemin = split.cv_path(cv)
"""

from __future__ import annotations

import json
import os
import subprocess
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Literal

RACINE = Path(__file__).resolve().parents[2]
SPLIT_JSON = RACINE / "dataset" / "metadata" / "split.json"
CV_DEV = RACINE / "dataset" / "cvs" / "synthetic"
CV_TEST = RACINE / "dataset" / "cvs" / "test"
JOURNAL = RACINE / "evaluation" / "results" / "test_access_log.jsonl"

Decoupe = Literal["dev", "test"]

# Le verrou est fermé au démarrage de tout processus. Il ne s'ouvre que dans le
# bloc `with unlock_test(...)`, jamais par une variable d'environnement : une
# variable s'oublie allumée d'une session à l'autre, un bloc se referme seul.
_deverrouille = False
_raison: str | None = None


class TestDataLocked(RuntimeError):
    """Levée quand du code tente de lire une donnée de test sans déverrouillage."""


class UnknownCV(KeyError):
    """Levée quand un identifiant de CV n'appartient à aucun découpage."""


def _charger() -> dict:
    with SPLIT_JSON.open(encoding="utf-8") as f:
        return json.load(f)


def cv_ids(decoupe: Decoupe | None = None) -> list[str]:
    """Les identifiants de CV d'un découpage, ou de tous si `decoupe` est None."""
    doc = _charger()
    if decoupe is None:
        return [*doc["dev"], *doc["test"]]
    if decoupe not in ("dev", "test"):
        raise ValueError(f"découpage inconnu : {decoupe!r}")
    return list(doc[decoupe])


def split_of(cv_id: str) -> Decoupe:
    """À quel découpage appartient ce CV. Lève UnknownCV si l'identifiant est inconnu.

    Important : on ne devine JAMAIS le découpage d'après le nom du fichier. Un
    préfixe peut être mal écrit ; split.json fait foi, et il est figé.
    """
    doc = _charger()
    if cv_id in doc["dev"]:
        return "dev"
    if cv_id in doc["test"]:
        return "test"
    raise UnknownCV(
        f"{cv_id!r} n'est ni dans dev ni dans test de {SPLIT_JSON.name}. "
        "Un CV absent du découpage figé n'a rien à faire dans l'évaluation."
    )


def _commit_git() -> str:
    """Le commit courant, pour que le journal d'accès soit situable dans le temps."""
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=RACINE,
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        ).stdout.strip()
    except Exception:
        return "(inconnu)"


def _journaliser(evenement: str, details: dict) -> None:
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    ligne = {
        "horodatage": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "evenement": evenement,
        "commit": _commit_git(),
        "pid": os.getpid(),
        **details,
    }
    with JOURNAL.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


@contextmanager
def unlock_test(raison: str) -> Iterator[None]:
    """Ouvre l'accès aux données de test, le temps du bloc, avec une trace.

    La raison est obligatoire et non vide : elle figure dans le journal d'accès.
    Écrire « test » ou « debug » est techniquement accepté mais sera visible dans
    le journal, donc dans le rapport.
    """
    global _deverrouille, _raison
    if not raison or not raison.strip():
        raise ValueError(
            "unlock_test exige une raison écrite. Elle sera inscrite dans "
            "evaluation/results/test_access_log.jsonl."
        )
    precedent, precedente_raison = _deverrouille, _raison
    _deverrouille, _raison = True, raison.strip()
    _journaliser("ouverture", {"raison": _raison})
    try:
        yield
    finally:
        _deverrouille, _raison = precedent, precedente_raison
        _journaliser("fermeture", {"raison": raison.strip()})


def is_test_unlocked() -> bool:
    return _deverrouille


def assert_readable(cv_id: str) -> Decoupe:
    """Vérifie qu'on a le droit de lire ce CV. Retourne son découpage.

    C'est le point de passage obligé : tout accès à un CV l'appelle.
    """
    decoupe = split_of(cv_id)
    if decoupe == "test" and not _deverrouille:
        raise TestDataLocked(
            f"{cv_id} appartient au TEST. Le protocole (section 24) interdit de le "
            "lire avant le gel de frozen.yaml.\n"
            "Si c'est bien l'évaluation finale, encadre l'appel par :\n"
            '    with split.unlock_test("évaluation finale après gel"):\n'
            "        ...\n"
            "Chaque ouverture est journalisée dans "
            "evaluation/results/test_access_log.jsonl."
        )
    if decoupe == "test":
        _journaliser("lecture", {"cv": cv_id, "raison": _raison})
    return decoupe


def cv_path(cv_id: str) -> Path:
    """Le chemin du PDF d'un CV, après contrôle du découpage."""
    decoupe = assert_readable(cv_id)
    dossier = CV_DEV if decoupe == "dev" else CV_TEST
    chemin = dossier / f"{cv_id}.pdf"
    if not chemin.exists():
        raise FileNotFoundError(f"{chemin} est absent alors que {cv_id} figure dans split.json")
    return chemin

"""Génère `V4__dictionnaire_competences.sql` depuis `ai-engine/data/skills.yaml`.

POURQUOI UN GÉNÉRATEUR PLUTÔT QU'UN FICHIER ÉCRIT À LA MAIN
===========================================================
La section 15 exige que Spring Boot « vérifie qu'une compétence renvoyée par
FastAPI appartient au dictionnaire versionné avant de l'enregistrer », et le
plan du backend précise que la table `skills` est « alimentée depuis le
dictionnaire versionné, par une migration Flyway générée depuis `skills.yaml`
**en lecture seule** ».

Saisir 231 compétences à la main dans du SQL garantirait une divergence : il
suffirait d'une entrée oubliée pour que le moteur reconnaisse une compétence
que la base refuse, et l'erreur n'apparaîtrait que sur un CV particulier.

POURQUOI LE FICHIER SQL EST QUAND MÊME VERSIONNÉ
================================================
Flyway calcule une empreinte de chaque migration appliquée et refuse qu'elle
change ensuite. Le SQL doit donc être un fichier **commité et stable**, pas
produit au démarrage. Ce script le régénère, et
`ai-engine/tests/test_migrations.py` vérifie que le fichier commité correspond
toujours à `skills.yaml` — si l'un des deux bougeait sans l'autre, le test
échoue au lieu de laisser la base et le moteur se contredire.

En pratique il ne sera plus exécuté : `skills.yaml` est **figé** avec
`frozen.yaml` (D-039), son empreinte SHA-256 est vérifiée au chargement du
moteur, et le modifier ferait échouer le démarrage de l'application. Le script
existe pour que la provenance du SQL soit lisible, et reproductible si le
dictionnaire était un jour dégelé après le rapport.

    py database/scripts/generer_migration_skills.py            # écrit le fichier
    py database/scripts/generer_migration_skills.py --verifier  # compare seulement
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "ai-engine"))

from matching_engine import skills as mod_skills  # noqa: E402

DESTINATION = RACINE / "database" / "migrations" / "V4__dictionnaire_competences.sql"


def citer(valeur: str | None) -> str:
    """Un littéral SQL sûr, ou NULL.

    L'apostrophe est doublée, comme le veut SQL. Ce n'est pas théorique : le
    dictionnaire porte des libellés comme « C# » ou « KQL (Kusto Query
    Language) », et rien n'interdit qu'une entrée future contienne une
    apostrophe.
    """
    if valeur is None:
        return "NULL"
    return "'" + valeur.replace("'", "''") + "'"


def sql(dico: mod_skills.Dictionnaire, version: str) -> str:
    """Le contenu complet du fichier de migration."""
    entrees = sorted(dico.competences.values(), key=lambda c: c.id)

    lignes = [
        "-- " + "=" * 74,
        f"-- V4 — le dictionnaire de compétences, version {version}",
        "-- " + "=" * 74,
        "-- FICHIER GÉNÉRÉ. Ne pas modifier à la main.",
        "--",
        "--   py database/scripts/generer_migration_skills.py",
        "--",
        "-- Source unique : `ai-engine/data/skills.yaml`, figé avec `frozen.yaml`",
        "-- (D-039) et dont l'empreinte SHA-256 est vérifiée au chargement du",
        "-- moteur. `ai-engine/tests/test_migrations.py` compare ce fichier au",
        "-- dictionnaire et échoue s'ils divergent : la base ne peut donc pas",
        "-- reconnaître une compétence que le moteur ignore, ni l'inverse.",
        "--",
        "-- Ce que cette table NE contient PAS, et pourquoi :",
        "--   - les ALIAS. La normalisation (section 7.4) est le travail du",
        "--     moteur, qui ramène « Postgres » à `postgresql` AVANT d'appeler",
        "--     Spring Boot. La base ne stocke que des identifiants canoniques ;",
        "--     y mettre les alias inviterait à normaliser une seconde fois, donc",
        "--     à deux comportements possibles pour un même terme.",
        "--   - le marqueur `ambiguous`. Il gouverne la reconnaissance dans le",
        "--     texte (les entrées à une lettre, `c` / `r-lang` / `go`), pas la",
        "--     persistance.",
        "--   - les embeddings. Colonne `vector(384)` laissée NULL : voir V1.",
        "-- " + "=" * 74,
        "",
        f"-- {len(entrees)} compétences.",
        "INSERT INTO skills (skill_id, label, category, esco_uri) VALUES",
    ]

    valeurs = [
        f"    ({citer(c.id)}, {citer(c.label)}, {citer(c.category)}, {citer(c.esco_uri)})"
        for c in entrees
    ]
    lignes.append(",\n".join(valeurs))
    # Idempotent : rejouer la migration sur une base déjà peuplée ne doit pas
    # échouer, et une étiquette corrigée dans le dictionnaire doit se propager.
    lignes.extend(
        [
            "ON CONFLICT (skill_id) DO UPDATE SET",
            "    label    = EXCLUDED.label,",
            "    category = EXCLUDED.category,",
            "    esco_uri = EXCLUDED.esco_uri;",
            "",
        ]
    )
    return "\n".join(lignes)


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--verifier",
        action="store_true",
        help="ne rien écrire ; sortir en erreur si le fichier commité diverge",
    )
    options = analyseur.parse_args()

    dico = mod_skills.Dictionnaire.charger()
    version = getattr(dico, "version", None) or "inconnue"
    attendu = sql(dico, version)

    if options.verifier:
        if not DESTINATION.exists():
            print(f"ABSENT : {DESTINATION.relative_to(RACINE)}")
            return 1
        obtenu = DESTINATION.read_text(encoding="utf-8").replace("\r\n", "\n")
        if obtenu != attendu:
            print(
                f"DIVERGENCE : {DESTINATION.relative_to(RACINE)} ne correspond plus "
                "à skills.yaml. Régénérez-le."
            )
            return 1
        print(f"à jour : {len(dico.competences)} compétences")
        return 0

    DESTINATION.write_text(attendu, encoding="utf-8", newline="\n")
    print(
        f"écrit : {DESTINATION.relative_to(RACINE)} "
        f"({len(dico.competences)} compétences, dictionnaire v{version})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

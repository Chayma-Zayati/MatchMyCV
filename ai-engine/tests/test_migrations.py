"""Le schéma de la base ne doit pas dériver de ses sources.

POURQUOI CE FICHIER EXISTE
==========================
Trois vérités vivent ailleurs que dans le SQL, et le SQL en est une **copie** :

- les énumérations `offer_type`, `domain` et `origin` viennent de
  `dataset/schema/job.schema.json` ;
- la table `skills` vient de `ai-engine/data/skills.yaml`, figé avec
  `frozen.yaml` (D-039) ;
- les 9 tables, leurs colonnes et l'unicité `(cv, job, config)` viennent de la
  section 16.

Une copie qui dérive de son original ne lève aucune erreur : elle produit un
comportement différent. Une compétence reconnue par le moteur mais refusée par
la base n'apparaîtrait que sur un CV particulier, et un `domain` accepté par le
schéma mais refusé par la base ne se verrait qu'au chargement d'une offre.

CES TESTS NE DEMANDENT PAS DOCKER
=================================
Ils lisent les fichiers. L'application réelle des migrations a été vérifiée le
2026-12-05 sur `pgvector/pgvector:pg16` — 9 tables, 4 colonnes `vector(384)`,
3 index HNSW, 231 compétences, et les 10 contraintes contrôlées une par une en
leur soumettant des données qu'elles doivent refuser. Mais un test qui exige un
conteneur ne tourne pas dans la suite ordinaire, donc il finit par ne plus
tourner du tout.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "ai-engine"))

from matching_engine import skills as mod_skills  # noqa: E402

MIGRATIONS = RACINE / "database" / "migrations"
SCHEMA_OFFRE = RACINE / "dataset" / "schema" / "job.schema.json"

#: Les 9 tables de la section 16, plus `companies` (D-052) — et toujours
#: AUCUNE table `users`.
#:
#: §16 écrit « 9 tables, pas de table `users` ». La seconde moitié de cette
#: phrase est inchangée et le test l'affirme encore explicitement ; la première
#: est amendée par **D-052** du 2026-12-21, qui ajoute l'espace entreprise sur
#: demande explicite de l'étudiante (§0.3 exige une validation, et cette
#: demande en est une). La table ne s'appelle pas `users` et ce n'est pas une
#: ruse de nommage : le parcours candidate reste SANS compte (§18, D-014), seul
#: le parcours 4 de §17.1 — la publication — en demande un.
TABLES_ATTENDUES = {
    "cvs",
    "projects",
    "education",
    "skills",
    "cv_skills",
    "jobs",
    "job_skills",
    "match_results",
    "match_skill_results",
    "companies",
}


@pytest.fixture(scope="module")
def fichiers() -> dict[int, Path]:
    """Les migrations, indexées par numéro de version Flyway."""
    trouves: dict[int, Path] = {}
    for chemin in sorted(MIGRATIONS.glob("V*__*.sql")):
        correspondance = re.match(r"V(\d+)__", chemin.name)
        assert correspondance, f"nom non conforme à Flyway : {chemin.name}"
        version = int(correspondance.group(1))
        assert version not in trouves, (
            f"deux migrations portent la version {version} : "
            f"{trouves[version].name} et {chemin.name}. Flyway refuserait."
        )
        trouves[version] = chemin
    assert trouves, "aucune migration dans database/migrations/"
    return trouves


@pytest.fixture(scope="module")
def sql_complet(fichiers) -> str:
    return "\n".join(
        fichiers[v].read_text(encoding="utf-8") for v in sorted(fichiers)
    )


def _sans_commentaires(sql: str) -> str:
    """Le SQL privé de ses commentaires `--`.

    Indispensable : ces fichiers sont très commentés, et les commentaires citent
    exprès ce qui est interdit (`source_url`, par exemple) pour expliquer
    pourquoi. Un test qui chercherait la chaîne dans le fichier entier
    échouerait sur sa propre documentation — l'erreur a déjà été faite une fois
    sur `gold_skills` dans `test_api.py`.
    """
    return "\n".join(
        re.sub(r"--.*$", "", ligne) for ligne in sql.split("\n")
    )


# =============================================================================
# Forme des migrations
# =============================================================================


def test_les_versions_sont_contigues_et_commencent_a_un(fichiers):
    """Une version sautée n'est pas une erreur Flyway, mais un signe de fichier perdu."""
    assert sorted(fichiers) == list(range(1, len(fichiers) + 1)), sorted(fichiers)


def test_l_extension_vector_est_creee_avant_son_premier_usage(fichiers):
    """`vector(384)` n'existe pas sans l'extension : l'ordre n'est pas décoratif."""
    version_extension = min(
        v for v, c in fichiers.items()
        if "CREATE EXTENSION" in c.read_text(encoding="utf-8")
    )
    version_usage = min(
        v for v, c in fichiers.items()
        if "vector(384)" in _sans_commentaires(c.read_text(encoding="utf-8"))
    )
    assert version_extension < version_usage


# =============================================================================
# Les 9 tables de la section 16
# =============================================================================


def test_les_dix_tables_sont_creees_et_il_n_y_a_pas_de_table_users(sql_complet):
    creees = set(re.findall(r"CREATE TABLE (\w+)", _sans_commentaires(sql_complet)))
    assert creees == TABLES_ATTENDUES, {
        "manquantes": sorted(TABLES_ATTENDUES - creees),
        "en trop": sorted(creees - TABLES_ATTENDUES),
    }
    # Explicite, parce que la section 16 l'écrit explicitement : « 9 tables, pas
    # de table `users` ». Le MVP est local et sans authentification (§27).
    assert "users" not in creees


def test_l_unicite_cv_job_configuration_est_declaree(sql_complet):
    """Section 16 : « unicité (cv, job, config) ».

    Sans elle, deux exécutions du matching créeraient deux lignes pour la même
    paire et la même configuration, et `GET /api/matches/{id}` pourrait rendre
    l'une ou l'autre.
    """
    nu = _sans_commentaires(sql_complet)
    assert re.search(
        r"UNIQUE\s*\(\s*cv_id\s*,\s*job_id\s*,\s*config_version\s*\)", nu
    ), "l'unicité (cv, job, config) de la section 16 n'est pas déclarée"


def test_les_quatre_sous_scores_ont_chacun_leur_colonne(sql_complet):
    """Section 13 : les quatre sous-scores doivent être visibles.

    Quatre colonnes nommées, et non un JSONB : chacune se contraint séparément
    à [0,1], ce qu'un JSONB ne permettrait pas.
    """
    nu = _sans_commentaires(sql_complet)
    for nom in ("score_skills", "score_projects", "score_education", "score_global"):
        assert nom in nu, nom


def test_les_colonnes_vectorielles_restent_nullables(sql_complet):
    """pgvector est **prévu mais pas utilisé** dans le MVP (section 16).

    Déclarer `embedding` NOT NULL obligerait à calculer des vecteurs dont
    personne ne se sert, et ferait échouer toute insertion du MVP.
    """
    for ligne in _sans_commentaires(sql_complet).split("\n"):
        if "vector(384)" in ligne:
            assert "NOT NULL" not in ligne.upper(), ligne.strip()


def test_les_index_hnsw_utilisent_la_distance_cosinus(sql_complet):
    """Le moteur compare par cosinus (sections 9.2 et 9.4).

    Un index `vector_l2_ops` serait inutilisable par la requête qu'on écrirait
    en P1, et l'erreur ne se verrait qu'à ce moment-là.
    """
    index = re.findall(r"USING hnsw \(([^)]+)\)", _sans_commentaires(sql_complet))
    assert index, "aucun index HNSW : la section 16 en demande dès le départ"
    for declaration in index:
        assert "vector_cosine_ops" in declaration, declaration


# =============================================================================
# Ce que le schéma ne doit pas porter
# =============================================================================


def test_aucune_colonne_url_dans_aucune_table(sql_complet):
    """Écart assumé avec le tableau de la section 16, et règle de la section 28.

    `jobs.source_url` n'est pas créée : le champ existe dans le corpus pour la
    traçabilité, l'application n'en a aucun usage, et une colonne créée « au cas
    où » finit par être lue.

    Le contrôle porte sur les **noms de colonnes**, et non sur le texte brut du
    SQL. Chercher la sous-chaîne « uri » partout échouait sur la catégorie
    `'securite'` du dictionnaire — sec-**uri**-te. Une recherche de sous-chaîne
    sur du SQL trouve toujours un faux positif tôt ou tard.
    """
    nu = _sans_commentaires(sql_complet)
    colonnes: list[str] = []
    for bloc in re.findall(r"CREATE TABLE \w+ \((.*?)\n\);", nu, re.DOTALL):
        for ligne in bloc.split("\n"):
            ligne = ligne.strip()
            # On ne garde que les débuts de définition de colonne : une ligne
            # qui commence par un identifiant suivi d'un type.
            correspondance = re.match(r"^(\w+)\s+(?:big)?(?:serial|int|text|bool|double|timestamptz|jsonb|vector|integer)", ligne)
            if correspondance:
                colonnes.append(correspondance.group(1).lower())

    assert colonnes, "aucune colonne reconnue : l'analyse du SQL est à revoir"
    for nom in colonnes:
        # `esco_uri` est légitime : un identifiant ESCO stocké pour la
        # traçabilité du dictionnaire, que rien ne visite jamais.
        if nom == "esco_uri":
            continue
        assert "url" not in nom and "uri" not in nom, nom


def test_la_table_skills_ne_porte_pas_les_alias(sql_complet):
    """La normalisation est le travail du moteur (section 7.4).

    Stocker les alias en base inviterait à normaliser une seconde fois, donc à
    deux comportements possibles pour un même terme — exactement le « deux
    implémentations, deux scores » que la section 15 interdit.
    """
    nu = _sans_commentaires(sql_complet)
    debut = nu.index("CREATE TABLE skills")
    fin = nu.index("CREATE TABLE", debut + 1)
    declaration = nu[debut:fin]
    for interdit in ("alias", "aliases_cs", "ambiguous"):
        assert interdit not in declaration.lower(), interdit


# =============================================================================
# Les copies et leurs originaux
# =============================================================================


@pytest.mark.parametrize("champ", ["offer_type", "domain", "origin"])
def test_les_contraintes_check_reprennent_les_enumerations_du_schema(sql_complet, champ):
    """`dataset/schema/job.schema.json` est la source unique de ces listes.

    Si le schéma gagnait un domaine — la décision ouverte sur `xr`, par
    exemple — et que le SQL ne suivait pas, l'offre serait validée par le schéma
    puis refusée par la base.
    """
    schema = json.loads(SCHEMA_OFFRE.read_text(encoding="utf-8"))
    attendues = set(schema["properties"][champ]["enum"])

    nu = _sans_commentaires(sql_complet)
    correspondance = re.search(
        rf"CONSTRAINT jobs_{champ}_connu CHECK \(\s*{champ} IN \(([^)]+)\)",
        nu,
        re.DOTALL,
    )
    assert correspondance, f"aucune contrainte CHECK pour {champ}"
    dans_le_sql = set(re.findall(r"'([^']+)'", correspondance.group(1)))
    assert dans_le_sql == attendues, {
        "dans job.schema.json seulement": sorted(attendues - dans_le_sql),
        "dans le SQL seulement": sorted(dans_le_sql - attendues),
    }


def test_la_migration_du_dictionnaire_correspond_a_skills_yaml():
    """Le fichier commité doit correspondre à `skills.yaml`, toujours.

    On réutilise le générateur plutôt que de refaire son travail : deux
    implémentations du même SQL finiraient par diverger, et c'est précisément ce
    qu'on cherche à empêcher.
    """
    execution = subprocess.run(
        [sys.executable, "database/scripts/generer_migration_skills.py", "--verifier"],
        cwd=RACINE,
        capture_output=True,
        text=True,
    )
    assert execution.returncode == 0, (
        "V4__dictionnaire_competences.sql ne correspond plus à skills.yaml.\n"
        "Régénérez-le : py database/scripts/generer_migration_skills.py\n"
        + execution.stdout
        + execution.stderr
    )


def test_toutes_les_competences_du_dictionnaire_sont_dans_la_migration(sql_complet):
    """Contrôle croisé, indépendant du générateur.

    Si le générateur avait un défaut — un filtre involontaire, par exemple — le
    test précédent passerait quand même, puisqu'il compare le fichier à ce que
    le générateur produit. Celui-ci compare au DICTIONNAIRE.
    """
    dico = mod_skills.Dictionnaire.charger()
    dans_le_sql = set(re.findall(r"^\s*\('([^']+)',", sql_complet, re.MULTILINE))
    attendues = set(dico.competences)
    assert dans_le_sql == attendues, {
        "absentes de la migration": sorted(attendues - dans_le_sql),
        "inconnues du dictionnaire": sorted(dans_le_sql - attendues),
    }


def test_le_chargement_du_dictionnaire_est_rejouable(sql_complet):
    """La migration doit pouvoir se rejouer sans échouer.

    Flyway ne la rejouera pas d'elle-même, mais une base reconstruite à la main
    ou un `flyway repair` le peuvent. Un `INSERT` nu échouerait alors sur la
    clé primaire, et le message ne dirait pas pourquoi.
    """
    assert "ON CONFLICT (skill_id) DO UPDATE" in _sans_commentaires(sql_complet)

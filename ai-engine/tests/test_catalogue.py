"""Le catalogue de l'application et le corpus scientifique ne se mélangent pas.

POURQUOI CE TEST EXISTE
=======================
Parade du risque **R12** (« confusion corpus / catalogue »), vérifiée sur les
fichiers plutôt que confiée à la discipline.

Deux ensembles d'offres coexistent dans le dépôt, et ils n'ont pas le même
statut :

- `dataset/jobs/JOB-01` à `JOB-30` — le **corpus scientifique**,
  `origin: CORPUS`, annoté, porteur des `gold_skills`. Il sert **uniquement** à
  l'évaluation, qui est close (D-039).
- `database/seeds/jobs/JOB-101` et suivantes — le **catalogue de
  démonstration**, `origin: PUBLISHED`, non annoté, **7 offres**. C'est le seul
  que l'application charge.

Faire entrer une offre du corpus dans l'application serait grave de deux façons.
D'abord ses `gold_skills` deviendraient des données applicatives, alors que
§6.3 interdit de les transmettre au moteur. Ensuite une offre annotée affichée
dans la démonstration invite à comparer le score du moteur à la note humaine,
ce qui n'a aucun sens pour une seule paire et ne prouve rien.

Recopier une offre du corpus dans `seeds/` en changeant son `origin` en
`PUBLISHED` **contournerait** la règle au lieu de la respecter : c'est
précisément ce que le dernier test interdit, en comparant les contenus et pas
seulement les identifiants.
"""

from __future__ import annotations

import json
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
CORPUS = sorted((RACINE / "dataset" / "jobs").glob("JOB-*.json"))
CATALOGUE = sorted((RACINE / "database" / "seeds" / "jobs").glob("*.json"))


def _charger(chemins: list[Path]) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in chemins]


def test_le_catalogue_ne_contient_que_des_offres_publiees():
    """Une seule valeur d'`origin` est acceptable dans le catalogue."""
    assert CATALOGUE, "le catalogue de démonstration est vide"
    for offre in _charger(CATALOGUE):
        assert offre["origin"] == "PUBLISHED", (
            f"{offre['id']} porte origin={offre['origin']!r} dans le catalogue. "
            "Seules des offres PUBLISHED y sont admises (§6.2) : l'application "
            "ne doit jamais charger une offre du corpus."
        )


def test_les_identifiants_du_catalogue_commencent_a_101():
    """Le cloisonnement se lit dès l'identifiant (§5.1).

    Le corpus garde `JOB-01` à `JOB-30`, le catalogue part de `JOB-101`. Un
    identifiant à deux chiffres dans le catalogue signalerait une offre déplacée.
    """
    for offre in _charger(CATALOGUE):
        numero = int(offre["id"].split("-")[1])
        assert numero >= 101, (
            f"{offre['id']} : le catalogue commence à JOB-101 (§5.1). "
            "Un numéro inférieur appartient au corpus scientifique."
        )


def test_aucun_identifiant_n_est_partage_entre_corpus_et_catalogue():
    corpus = {o["id"] for o in _charger(CORPUS)}
    catalogue = {o["id"] for o in _charger(CATALOGUE)}
    assert len(corpus) == 30, f"corpus attendu à 30 offres, trouvé {len(corpus)}"
    assert not corpus & catalogue, sorted(corpus & catalogue)


def test_le_catalogue_ne_porte_ni_gold_skills_ni_source_url():
    """Ce que l'application ne doit jamais voir (§6.2, §6.3).

    `gold_skills` est une vérité terrain d'évaluation ; `source_url` n'existe
    que pour la traçabilité du corpus et l'application ne visite jamais d'URL.
    Les deux doivent être absents ou vides dans le catalogue, parce que le
    chargeur les ignorera — et qu'un champ ignoré finit toujours par être lu un
    jour par quelqu'un.
    """
    for offre in _charger(CATALOGUE):
        gold = offre.get("gold_skills") or {}
        presentes = (
            gold.get("required", []) + gold.get("preferred", [])
            if isinstance(gold, dict)
            else list(gold)
        )
        assert not presentes, f"{offre['id']} porte des gold_skills : {presentes}"
        assert not offre.get("source_url"), (
            f"{offre['id']} porte une source_url. L'application ne visite jamais "
            "d'URL (§6.2) et la colonne n'existe pas en base."
        )


def test_aucune_offre_du_corpus_n_a_ete_recopiee_sous_un_autre_identifiant():
    """Le contrôle qui compte : on compare les CONTENUS, pas les identifiants.

    Changer `JOB-07` en `JOB-108` avec `origin: PUBLISHED` passerait les quatre
    tests précédents. On compare donc les descriptions normalisées — une offre
    recopiée garderait son texte, qui est ce qui porte les compétences et donc
    le score.
    """
    def empreinte(offre: dict) -> str:
        return " ".join((offre["title"] + " " + offre["description"]).split()).lower()

    corpus = {empreinte(o): o["id"] for o in _charger(CORPUS)}
    for offre in _charger(CATALOGUE):
        origine = corpus.get(empreinte(offre))
        assert origine is None, (
            f"{offre['id']} du catalogue a le MÊME TEXTE que {origine} du corpus. "
            "Recopier une offre annotée dans le catalogue contourne la règle au "
            "lieu de la respecter (R12) : ses gold_skills deviendraient des "
            "données de l'application."
        )

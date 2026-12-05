"""L'évaluation complète : hybride, baselines, ablation, sensibilité.

    python -m evaluation.run --split dev     # répétition, autant de fois qu'on veut
    python -m evaluation.run --split test    # L'EXÉCUTION UNIQUE (section 24)

CE QUE CE SCRIPT PRODUIT
========================
- **Résultats principaux** : l'hybride avec la configuration **gelée** face à
  **B1** (TF-IDF) et **B2** (`S_global` seul), P@5, R@5 et NDCG@5 CV par CV, puis
  moyenne, médiane, écart moyen à chaque baseline, et nombre de CV
  gagnés / à égalité / perdus (section 21).
- **Ablation** (section 23) : `complet`, `- normalization`, `- S_global`,
  `- S_projects`, à partir de la configuration gelée, poids redistribués
  proportionnellement.
- **Analyse de sensibilité** (D-033) : les mêmes métriques avec les jeux de poids
  **A** et **C**. Elles ne servent **jamais** à choisir — ni les poids, ni le
  résultat à rapporter, ni une hypothèse. Elles répondent à une seule question,
  fixée avant de voir le test : la conclusion change-t-elle ?

L'ANTI-FUITE, ET POURQUOI IL EST STRUCTUREL
===========================================
- `--split test` exige `--raison` et ouvre `split.unlock_test`, qui **journalise**
  l'accès dans `evaluation/results/test_access_log.jsonl`. Il n'y a pas de façon
  discrète de lire un CV de test.
- `--split test` exige aussi la configuration **gelée** : `config.charger(gelee=True)`
  vérifie les empreintes SHA-256 des fichiers de données, donc une modification de
  `skills.yaml` après le gel fait échouer l'exécution au lieu de passer inaperçue.
- Le moteur ne reçoit jamais `gold_skills` ni `gold_conditions` (section 6.3) :
  seuls `title` et `description` sont lus.
- Les métriques viennent de `matching_engine.metrics`, le même module que le
  réglage : aucune formule n'est recopiée ici.

CE QUE CE SCRIPT NE FAIT PAS
============================
Il ne règle rien. Aucun hyperparamètre n'est choisi ici : τ, les bornes et les
poids sortent de `frozen.yaml`. Relancer ce script ne peut donc pas améliorer un
résultat, seulement le reproduire.
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "ai-engine"))
sys.path.insert(0, str(RACINE))

from matching_engine import (  # noqa: E402
    config,
    education,
    embeddings,
    environnement,
    metrics,
    scoring,
    sections,
    skills,
    split,
    text,
)

from evaluation import ablation, extraction  # noqa: E402
from evaluation.baselines import B1Lexicale, B2Semantique  # noqa: E402

OFFRES = sorted((RACINE / "dataset" / "jobs").glob("JOB-*.json"))
ANNOTATIONS = RACINE / "evaluation" / "annotations" / "relevance.csv"
RESULTATS = RACINE / "evaluation" / "results"

#: En dessous de cet écart, deux NDCG@5 sont déclarés égaux (voir `comparer`).
TOLERANCE_EGALITE = 1e-6

#: Les trois jeux de la section 11. La sensibilité (D-033) exécute les DEUX qui
#: ne sont pas en configuration — lequel l'est est déduit de `cfg.weights`, et
#: non écrit en dur : une étiquette « poids B (gelé) » apposée sur une
#: configuration qui contiendrait en réalité A serait un résultat faussement
#: libellé. C'est arrivé à la première exécution de ce script, le 2026-12-03,
#: avant que le jeu B ne soit inscrit dans `matching.yaml`.
JEUX = {
    "A": {"skills": 0.60, "projects": 0.20, "education": 0.10, "global": 0.10},
    "B": {"skills": 0.70, "projects": 0.15, "education": 0.05, "global": 0.10},
    "C": {"skills": 0.50, "projects": 0.25, "education": 0.10, "global": 0.15},
}


def jeu_en_configuration(poids: dict[str, float]) -> str | None:
    """Le nom du jeu (A, B ou C) qui correspond aux poids chargés, ou None.

    None signale des poids qui ne sont aucun des trois jeux de la section 11 :
    l'exécution continue, mais l'étiquette le dit, pour qu'aucun tableau ne
    puisse laisser croire qu'on a mesuré un jeu qu'on n'a pas mesuré.
    """
    for nom, reference in JEUX.items():
        if all(abs(poids[k] - v) < 1e-9 for k, v in reference.items()):
            return nom
    return None


# =============================================================================
# Chargement
# =============================================================================


@dataclasses.dataclass(frozen=True)
class Offre:
    id: str
    titre: str
    description: str
    domaine: str
    extraction: skills.ExtractionOffre

    @property
    def texte(self) -> str:
        return f"{self.titre}\n{self.description}"


@dataclasses.dataclass(frozen=True)
class Candidat:
    cv_id: str
    texte: str
    extraction: skills.ExtractionCV
    projets: list[str]
    domaines: list[str]
    notes: dict[str, float]

    @property
    def notes_de(self) -> dict[str, float]:
        return self.notes


def charger_offres(dico: skills.Dictionnaire) -> list[Offre]:
    """Les 30 offres du corpus. `title` + `description` et rien d'autre (§6.3).

    `exiger_minimum=False` : le seuil des 3 compétences s'applique à la
    publication et à l'analyse ponctuelle, pas au corpus figé (D-024, JOB-04).
    """
    sortie = []
    for chemin in OFFRES:
        o = json.loads(chemin.read_text(encoding="utf-8"))
        if o.get("origin") != "CORPUS":
            raise SystemExit(
                f"{chemin.name} n'est pas `origin: CORPUS` : l'évaluation ne lit "
                "que le corpus scientifique (§6.2, risque R12)."
            )
        titre = text.normaliser(o["title"])
        description = text.normaliser(o["description"])
        sortie.append(
            Offre(
                id=o["id"],
                titre=titre,
                description=description,
                domaine=o["domain"],
                extraction=skills.extraire_offre(
                    titre, description, dico, exiger_minimum=False
                ),
            )
        )
    return sortie


def charger_notes(decoupe: str) -> dict[str, dict[str, float]]:
    notes: dict[str, dict[str, float]] = defaultdict(dict)
    with ANNOTATIONS.open(encoding="utf-8-sig", newline="") as f:
        for ligne in csv.DictReader(f):
            if ligne["split"] != decoupe:
                continue
            notes[ligne["cv"]][ligne["job"]] = float(ligne["relevance"])
    return dict(notes)


def preparer_candidats(
    cfg: config.Config, decoupe: str, dico: skills.Dictionnaire
) -> list[Candidat]:
    """Les CV de la découpe dont le NDCG@5 est défini (D-022, D-029)."""
    notes = charger_notes(decoupe)
    retenus, ecartes = [], []
    for cv_id in split.cv_ids(decoupe):
        split.assert_readable(cv_id)
        notes_cv = notes.get(cv_id)
        if not notes_cv:
            ecartes.append((cv_id, "non annoté"))
            continue
        if not metrics.ndcg_est_defini(list(notes_cv.values())):
            ecartes.append((cv_id, "toutes ses notes sont nulles"))
            continue
        contenu = text.depuis_pdf(split.cv_path(cv_id))
        segmentation = sections.decouper(contenu)
        retenus.append(
            Candidat(
                cv_id=cv_id,
                texte=contenu,
                extraction=skills.extraire_cv(contenu, dico),
                projets=list(sections.projets(segmentation)),
                domaines=list(
                    education.domaines_de_formation(
                        segmentation.texte_de("formation"), cfg.fichier_education
                    )
                ),
                notes=notes_cv,
            )
        )
    print(f"  CV retenus ({len(retenus)}) : {', '.join(c.cv_id for c in retenus)}")
    for cv_id, raison in ecartes:
        print(f"  écarté — {cv_id} : {raison}")
    if not retenus:
        raise SystemExit("aucun CV annoté dans cette découpe.")
    return retenus


# =============================================================================
# Métriques d'une méthode
# =============================================================================


def mesurer(
    candidat: Candidat, classement: list[tuple[str, float]]
) -> dict[str, float | None]:
    """P@5, R@5 et NDCG@5 d'un classement, selon les règles de la section 21.

    `None` quand la métrique n'est pas définie : R@5 et P@5 pour un CV sans
    offre pertinente. On ne met PAS 0 — un 0 se confondrait avec un classement
    mauvais, et ferait baisser une moyenne pour une raison étrangère au moteur.
    """
    notes = [candidat.notes.get(oid, 0.0) for oid, _ in classement]
    pertinent = metrics.a_une_offre_pertinente(notes)
    return {
        "ndcg5": metrics.ndcg_at_k(notes),
        "p5": metrics.precision_at_k(notes) if pertinent else None,
        "r5": metrics.recall_at_k(notes) if pertinent else None,
        "plafond_r5": metrics.plafond_rappel(notes) if pertinent else None,
        "top5": [
            (oid, round(score, 4), candidat.notes.get(oid, 0.0))
            for oid, score in classement[:5]
        ],
    }


def agreger(par_cv: dict[str, dict]) -> dict:
    """Moyennes et médianes, chaque métrique sur son propre effectif (D-022).

    Un tableau qui mélangerait les effectifs serait faux : NDCG@5 porte sur tous
    les CV retenus, P@5 et R@5 seulement sur ceux qui ont une offre pertinente.
    """
    resume = {}
    for cle in ("ndcg5", "p5", "r5"):
        valeurs = [v[cle] for v in par_cv.values() if v[cle] is not None]
        resume[cle] = {
            "n": len(valeurs),
            "moyenne": round(statistics.fmean(valeurs), 4) if valeurs else None,
            "mediane": round(statistics.median(valeurs), 4) if valeurs else None,
            "min": round(min(valeurs), 4) if valeurs else None,
            "max": round(max(valeurs), 4) if valeurs else None,
        }
    return resume


def comparer(hybride: dict[str, dict], baseline: dict[str, dict]) -> dict:
    """L'hybride face à une baseline, CV par CV (section 21).

    Rend l'écart moyen de NDCG@5 et le décompte gagnés / égalité / perdus. Le
    décompte compte autant que la moyenne : trois CV très améliorés et neuf
    légèrement dégradés donnent une moyenne flatteuse et un décompte accablant.
    """
    ecarts, bilan = [], Counter()
    for cv_id, valeurs in hybride.items():
        ecart = valeurs["ndcg5"] - baseline[cv_id]["ndcg5"]
        ecarts.append(ecart)
        # Seuil relevé de 1e-9 à 1e-6 le 2026-12-03, après une mesure. Deux
        # méthodes peuvent produire le MÊME classement, donc des NDCG égaux au
        # bit près — mais pas toujours : l'encodeur met ses vecteurs en cache
        # par texte, et le contenu des lots passés à `encode` diffère d'une
        # méthode à l'autre, ce qui déplace les scores de 2 à 5·10⁻⁹. Un seuil
        # à 1e-9 comptait ce bruit comme une victoire. Toute différence de
        # NDCG@5 réelle vient d'une permutation de rangs et vaut au moins 1e-3,
        # donc 1e-6 sépare sans risque le signal du bruit.
        if ecart > TOLERANCE_EGALITE:
            bilan["gagnes"] += 1
        elif ecart < -TOLERANCE_EGALITE:
            bilan["perdus"] += 1
        else:
            bilan["egalite"] += 1
    return {
        "ecart_moyen_ndcg5": round(statistics.fmean(ecarts), 4),
        "ecart_median_ndcg5": round(statistics.median(ecarts), 4),
        "gagnes": bilan["gagnes"],
        "egalite": bilan["egalite"],
        "perdus": bilan["perdus"],
        "ecarts_par_cv": {cv: round(e, 4) for cv, e in zip(hybride, ecarts)},
    }


def wilcoxon(hybride: dict[str, dict], baseline: dict[str, dict]) -> dict | None:
    """Wilcoxon apparié, **indicatif seulement** (section 21).

    Avec 12 CV, même p < 0,05 ne prouve aucune supériorité générale : la
    puissance est trop faible et les paires ne sont pas indépendantes (offres
    partagées). On le calcule parce que la section 21 le prévoit, et on
    l'étiquette comme indicatif partout où il apparaît.
    """
    from scipy.stats import wilcoxon as test

    a = [v["ndcg5"] for v in hybride.values()]
    b = [baseline[cv]["ndcg5"] for cv in hybride]
    if all(abs(x - y) < 1e-12 for x, y in zip(a, b)):
        return None  # classements identiques : le test n'est pas défini
    resultat = test(a, b)
    return {
        "statistique": float(resultat.statistic),
        "p": float(resultat.pvalue),
        "lecture": "INDICATIF SEULEMENT — ne prouve pas une supériorité générale",
    }


# =============================================================================
# Exécution
# =============================================================================


def classer_hybride(
    moteur: scoring.Moteur, candidat: Candidat, offres: list[Offre]
) -> list[tuple[str, float]]:
    classement = moteur.classer(
        candidat.extraction,
        candidat.texte,
        [(o.id, o.extraction, o.texte, o.domaine) for o in offres],
        projets=candidat.projets,
        domaines_cv=candidat.domaines,
    )
    return [(oid, resultat.score) for oid, resultat in classement]


def executer(
    nom: str,
    classer,
    candidats: list[Candidat],
) -> dict:
    par_cv = {c.cv_id: mesurer(c, classer(c)) for c in candidats}
    return {"nom": nom, "par_cv": par_cv, "resume": agreger(par_cv)}


def afficher(titre: str, methodes: dict[str, dict], candidats: list[Candidat]) -> None:
    print()
    print(titre)
    print("=" * 72)
    largeur = max(16, 2 + max(len(n) for n in methodes))
    entete = "  " + "CV".ljust(9) + "".join(f"{n:>{largeur}}" for n in methodes)
    print("  NDCG@5")
    print(entete)
    print("  " + "-" * (len(entete) - 2))
    for candidat in candidats:
        ligne = "  " + candidat.cv_id.ljust(9)
        for donnees in methodes.values():
            ligne += f"{donnees['par_cv'][candidat.cv_id]['ndcg5']:>{largeur}.4f}"
        print(ligne)
    print("  " + "-" * (len(entete) - 2))
    for cle, libelle in (("moyenne", "moyenne"), ("mediane", "médiane")):
        print(
            "  "
            + libelle.ljust(9)
            + "".join(f"{d['resume']['ndcg5'][cle]:>{largeur}.4f}" for d in methodes.values())
        )
    print()
    print("  P@5 et R@5 (effectif propre, D-022)")
    for nom, donnees in methodes.items():
        p, r = donnees["resume"]["p5"], donnees["resume"]["r5"]
        print(
            f"    {nom:<14} P@5 {p['moyenne']} (n={p['n']})"
            f"    R@5 {r['moyenne']} (n={r['n']})"
        )


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parseur = argparse.ArgumentParser()
    parseur.add_argument("--split", choices=["dev", "test"], default="dev")
    parseur.add_argument(
        "--raison", default="",
        help="obligatoire avec --split test : journalisée dans le registre d'accès",
    )
    args = parseur.parse_args()

    if args.split == "test" and not args.raison.strip():
        raise SystemExit(
            "--split test exige --raison. L'accès aux CV de test est journalisé "
            "(section 24) : une exécution sans raison écrite ne serait pas "
            "traçable, et l'exécution est unique."
        )

    # La découpe `test` impose la configuration gelée, dont le chargement
    # vérifie les empreintes des fichiers de données (section 24).
    cfg = config.charger(gelee=(args.split == "test"))
    encodeur = embeddings.Encodeur.charger(cfg)
    dico = skills.Dictionnaire.charger()

    print(f"ÉVALUATION — découpe « {args.split} »")
    print("=" * 72)
    print(f"  configuration : {cfg.version} (gelée : {cfg.gelee})")
    print(f"  τ             : {cfg.seuil_semantique}")
    print(f"  poids         : {cfg.weights}")
    print(f"  bornes        : {cfg.calibration}")
    print(f"  modèle        : {encodeur.nom} @ {encodeur.revision}")
    if args.split == "dev":
        print()
        print("  RÉPÉTITION. Les résultats du développement ne sont pas ceux du")
        print("  rapport : ils servent à vérifier que la chaîne tourne.")
    print()

    offres = charger_offres(dico)
    print(f"  offres        : {len(offres)} (origin CORPUS)")

    contexte = (
        split.unlock_test(args.raison.strip())
        if args.split == "test"
        else _rien()
    )
    with contexte:
        candidats = preparer_candidats(cfg, args.split, dico)

        moteur = scoring.Moteur(cfg=cfg, encodeur=encodeur, dico=dico)
        b1, b2 = B1Lexicale(), B2Semantique(encodeur=encodeur)
        textes_offres = [(o.id, o.texte) for o in offres]

        principaux = {
            "hybride": executer(
                "hybride (gelé)", lambda c: classer_hybride(moteur, c, offres), candidats
            ),
            "B1": executer("B1 lexicale", lambda c: b1.classer(c.texte, textes_offres), candidats),
            "B2": executer("B2 sémantique", lambda c: b2.classer(c.texte, textes_offres), candidats),
        }
        afficher("RÉSULTATS PRINCIPAUX — hybride face aux baselines (§20, §21)",
                 principaux, candidats)

        print()
        print("  COMPARAISONS")
        comparaisons = {}
        for nom in ("B1", "B2"):
            comparaisons[nom] = comparer(
                principaux["hybride"]["par_cv"], principaux[nom]["par_cv"]
            )
            c = comparaisons[nom]
            print(
                f"    hybride - {nom} : écart moyen NDCG@5 {c['ecart_moyen_ndcg5']:+.4f}"
                f"  gagnés {c['gagnes']} / égalité {c['egalite']} / perdus {c['perdus']}"
            )
            test = wilcoxon(principaux["hybride"]["par_cv"], principaux[nom]["par_cv"])
            if test:
                print(f"      Wilcoxon p = {test['p']:.4f} — {test['lecture']}")
                comparaisons[nom]["wilcoxon"] = test

        # --- ablation (section 23) ------------------------------------------
        variantes = {}
        for nom, cfg_variante, sans_norm in ablation.variantes(cfg):
            m = ablation.moteur_de(cfg_variante, sans_norm, encodeur, dico)
            variantes[nom] = executer(
                nom, lambda c, m=m: classer_hybride(m, c, offres), candidats
            )
            variantes[nom]["poids"] = cfg_variante.weights
        afficher("ABLATION (§23) — à partir de la configuration gelée", variantes, candidats)

        # --- sensibilité aux poids (D-033) ----------------------------------
        en_config = jeu_en_configuration(cfg.weights)
        etiquette = (
            f"poids {en_config} (config)" if en_config else "poids hors A/B/C (config)"
        )
        sensibilite = {etiquette: principaux["hybride"]}
        for nom, poids in JEUX.items():
            if nom == en_config:
                continue
            m = scoring.Moteur(
                cfg=dataclasses.replace(
                    cfg, weights=dict(poids), version=f"{cfg.version}-sensibilite-{nom}"
                ),
                encodeur=encodeur,
                dico=dico,
            )
            sensibilite[f"poids {nom}"] = executer(
                f"poids {nom}", lambda c, m=m: classer_hybride(m, c, offres), candidats
            )
        afficher(
            "SENSIBILITÉ AUX POIDS (D-033) — NE SERT JAMAIS À CHOISIR",
            sensibilite,
            candidats,
        )
        print()
        print("  Question fixée avant de voir ces chiffres : la conclusion face à B1")
        print("  et B2 change-t-elle selon le jeu de poids ? Rien d'autre ne doit")
        print("  être tiré de ce tableau.")
        for nom, donnees in sensibilite.items():
            for baseline in ("B1", "B2"):
                c = comparer(donnees["par_cv"], principaux[baseline]["par_cv"])
                verdict = "dépasse" if c["ecart_moyen_ndcg5"] > 0 else "ne dépasse PAS"
                print(
                    f"    {nom:<24} {verdict} {baseline} "
                    f"({c['ecart_moyen_ndcg5']:+.4f}, "
                    f"{c['gagnes']}/{c['egalite']}/{c['perdus']})"
                )

        # --- extraction : P, R, F1 (section 22, QR3, H4) -------------------------
        # Mesurée dans la MÊME exécution que le classement, et DANS le bloc
        # `unlock_test` : section 24 n'autorise qu'un seul accès aux CV de test,
        # donc tout ce qui les lit doit tenir dans ce passage unique. Placer ce
        # bloc APRÈS le `with` l'a fait échouer sur TestDataLocked au premier
        # essai, le 2026-12-05 : le verrou a fonctionné, c'est le code appelant
        # qui était fautif.
        print()
        print("EXTRACTION DES COMPÉTENCES (§22) — QR3 et H4")
        print("=" * 72)
        extraction_offres = extraction.evaluer_offres(dico)
        extraction.afficher("OFFRES DU CORPUS", extraction_offres)
        print("    Rappel de §31 : le dictionnaire a été enrichi depuis ce corpus,")
        print("    donc ce F1 décrit un extracteur ajusté à ces offres.")
        extraction_cvs = extraction.evaluer_cvs(dico, [c.cv_id for c in candidats])
        if extraction_cvs.details:
            extraction.afficher("CV", extraction_cvs)
            ecart = extraction_cvs.extraction.f1 - extraction_cvs.bout_en_bout.f1
            print(f"    Écart extraction / bout en bout : {ecart:+.4f} — c'est la part")
            print("    des lacunes du DICTIONNAIRE, distinguée de celles de l'extracteur.")
        else:
            print()
            print("  CV : aucune vérité terrain d'extraction pour cette découpe.")
            print("  `cv_skills_gold.json` ne couvre que les CV de test (§22).")

    # --- écriture -----------------------------------------------------------
    RESULTATS.mkdir(parents=True, exist_ok=True)
    sortie = RESULTATS / f"evaluation_{args.split}.json"
    sortie.write_text(
        json.dumps(
            {
                "decoupe": args.split,
                "raison_acces": args.raison.strip() or None,
                "configuration": {
                    "version": cfg.version,
                    "gelee": cfg.gelee,
                    "tau": cfg.seuil_semantique,
                    "poids": cfg.weights,
                    "jeu_de_poids": jeu_en_configuration(cfg.weights),
                    "calibration": cfg.calibration,
                    "skill_weights": cfg.skill_weights,
                    "top_k_projets": cfg.top_k_projets,
                },
                "modele": {"nom": encodeur.nom, "revision": encodeur.revision},
                "environnement": environnement.decrire(encodeur.revision),
                "cv": [c.cv_id for c in candidats],
                "offres": [o.id for o in offres],
                "principaux": principaux,
                "comparaisons": comparaisons,
                "ablation": variantes,
                "extraction": {
                    "offres": extraction_offres.en_dict(),
                    "cv": extraction_cvs.en_dict() if extraction_cvs.details else None,
                },
                "sensibilite": sensibilite,
                "avertissement_sensibilite": (
                    "D-033 : les jeux A et C ne servent jamais à choisir — ni les "
                    "poids, ni le résultat à rapporter, ni une hypothèse."
                ),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    _ecrire_csv(args.split, principaux, variantes, sensibilite, candidats)
    print()
    print(f"  écrit : {sortie.relative_to(RACINE)}")
    return 0


def _ecrire_csv(decoupe, principaux, variantes, sensibilite, candidats) -> None:
    """Un CSV plat, une ligne par (méthode, CV) — pour les figures et le rapport."""
    chemin = RESULTATS / f"evaluation_{decoupe}.csv"
    with chemin.open("w", encoding="utf-8-sig", newline="") as f:
        ecrivain = csv.writer(f)
        ecrivain.writerow(["famille", "methode", "cv", "ndcg5", "p5", "r5", "plafond_r5"])
        for famille, methodes in (
            ("principal", principaux),
            ("ablation", variantes),
            ("sensibilite", sensibilite),
        ):
            for nom, donnees in methodes.items():
                for cv_id, v in donnees["par_cv"].items():
                    ecrivain.writerow(
                        [famille, nom, cv_id, v["ndcg5"], v["p5"], v["r5"], v["plafond_r5"]]
                    )
    print(f"  écrit : {chemin.relative_to(RACINE)}")


class _rien:
    """Contexte neutre, pour que la découpe `dev` n'ouvre aucun verrou."""

    def __enter__(self):
        return None

    def __exit__(self, *args):
        return False


if __name__ == "__main__":
    raise SystemExit(main())

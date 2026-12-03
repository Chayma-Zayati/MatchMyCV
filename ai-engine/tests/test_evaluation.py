"""Vérifie les baselines et l'ablation (sections 20, 23 et 26).

Ces tests sont dans `ai-engine/tests/` avec les autres pour qu'une seule commande
contrôle tout le code gelé. Ils importent `evaluation/`, qui n'est pas un package
installé : le chemin est ajouté comme le font les scripts.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "ai-engine"))
sys.path.insert(0, str(RACINE))

from evaluation import ablation  # noqa: E402
from evaluation.baselines import B1Lexicale, B2Semantique  # noqa: E402
from matching_engine import config, embeddings, scoring, skills  # noqa: E402


# =============================================================================
# B1 — lexicale
# =============================================================================


@pytest.fixture(scope="module")
def b1() -> B1Lexicale:
    return B1Lexicale()


def test_b1_classe_du_plus_proche_au_plus_lointain(b1: B1Lexicale):
    classement = b1.classer(
        "Développeur Java Spring Boot PostgreSQL",
        [
            ("JOB-A", "Stage Java Spring Boot et PostgreSQL"),
            ("JOB-B", "Stage design graphique et illustration"),
        ],
    )
    assert [oid for oid, _ in classement] == ["JOB-A", "JOB-B"]
    assert classement[0][1] > classement[1][1]


def test_b1_n_utilise_aucun_alias(b1: B1Lexicale):
    """LE TEST QUI DÉFINIT B1 (section 20 : « sans dictionnaire »).

    « Postgres » et « PostgreSQL » sont le même identifiant canonique pour
    l'hybride. B1 ne doit PAS les rapprocher, sinon elle bénéficie de la
    normalisation et la comparaison de la section 20 ne mesure plus rien.
    """
    classement = dict(
        b1.classer(
            "Je maîtrise Postgres",
            [("JOB-A", "Nous cherchons PostgreSQL"), ("JOB-B", "Nous cherchons Postgres")],
        )
    )
    assert classement["JOB-A"] == pytest.approx(0.0), (
        "B1 a rapproché Postgres de PostgreSQL : elle utilise une forme de "
        "normalisation, ce que la section 20 interdit."
    )
    assert classement["JOB-B"] > 0


def test_b1_tient_compte_des_bigrammes(b1: B1Lexicale):
    """Section 20 : unigrammes + bigrammes. « spring boot » doit compter comme
    un terme, sinon B1 est affaiblie exprès et la comparaison est truquée
    (risque R7)."""
    avec = dict(b1.classer("spring boot", [("A", "spring boot"), ("B", "boot spring")]))
    assert avec["A"] > avec["B"], "les bigrammes ne sont pas pris en compte"


def test_b1_est_deterministe(b1: B1Lexicale):
    offres = [("A", "Java Spring"), ("B", "Java Spring"), ("C", "Python Django")]
    premier = b1.classer("Java Spring", offres)
    assert premier == b1.classer("Java Spring", offres)
    # Égalité parfaite entre A et B : l'ordre doit venir de l'identifiant.
    assert [oid for oid, _ in premier][:2] == ["A", "B"]


# =============================================================================
# B2 — sémantique
# =============================================================================


@pytest.fixture(scope="module")
def encodeur():
    return embeddings.Encodeur.charger(config.charger(gelee=False))


def test_b2_utilise_le_meme_encodeur_que_l_hybride(encodeur):
    """Section 20 : B2 = `S_global` seul. Même modèle, même révision.

    Si B2 instanciait son propre encodeur, un changement de modèle dans
    `matching.yaml` ne s'appliquerait qu'à l'hybride et la comparaison
    deviendrait fausse sans que rien ne le signale.
    """
    b2 = B2Semantique(encodeur=encodeur)
    assert b2.encodeur is encodeur


def test_b2_ordonne_comme_le_cosinus(encodeur):
    b2 = B2Semantique(encodeur=encodeur)
    classement = b2.classer(
        "Étudiant en génie logiciel, Java et Spring Boot",
        [
            ("JOB-A", "Stage développement backend Java Spring Boot"),
            ("JOB-B", "Stage comptabilité et paie"),
        ],
    )
    assert [oid for oid, _ in classement] == ["JOB-A", "JOB-B"]


def test_b2_est_monotone_avec_la_calibration(encodeur):
    """Section 20 : « la calibration est monotone : même classement ».

    On le vérifie plutôt que de l'affirmer : si `calibrer` n'était pas
    croissante, appliquer ou non la calibration changerait le classement, et le
    choix de ne pas l'appliquer dans B2 cesserait d'être neutre.
    """
    cfg = config.charger(gelee=False)
    bornes = cfg.bornes("global")
    brut = [0.05, 0.1, 0.2, 0.3, 0.45, 0.6, 0.9]
    calibre = [scoring.calibrer(s, bornes) for s in brut]
    assert calibre == sorted(calibre), "la calibration n'est pas monotone"


# =============================================================================
# Ablation — redistribution des poids
# =============================================================================


def test_la_redistribution_somme_a_un():
    poids = {"skills": 0.70, "projects": 0.15, "education": 0.05, "global": 0.10}
    for retire in poids:
        nouveaux = ablation.redistribuer(poids, retire)
        assert nouveaux[retire] == 0.0
        assert sum(nouveaux.values()) == pytest.approx(1.0, abs=1e-12)


def test_la_redistribution_est_proportionnelle():
    """Section 23 : « le poids retiré est redistribué proportionnellement ».

    Les rapports entre les poids restants doivent être conservés — c'est ce que
    « proportionnellement » signifie, et c'est ce qui fait que la variante ne
    diffère du complet que par l'absence du composant.
    """
    poids = {"skills": 0.70, "projects": 0.15, "education": 0.05, "global": 0.10}
    sans_global = ablation.redistribuer(poids, "global")
    assert sans_global["skills"] / sans_global["projects"] == pytest.approx(
        poids["skills"] / poids["projects"]
    )
    assert sans_global["skills"] == pytest.approx(0.70 / 0.90)


def test_les_poids_redistribues_passent_le_controle_de_config():
    """`Config.__post_init__` exige une somme à 1 à 1e-9 près. Une dérive
    flottante ferait échouer l'ablation au milieu de l'exécution unique."""
    cfg = config.charger(gelee=False)
    for nom, variante, _ in ablation.variantes(cfg):
        assert sum(variante.weights.values()) == pytest.approx(1.0, abs=1e-9), nom


def test_retirer_un_composant_inexistant_leve():
    with pytest.raises(KeyError):
        ablation.redistribuer({"skills": 1.0}, "projects")


def test_les_quatre_variantes_de_la_section_23_sont_presentes():
    cfg = config.charger(gelee=False)
    noms = [nom for nom, _, _ in ablation.variantes(cfg)]
    assert noms == ["complet", "- normalization", "- S_global", "- S_projects"]


# =============================================================================
# Ablation — la variante « - normalization »
# =============================================================================


def test_la_frontiere_de_mot_est_conservee_sans_normalisation():
    """LE DÉFAUT QUE CE TEST PROTÈGE.

    Une comparaison par sous-chaîne nue reconnaîtrait « c » dans « accès »,
    « r » dans « serveur », « go » dans « algorithme ». Les étiquettes EXACT
    exploseraient, S_skills monterait, et l'ablation concluerait que la
    normalisation est inutile — l'inverse de la vérité.
    """
    verifier = ablation.MoteurSansNormalisation._apparait_tel_quel
    assert not verifier("c", "accès au serveur")
    assert not verifier("r", "serveur de production")
    assert not verifier("go", "algorithme de tri")
    assert verifier("c", "langages : c, python")
    assert verifier("java", "développeur java junior")


def test_le_cas_c_diese_tient_aussi_sans_normalisation():
    """Section 26 : `C` ≠ `C#` ≠ `C++`. La règle de frontière vient du
    dictionnaire, pas d'une seconde implémentation qui pourrait divergir."""
    verifier = ablation.MoteurSansNormalisation._apparait_tel_quel
    assert not verifier("c", "développeur c# confirmé")
    assert not verifier("c", "maîtrise de c++")
    assert verifier("c#", "développeur c# confirmé")


def test_un_terme_vide_n_apparait_jamais():
    assert not ablation.MoteurSansNormalisation._apparait_tel_quel("", "n'importe quoi")


def test_sans_normalisation_l_etiquette_alias_disparait():
    """`ALIAS` est l'étiquette que produit la normalisation : sans elle, elle ne
    peut plus apparaître. Si elle apparaissait, c'est que la variante n'a pas
    retiré ce qu'elle annonce retirer."""
    cfg = config.charger(gelee=False)
    dico = skills.Dictionnaire.charger()
    enc = embeddings.Encodeur.charger(cfg)
    moteur = ablation.MoteurSansNormalisation(cfg=cfg, encodeur=enc, dico=dico)

    texte_cv = "Compétences : Postgres, Java, Spring Boot"
    cv = skills.extraire_cv(texte_cv, dico)
    offre = skills.extraire_offre(
        "Stage backend",
        "Nous cherchons PostgreSQL, Java et Spring Boot.",
        dico,
        exiger_minimum=False,
    )
    resultat = moteur.apparier(cv, texte_cv, offre, "Stage backend PostgreSQL Java")
    assert all(r.label != scoring.ALIAS for r in resultat.skills)


def test_sans_normalisation_un_alias_n_est_plus_reconnu_gratuitement():
    """LE CŒUR DE LA VARIANTE.

    Première version de ce module : les compétences du CV restaient désignées
    par leur identifiant canonique dans la branche sémantique. Le libellé du CV
    et celui de l'offre étaient donc la MÊME chaîne dès que l'identifiant
    coïncidait, le cosinus valait 1,0, et chaque ALIAS redevenait un SEMANTIC à
    mᵢ = 1 : le score ne changeait pas et l'ablation concluait, à tort, que la
    normalisation n'apporte rien. Mesuré le 2026-12-03 : 43 ALIAS sur 46
    basculaient ainsi sans rien perdre.

    Ici, « Postgres » dans le CV et « PostgreSQL » dans l'offre ne doivent plus
    valoir mᵢ = 1.
    """
    cfg = config.charger(gelee=False)
    dico = skills.Dictionnaire.charger()
    enc = embeddings.Encodeur.charger(cfg)

    texte_cv = "Compétences : Postgres"
    cv = skills.extraire_cv(texte_cv, dico)
    offre = skills.extraire_offre(
        "Stage backend", "Nous cherchons PostgreSQL.", dico, exiger_minimum=False
    )

    complet = scoring.Moteur(cfg=cfg, encodeur=enc, dico=dico)
    sans = ablation.MoteurSansNormalisation(cfg=cfg, encodeur=enc, dico=dico)

    avec_norm = {r.job_skill: r for r in complet.apparier(cv, texte_cv, offre, "x").skills}
    sans_norm = {r.job_skill: r for r in sans.apparier(cv, texte_cv, offre, "x").skills}

    assert avec_norm["postgresql"].label == scoring.ALIAS
    assert avec_norm["postgresql"].m == 1.0
    assert sans_norm["postgresql"].m < 1.0, (
        "sans normalisation, « Postgres » vaut encore mᵢ = 1 pour « PostgreSQL » : "
        "l'identité canonique n'a pas été retirée des deux côtés."
    )


def test_sans_normalisation_les_autres_sous_scores_sont_inchanges():
    """Section 23 : seule la normalisation est retirée. Si `S_education` ou
    `S_global` changeaient, la variante mesurerait deux choses à la fois."""
    cfg = config.charger(gelee=False)
    dico = skills.Dictionnaire.charger()
    enc = embeddings.Encodeur.charger(cfg)

    texte_cv = "Compétences : Java, Docker"
    cv = skills.extraire_cv(texte_cv, dico)
    offre = skills.extraire_offre(
        "Stage backend", "Java et Docker requis.", dico, exiger_minimum=False
    )
    arguments = dict(
        projets=["Gestion de stock avec Java"],
        domaines_cv=["informatique"],
        domaine_offre="backend",
    )
    a = scoring.Moteur(cfg=cfg, encodeur=enc, dico=dico).apparier(
        cv, texte_cv, offre, "Stage backend Java Docker", **arguments
    )
    b = ablation.MoteurSansNormalisation(cfg=cfg, encodeur=enc, dico=dico).apparier(
        cv, texte_cv, offre, "Stage backend Java Docker", **arguments
    )
    for nom in ("projects", "education", "global"):
        assert a.subscores[nom] == pytest.approx(b.subscores[nom]), nom


# =============================================================================
# Décompte gagnés / égalité / perdus (D-035)
# =============================================================================


def test_le_bruit_flottant_entre_methodes_est_compte_comme_une_egalite():
    """D-035 : un écart de l'ordre de 1e-9 n'est pas une victoire.

    L'encodeur met ses vecteurs en cache par texte, et la composition des lots
    passés à `encode` diffère d'une méthode à l'autre : mesuré le 2026-12-03,
    cela déplace les scores de 2 à 5·10⁻⁹. Compter cela comme un CV gagné
    gonflerait le décompte de la section 21 avec du bruit.
    """
    from evaluation import run

    hybride = {"CV-A": {"ndcg5": 0.9}, "CV-B": {"ndcg5": 0.9 + 5e-9}}
    baseline = {"CV-A": {"ndcg5": 0.9}, "CV-B": {"ndcg5": 0.9}}
    bilan = run.comparer(hybride, baseline)
    assert (bilan["gagnes"], bilan["egalite"], bilan["perdus"]) == (0, 2, 0)


def test_une_vraie_permutation_de_rangs_reste_comptee():
    """Le seuil ne doit pas masquer une différence réelle.

    Une permutation de rangs change le NDCG@5 d'au moins 1e-3 ; la tolérance
    vaut 1e-6, donc trois ordres de grandeur en dessous.
    """
    from evaluation import run

    assert run.TOLERANCE_EGALITE <= 1e-6
    hybride = {"CV-A": {"ndcg5": 0.9010}, "CV-B": {"ndcg5": 0.8000}}
    baseline = {"CV-A": {"ndcg5": 0.9000}, "CV-B": {"ndcg5": 0.9000}}
    bilan = run.comparer(hybride, baseline)
    assert (bilan["gagnes"], bilan["egalite"], bilan["perdus"]) == (1, 0, 1)

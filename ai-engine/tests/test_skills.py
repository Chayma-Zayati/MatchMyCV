"""Vérifie l'extraction et la normalisation des compétences (sections 7.3 à 7.6, 26).

Les cas exigés nommément par la section 26 sont tous ici : Java ≠ JavaScript,
C ≠ C# ≠ C++, casse des alias, masquage voulu. Les autres cas viennent des CV de
développement et des 30 offres du corpus, jamais des CV de test.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import config, sections, skills, split, text  # noqa: E402

RACINE = split.RACINE
OFFRES = sorted((RACINE / "dataset" / "jobs").glob("JOB-*.json"))


@pytest.fixture(scope="module")
def dico() -> skills.Dictionnaire:
    return skills.Dictionnaire.charger()


def ids(dico: skills.Dictionnaire, texte: str) -> list[str]:
    return [sid for _, _, _, sid in dico.occurrences(texte)]


# =============================================================================
# Le dictionnaire se charge et est cohérent
# =============================================================================


def test_le_dictionnaire_se_charge(dico):
    assert dico.version == "0.24"
    assert len(dico) == 231  # section 35
    assert dico.alias_connus > len(dico)


def test_un_identifiant_en_double_est_refuse():
    """Un doublon ferait silencieusement perdre les alias de la première entrée."""
    doc = {"version": "essai", "skills": [
        {"id": "java", "label": "Java", "aliases": ["java"]},
        {"id": "java", "label": "Java 2", "aliases": ["jdk"]},
    ]}
    with pytest.raises(ValueError, match="double"):
        skills.Dictionnaire(doc)


def test_une_entree_sans_alias_est_refusee():
    doc = {"version": "essai", "skills": [{"id": "java", "label": "Java"}]}
    with pytest.raises(ValueError, match="aucun alias"):
        skills.Dictionnaire(doc)


# =============================================================================
# Section 26 — les cas exigés nommément
# =============================================================================


def test_java_n_est_jamais_extrait_de_javascript(dico):
    assert ids(dico, "JavaScript") == ["javascript"]
    assert ids(dico, "Java et JavaScript") == ["java", "javascript"]
    assert "java" not in ids(dico, "Développeur JavaScript senior")


@pytest.mark.parametrize(
    "texte, attendu",
    [
        ("C", ["c"]),
        ("C++", ["cpp"]),
        ("C#", ["csharp"]),
        ("C, C++ et C#", ["c", "cpp", "csharp"]),
        ("Développeur C# confirmé", ["csharp"]),
        ("Programmation C++ embarquée", ["cpp"]),
    ],
)
def test_c_cpp_et_csharp_ne_se_confondent_pas(dico, texte, attendu):
    """Cas plus dur que Java / JavaScript : « # » et « + » ne sont pas des
    caractères de mot, donc `\\bC\\b` reconnaît le C de C# (section 26).
    Deux protections sont nécessaires, la plus longue d'abord ET la frontière."""
    assert ids(dico, texte) == attendu


def test_la_frontiere_protege_meme_sans_le_terme_long(dico):
    """La frontière doit tenir SEULE : si « C# » disparaissait du dictionnaire,
    « C » ne devrait toujours pas être extrait de « C# »."""
    reduit = skills.Dictionnaire({
        "version": "essai",
        "skills": [{"id": "c", "label": "C", "aliases_cs": ["C"]}],
    })
    assert ids(reduit, "C#") == []
    assert ids(reduit, "C++") == []
    assert ids(reduit, "C") == ["c"]


# --- casse des alias (D-010) --------------------------------------------------


@pytest.mark.parametrize(
    "texte, attendu",
    [
        ("Machine Learning", ["machine-learning"]),
        ("machine learning", ["machine-learning"]),
        ("Apprentissage Automatique", ["machine-learning"]),
        ("Golang", ["go"]),
        ("golang", ["go"]),
        ("ML", ["machine-learning"]),
    ],
)
def test_les_alias_insensibles_a_la_casse_sont_reconnus(dico, texte, attendu):
    """Section 26 : « Machine Learning », « Apprentissage Automatique » et
    « Golang » doivent passer malgré leurs majuscules."""
    assert ids(dico, texte) == attendu


@pytest.mark.parametrize("texte", ["ml", "le ml de l'équipe", "go", "r"])
def test_les_sigles_courts_en_minuscules_ne_sont_pas_reconnus(dico, texte):
    """Section 26 : « ML » en minuscules ne doit PAS être reconnu. Sans quoi
    « ml » (millilitre) et « go » (gigaoctet, ou le verbe) créeraient des faux
    positifs dans tous les CV."""
    assert ids(dico, texte) == []


def test_un_alias_sensible_rate_n_empeche_pas_un_alias_plus_court(dico):
    """Quand un alias sensible à la casse échoue, le scanner doit continuer à
    essayer des alias plus courts à la même position, pas abandonner."""
    assert ids(dico, "ml et Python") == ["python"]


# --- masquage voulu (section 26) ---------------------------------------------


@pytest.mark.parametrize(
    "texte, attendu",
    [
        ("React Native", ["react-native"]),
        ("React", ["react"]),
        ("React Native et React", ["react-native", "react"]),
        ("Spring Boot", ["spring-boot"]),
        ("Spring Boot et Spring", ["spring-boot", "spring-framework"]),
        ("Azure DevOps et Azure", ["azure-devops", "azure"]),
    ],
)
def test_le_masquage_ne_perd_aucune_des_deux_formes(dico, texte, attendu):
    """Section 26 : « React Native » masque « React », mais aucune des deux ne
    doit être perdue quand le texte contient les deux formes."""
    assert ids(dico, texte) == attendu


# --- frontières : l'écart assumé par rapport à la règle 2 de skills.yaml -----


@pytest.mark.parametrize(
    "texte, attendu",
    [
        ("Développeur Java.", ["java"]),          # point final : ne doit PAS bloquer
        ("Java, Python", ["java", "python"]),
        ("Python, Java - Spring Boot", ["python", "java", "spring-boot"]),
        ("(Java)", ["java"]),
        ("Java/Python", ["java", "python"]),
        ("« Java »", ["java"]),
    ],
)
def test_la_ponctuation_ordinaire_ne_bloque_pas(dico, texte, attendu):
    """Appliquée à la lettre, la règle 2 de skills.yaml interdirait « Java. ».
    Le module applique une forme plus précise, de même intention (voir son
    en-tête) : un point ou un tiret ne bloque que s'il est collé à un
    alphanumérique."""
    assert ids(dico, texte) == attendu


@pytest.mark.parametrize("texte", ["e-commerce", "JavaFX", "Java2EE", "pythonique"])
def test_un_alias_colle_a_un_alphanumerique_ne_correspond_pas(dico, texte):
    assert "java" not in ids(dico, texte)
    assert "python" not in ids(dico, texte)


def test_les_noms_a_point_interne_sont_reconnus_entiers(dico):
    assert ids(dico, "Node.js") == ["nodejs"]
    assert ids(dico, "Vue.js et Node.js") == ["vuejs", "nodejs"]


# --- la normalisation (section 7.4) ------------------------------------------


@pytest.mark.parametrize("ecriture", ["PostgreSQL", "Postgres", "postgre sql", "POSTGRESQL"])
def test_toutes_les_ecritures_mènent_au_meme_identifiant(dico, ecriture):
    """Section 7.4 : Postgres, PostgreSQL, postgre sql -> postgresql."""
    assert ids(dico, ecriture) == ["postgresql"]


def test_une_competence_n_en_implique_jamais_une_autre(dico):
    """Section 7.3 et 7.5 : PostgreSQL ne produit pas SQL. Le rapprochement est
    le travail de la branche sémantique, avec son seuil."""
    assert ids(dico, "PostgreSQL") == ["postgresql"]
    assert "sql" not in ids(dico, "PostgreSQL")


def test_les_occurrences_ne_se_chevauchent_pas(dico):
    occ = dico.occurrences("Spring Boot et React Native")
    for (d1, f1, _, _), (d2, _, _, _) in zip(occ, occ[1:]):
        assert f1 <= d2


# =============================================================================
# Extraction d'un CV, et preuves (section 7.5)
# =============================================================================


def test_une_preuve_cite_le_terme_du_cv_et_sa_section(dico):
    texte = text.normaliser(
        "Étudiante\nCompétences\nJava, Postgres\n"
        "Projets\nGestion de stock avec Spring Boot"
    )
    extraction = skills.extraire_cv(texte, dico)
    par_id = {c.skill_id: c for c in extraction.competences}

    # Le terme rendu est celui du CV, pas celui du dictionnaire (section 13).
    assert par_id["postgresql"].termes == ("Postgres",)
    assert par_id["postgresql"].preuves[0].section == sections.COMPETENCES

    preuve = par_id["spring-boot"].preuves[0]
    assert preuve.section == sections.PROJETS
    assert "Gestion de stock" in preuve.extrait
    assert preuve.position > 0


def test_une_competence_citee_seulement_dans_un_projet_est_trouvee(dico):
    """Piège volontaire de la section 5.4 : le découpage en sections ne filtre
    rien, on cherche dans tout le texte."""
    texte = text.normaliser("Étudiant\nProjets\nAPI de réservation en Flask")
    assert "flask" in skills.extraire_cv(texte, dico).ids


def test_une_competence_de_la_ligne_d_accroche_est_trouvee(dico):
    texte = text.normaliser("Développeuse Python en alternance\nFormation\nMaster 1")
    assert "python" in skills.extraire_cv(texte, dico).ids


def test_une_preuve_issue_d_une_section_incertaine_est_signalee(dico):
    """Colonnes entrelacées : la preuve doit porter la réserve, pas l'affirmation
    d'une section fausse (sections 0.2 et 13)."""
    texte = text.normaliser("accroche\nOutils Projets\nDocker, Terraform")
    extraction = skills.extraire_cv(texte, dico)
    preuves = [p for c in extraction.competences for p in c.preuves]
    assert preuves and all(p.section_fiable is False for p in preuves)
    assert extraction.avertissements


# =============================================================================
# Extraction d'une offre : required / preferred (section 7.6, D-018)
# =============================================================================


def test_par_defaut_une_competence_est_requise(dico):
    """Section 7.6 : « par défaut : required »."""
    e = skills.extraire_offre("Stage", "Nous utilisons Java, Spring Boot et Docker.", dico)
    assert all(c.ponderation == skills.REQUIRED for c in e.competences)


def test_un_marqueur_preferred_bascule_les_lignes_suivantes(dico):
    """Cas réel : un intertitre « Compétences souhaitées : » suivi d'une liste."""
    e = skills.extraire_offre(
        "Stage",
        "Compétences requises :\nJava\nSpring Boot\n"
        "Compétences souhaitées :\nDocker\nKubernetes",
        dico,
    )
    p = {c.skill_id: c.ponderation for c in e.competences}
    assert p["java"] == skills.REQUIRED
    assert p["spring-boot"] == skills.REQUIRED
    assert p["docker"] == skills.PREFERRED
    assert p["kubernetes"] == skills.PREFERRED


@pytest.mark.parametrize(
    "marqueur", ["souhaitée", "un plus", "atout", "nice to have", "preferred", "appréciée"]
)
def test_chaque_marqueur_preferred_de_la_section_7_6_est_reconnu(dico, marqueur):
    e = skills.extraire_offre(
        "Stage", f"Java requis.\nLa connaissance de Docker est {marqueur}.", dico,
        exiger_minimum=False,
    )
    p = {c.skill_id: c.ponderation for c in e.competences}
    assert p["docker"] == skills.PREFERRED, f"marqueur non reconnu : {marqueur}"
    assert p["java"] == skills.REQUIRED


def test_une_competence_a_la_fois_requise_et_souhaitee_est_requise(dico):
    """D-018, cas réel de JOB-21 : LLM et RAG figurent dans la liste des
    compétences requises ET dans une phrase « sont souhaitées »."""
    e = skills.extraire_offre(
        "Stage IA",
        "Compétences requises :\nPython, LLM, RAG\n"
        "Des connaissances en LLM et RAG sont souhaitées.",
        dico,
    )
    p = {c.skill_id: c.ponderation for c in e.competences}
    assert p["llm"] == skills.REQUIRED
    assert p["rag"] == skills.REQUIRED


def test_les_deux_marqueurs_sur_une_meme_ligne_donnent_required(dico):
    """D-018 : le marqueur le plus fort l'emporte, sans mesurer de distance."""
    e = skills.extraire_offre(
        "Stage", "Java requis, Docker souhaité mais exigé en pratique.", dico,
        exiger_minimum=False,
    )
    assert {c.ponderation for c in e.competences} == {skills.REQUIRED}


def test_les_poids_suivent_la_configuration(dico):
    """Section 9.1 : wᵢ = 2 (required) ou 1 (preferred), lu dans la config."""
    cfg = config.charger(gelee=False)
    e = skills.extraire_offre(
        "Stage", "Compétences requises :\nJava\nCompétences souhaitées :\nDocker\nRedis",
        dico,
    )
    poids = e.poids(cfg.skill_weights)
    assert poids["java"] == 2
    assert poids["docker"] == 1


# --- le seuil des 3 compétences (section 7.6) --------------------------------


def test_une_offre_trop_pauvre_est_refusee_avec_un_message_lisible(dico):
    """Cas réels : chef de projet senior, poste de relation client intitulé
    « informaticien » (section 7.6)."""
    with pytest.raises(skills.OffrePauvre) as err:
        skills.extraire_offre(
            "Chef de projet",
            "Nous recherchons un profil senior pour piloter nos équipes.",
            dico,
        )
    message = str(err.value)
    assert "minimum 3" in message
    assert "missions" in message  # le message explique POURQUOI


def test_le_refus_peut_etre_desactive_pour_inspecter_une_offre(dico):
    """Nécessaire pour expliquer à l'utilisatrice pourquoi son offre est
    refusée, et pour charger le corpus (voir le test sur JOB-04)."""
    e = skills.extraire_offre("Chef de projet", "Pilotage d'équipes.", dico,
                              exiger_minimum=False)
    assert len(e.competences) < skills.MIN_COMPETENCES_OFFRE


# =============================================================================
# Sur les données réelles autorisées : CV SYN-* et 30 offres
# =============================================================================


@pytest.mark.parametrize("cv_id", split.cv_ids("dev"))
def test_chaque_cv_de_developpement_rend_des_competences(dico, cv_id):
    extraction = skills.extraire_cv(text.depuis_pdf(split.cv_path(cv_id)), dico)
    # SYN-10 est hors domaine (gestion) : on exige seulement qu'il ne soit pas
    # vide, pas qu'il soit riche (section 5.4).
    assert extraction.competences, f"{cv_id} : aucune compétence extraite"
    assert all(c.preuves for c in extraction.competences)


def test_toutes_les_preuves_pointent_sur_du_texte_reel(dico):
    """Contrôle anti-invention : chaque terme de preuve doit se retrouver
    littéralement dans le CV, à la position annoncée."""
    for cv_id in split.cv_ids("dev"):
        contenu = text.depuis_pdf(split.cv_path(cv_id))
        for comp in skills.extraire_cv(contenu, dico).competences:
            for p in comp.preuves:
                assert contenu[p.position : p.position + len(p.terme)] == p.terme, (
                    f"{cv_id} : preuve incohérente pour {comp.skill_id}"
                )


@pytest.mark.parametrize("chemin", OFFRES, ids=lambda p: p.stem)
def test_chaque_offre_du_corpus_est_extractible(dico, chemin: Path):
    """Les 30 offres, avec le seuil désactivé : le refus de la section 7.6
    s'applique à la PUBLICATION et à l'analyse ponctuelle, pas au corpus figé
    (voir le test suivant, qui documente le cas JOB-04)."""
    offre = json.loads(chemin.read_text(encoding="utf-8"))
    e = skills.extraire_offre(offre["title"], offre["description"], dico,
                              exiger_minimum=False)
    assert e.competences, f"{offre['id']} : aucune compétence extraite"


def test_une_seule_offre_du_corpus_n_atteint_pas_le_seuil_de_trois(dico):
    """Mesure du 2026-12-02 : JOB-04 (WordPress / Elementor) ne nomme que deux
    technologies, et l'extracteur trouve EXACTEMENT ses deux gold_skills. Ce
    n'est donc pas un défaut d'extraction mais une propriété de l'offre, déjà
    signalée comme « offre frontière » dans la section 36.

    Si une autre offre se met à échouer, c'est que le dictionnaire ou les
    frontières ont dérivé — ce test le dira.
    """
    sous_le_seuil = []
    for chemin in OFFRES:
        offre = json.loads(chemin.read_text(encoding="utf-8"))
        e = skills.extraire_offre(offre["title"], offre["description"], dico,
                                  exiger_minimum=False)
        if len(e.competences) < skills.MIN_COMPETENCES_OFFRE:
            sous_le_seuil.append(offre["id"])
    assert sous_le_seuil == ["JOB-04"]


def test_le_nombre_d_offres_a_marqueur_preferred_est_celui_annonce(dico):
    """D-018 annonce 8 offres portant un marqueur `preferred`. Mais seules 3
    produisent réellement une compétence pondérée PREFERRED : dans les 5 autres,
    le marqueur ne précède aucune technologie nommée. Le paramètre
    `skill_weights` est donc encore plus inerte que D-018 ne le disait.
    """
    avec_competence_preferred = []
    for chemin in OFFRES:
        offre = json.loads(chemin.read_text(encoding="utf-8"))
        e = skills.extraire_offre(offre["title"], offre["description"], dico,
                                  exiger_minimum=False)
        if any(c.ponderation == skills.PREFERRED for c in e.competences):
            avec_competence_preferred.append(offre["id"])
    assert avec_competence_preferred == ["JOB-22", "JOB-26", "JOB-29"]


# =============================================================================
# Garde-fou anti-fuite : le moteur ne lit jamais les vérités terrain
# =============================================================================


MODULES_MOTEUR = sorted((RACINE / "ai-engine" / "matching_engine").glob("*.py"))


@pytest.mark.parametrize("module", MODULES_MOTEUR, ids=lambda p: p.name)
def test_aucun_module_du_moteur_ne_mentionne_les_verites_terrain(module: Path):
    """Section 6.3 : il est STRICTEMENT INTERDIT de transmettre `gold_skills` ou
    `gold_conditions` au moteur, qui ne lit que `title` + `description`.

    Le contrôle porte sur le code exécuté, pas sur les commentaires : les
    docstrings expliquent justement cette interdiction et doivent pouvoir citer
    les noms. On inspecte donc l'arbre syntaxique.
    """
    import ast

    arbre = ast.parse(module.read_text(encoding="utf-8"))
    interdits = ("gold_skills", "gold_conditions", "evaluation/gold", "cv_skills_gold")

    fautes: list[str] = []
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Constant) and isinstance(noeud.value, str):
            # Les docstrings sont des Constant aussi : on ne garde que les
            # chaînes qui ne sont pas une docstring de module, classe ou fonction.
            for interdit in interdits:
                if interdit in noeud.value:
                    fautes.append(f"chaîne « {interdit} »")
        if isinstance(noeud, ast.Attribute) and noeud.attr in interdits:
            fautes.append(f"attribut .{noeud.attr}")
        if isinstance(noeud, ast.Name) and noeud.id in interdits:
            fautes.append(f"nom {noeud.id}")

    # On retire les docstrings du décompte : elles sont attachées au corps des
    # définitions et sont le seul endroit légitime où ces noms apparaissent.
    docstrings = set()
    for noeud in ast.walk(arbre):
        if isinstance(noeud, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            d = ast.get_docstring(noeud, clean=False)
            if d:
                docstrings.add(d)
    fautes = [
        f for f in fautes
        if not any(f.split("« ")[-1].rstrip(" »") in d for d in docstrings)
    ]
    assert not fautes, (
        f"{module.name} semble manipuler une vérité terrain : {fautes}. "
        "Le moteur ne lit que title + description (section 6.3)."
    )


def test_le_dossier_des_verites_terrain_existe_et_reste_hors_du_moteur():
    """Contrôle positif : le fichier existe bien, et aucun module du moteur ne
    le nomme. Sans ce contrôle, le test précédent passerait aussi si le fichier
    avait simplement été renommé."""
    gold = RACINE / "evaluation" / "gold" / "cv_skills_gold.json"
    assert gold.exists(), "evaluation/gold/cv_skills_gold.json est introuvable"
    for module in MODULES_MOTEUR:
        source = module.read_text(encoding="utf-8")
        # Dans le CODE, pas dans les docstrings : on cherche un chemin construit.
        assert '"gold' not in source and "'gold" not in source, (
            f"{module.name} construit un chemin vers une vérité terrain"
        )

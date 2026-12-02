"""Vérifie le découpage en sections (section 7.2) et l'honnêteté de ses réserves.

Les cas de deux colonnes ne sont pas imaginés : ils reproduisent exactement ce
que pdfplumber rend sur SYN-07 et SYN-09 (piège volontaire, section 5.4).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import sections, split, text  # noqa: E402


# --- cas simple ---------------------------------------------------------------


def test_un_cv_sur_une_colonne_se_decoupe_proprement():
    seg = sections.decouper(
        "Étudiante en Master 1\n"
        "Compétences\nJava, Spring Boot\n"
        "Projets\nGestion de stock\n"
        "Formation\nMaster 1 Génie logiciel"
    )
    assert [s.canoniques for s in seg.sections] == [
        (sections.ENTETE,), (sections.COMPETENCES,), (sections.PROJETS,), (sections.FORMATION,)
    ]
    assert seg.est_fiable
    assert seg.texte_de(sections.COMPETENCES) == "Java, Spring Boot"


def test_l_entete_recueille_ce_qui_precede_le_premier_titre():
    """L'accroche porte le domaine de formation, donc sert à S_education (9.3)."""
    seg = sections.decouper("Élève ingénieur, génie logiciel\nCompétences\nDocker")
    assert seg.texte_de(sections.ENTETE) == "Élève ingénieur, génie logiciel"


# --- variantes de titres réellement observées --------------------------------


@pytest.mark.parametrize(
    "titre, attendu",
    [
        # français, vus dans les CV de développement
        ("Compétences", sections.COMPETENCES),
        ("Compétences techniques", sections.COMPETENCES),
        ("Savoir-faire", sections.COMPETENCES),
        ("Outils", sections.COMPETENCES),
        ("Projets", sections.PROJETS),
        ("Projets académiques", sections.PROJETS),
        ("Réalisations", sections.PROJETS),
        ("Formation", sections.FORMATION),
        ("Parcours", sections.FORMATION),
        ("Expérience", sections.EXPERIENCE),
        ("Langues", sections.LANGUES),
        ("Divers", sections.DIVERS),
        ("Certifications", sections.DIVERS),
        ("Compétitions", sections.DIVERS),
        # anglais, section 7.2
        ("Skills", sections.COMPETENCES),
        ("Tools", sections.COMPETENCES),
        ("Projects", sections.PROJETS),
        ("Education", sections.FORMATION),
        ("Experience", sections.EXPERIENCE),
        ("Languages", sections.LANGUES),
    ],
)
def test_les_variantes_de_titres_sont_reconnues(titre: str, attendu: str):
    seg = sections.decouper(f"accroche\n{titre}\ncontenu")
    assert seg.sections[-1].canoniques == (attendu,)
    assert seg.sections[-1].titre_brut == titre


def test_le_titre_brut_est_conserve_pour_l_affichage():
    """La preuve affichée doit citer le CV, pas notre vocabulaire interne (13)."""
    seg = sections.decouper("accroche\nSavoir-faire\nReactJS")
    assert seg.sections[-1].titre_brut == "Savoir-faire"


def test_un_titre_avec_deux_points_est_reconnu():
    seg = sections.decouper("accroche\nCompétences :\nJava")
    assert seg.sections[-1].canoniques == (sections.COMPETENCES,)


def test_les_accents_ne_changent_pas_la_reconnaissance():
    for ecriture in ("Expérience", "Experience", "EXPÉRIENCE", "expérience"):
        seg = sections.decouper(f"accroche\n{ecriture}\ncontenu")
        assert seg.sections[-1].canoniques == (sections.EXPERIENCE,)


# --- ce qui ne doit PAS être pris pour un titre -------------------------------

def test_une_ligne_longue_n_est_pas_un_titre():
    """« Compétences acquises lors de mon stage de fin d'études chez X » est du
    contenu, pas un titre."""
    ligne = "Compétences acquises lors de mon stage de fin d'études chez un opérateur"
    seg = sections.decouper(f"Compétences\n{ligne}")
    assert len(seg.sections) == 1
    assert ligne in seg.texte_de(sections.COMPETENCES)


def test_un_mot_de_titre_en_milieu_de_phrase_est_ignore():
    seg = sections.decouper("Compétences\nAnimation de projets et formation des équipes")
    assert len(seg.sections) == 1


def test_un_nom_commun_apres_un_determinant_n_est_pas_detache():
    """Garde-fou de `_AVANT_INTERDIT` : « a suivi une formation » ne doit pas
    ouvrir une section Formation au milieu d'un paragraphe."""
    for phrase in ("Le candidat a suivi une Formation", "Responsable du Parcours"):
        seg = sections.decouper(f"Expérience\n{phrase}")
        assert len(seg.sections) == 1, f"coupure abusive sur : {phrase}"


def test_un_titre_en_minuscule_colle_n_est_pas_detache():
    """La majuscule est une des trois conditions de `_titre_colle_en_fin`."""
    seg = sections.decouper("Expérience\nSuivi des indicateurs et formation")
    assert len(seg.sections) == 1


# --- deux colonnes : les cas réels de SYN-07 et SYN-09 ------------------------


def test_deux_titres_fusionnes_donnent_une_section_mixte():
    """Cas réel SYN-07 : pdfplumber rend « Outils Projets » sur une ligne."""
    seg = sections.decouper("accroche\nOutils Projets\nDocker, k8s\nChaîne CI")
    mixte = seg.sections[-1]
    assert set(mixte.canoniques) == {sections.COMPETENCES, sections.PROJETS}
    assert mixte.fiable is False
    assert not seg.est_fiable
    assert any("deux colonnes" in a for a in seg.avertissements)


def test_une_section_mixte_refuse_de_donner_un_nom_unique():
    """Plutôt que de rendre le premier nom au hasard, on force l'appelant à
    traiter l'incertitude (sections 0.2 et 13)."""
    seg = sections.decouper("accroche\nOutils Projets\nDocker")
    with pytest.raises(ValueError, match="incertaine"):
        _ = seg.sections[-1].canonique


def test_une_section_mixte_garde_son_contenu():
    """L'incertitude ne doit pas faire perdre de texte : la compétence reste
    trouvable, seule la preuve porte une réserve."""
    seg = sections.decouper("accroche\nOutils Projets\nDocker, k8s\nTerraform")
    assert "Docker" in seg.texte_de(sections.COMPETENCES)
    assert "Docker" in seg.texte_de(sections.PROJETS)  # on ne tranche pas


def test_un_titre_colle_en_fin_de_ligne_est_detache():
    """Cas réel SYN-09 : « Français, anglais Formation »."""
    seg = sections.decouper("Langues\nFrançais, anglais Formation\nMaster 1")
    assert [s.canoniques for s in seg.sections] == [
        (sections.LANGUES,), (sections.FORMATION,)
    ]
    assert seg.texte_de(sections.LANGUES) == "Français, anglais"
    assert seg.texte_de(sections.FORMATION) == "Master 1"
    assert any("collé" in a for a in seg.avertissements)


def test_deux_titres_consecutifs_sans_contenu_deviennent_mixtes():
    """Cas réel SYN-07 : « Expérience » puis « Langues », puis le contenu des
    DEUX colonnes mélangé. Le découpage naïf mettrait le stage dans Langues,
    ce qui est faux sans que rien ne le signale."""
    seg = sections.decouper(
        "accroche\nExpérience\nLangues\nStage d'été, administration systèmes\n"
        "Français, anglais, arabe"
    )
    mixte = seg.sections[-1]
    assert set(mixte.canoniques) == {sections.EXPERIENCE, sections.LANGUES}
    assert mixte.fiable is False
    assert "Stage d'été" in mixte.texte and "arabe" in mixte.texte
    assert any("se suivent sans contenu" in a for a in seg.avertissements)


def test_une_section_vide_en_fin_de_cv_est_conservee():
    seg = sections.decouper("accroche\nCompétences\nJava\nLangues")
    assert seg.sections[-1].canoniques == (sections.LANGUES,)
    assert seg.sections[-1].texte == ""


# --- sur les 10 CV de développement ------------------------------------------


@pytest.mark.parametrize("cv_id", split.cv_ids("dev"))
def test_chaque_cv_a_une_section_competences_et_une_formation(cv_id: str):
    """Sans elles, S_skills et S_education seraient nuls pour une raison
    technique et non parce que le profil ne correspond pas."""
    seg = sections.decouper(text.depuis_pdf(split.cv_path(cv_id)))
    assert seg.avec(sections.COMPETENCES), "aucune section de compétences"
    assert seg.avec(sections.FORMATION), "aucune section de formation"


def test_plus_aucun_cv_de_developpement_n_est_signale():
    """Depuis le correctif D-027, les DIX CV de developpement se decoupent
    proprement, SYN-07 et SYN-09 compris : l'extraction lit chaque colonne
    separement au lieu de les entrelacer.

    Avant le correctif, ces deux CV produisaient des sections mixtes. Le
    changement n'est pas cosmetique : il supprime un decalage entre
    developpement (20 % de CV a deux colonnes) et test (67 %), qui aurait fait
    regler le poids de S_projects sur une mise en page absente du test.
    """
    non_fiables = {
        cv
        for cv in split.cv_ids("dev")
        if not sections.decouper(text.depuis_pdf(split.cv_path(cv))).est_fiable
    }
    assert non_fiables == set(), f"segmentation encore incertaine : {non_fiables}"


def test_aucun_contenu_n_est_perdu_au_decoupage():
    """Contrôle fort : chaque ligne non vide du texte se retrouve dans une
    section ou dans un titre. Une règle trop gourmande supprimerait du contenu,
    donc des compétences, sans qu'aucun autre test ne s'en aperçoive."""
    for cv_id in split.cv_ids("dev"):
        contenu = text.depuis_pdf(split.cv_path(cv_id))
        seg = sections.decouper(contenu)
        recolte = "\n".join(
            [s.titre_brut for s in seg.sections] + [s.texte for s in seg.sections]
        )
        for ligne in (l.strip() for l in contenu.splitlines()):
            if not ligne:
                continue
            # Une ligne peut avoir été coupée en deux (titre détaché) : on
            # vérifie alors ses deux moitiés via leurs mots.
            assert all(mot in recolte for mot in ligne.split()), (
                f"{cv_id} : contenu perdu dans « {ligne} »"
            )


# --- découpage en projets (section 9.2) --------------------------------------


def test_un_titre_nu_ouvre_un_projet_et_les_puces_le_decrivent():
    """Forme réelle des CV de développement : titre sans puce, descriptions à
    puce. C'est la puce qui décide, pas la longueur de la ligne."""
    seg = sections.decouper(text.normaliser(
        "accroche\nProjets\n"
        "Bibliothèque en ligne (projet de fin de licence)\n"
        "– Conception d'une API REST avec Spring Boot\n"
        "– Tests unitaires avec JUnit 5 et Mockito\n"
        "Gestion de stock\n"
        "– Application web Java EE avec JSP et MySQL"
    ))
    p = sections.projets(seg)
    assert len(p) == 2
    assert p[0].startswith("Bibliothèque en ligne")
    assert "JUnit 5" in p[0]
    assert p[1].startswith("Gestion de stock")


def test_une_description_courte_n_ouvre_pas_un_projet():
    """LE cas qui a fait abandonner la règle fondée sur la longueur : « Tests
    unitaires avec JUnit 5 et Mockito » (38 caractères) est PLUS COURT que le
    titre « Bibliothèque en ligne (projet de fin de licence) » (47)."""
    seg = sections.decouper(text.normaliser(
        "accroche\nProjets\nBibliothèque en ligne (projet de fin de licence)\n"
        "– Tests unitaires avec JUnit 5 et Mockito"
    ))
    assert len(sections.projets(seg)) == 1


def test_aucun_projet_quand_la_section_est_absente():
    """Section 9.2 : S_projects = 0 si le CV n'a aucun projet. Cas normal."""
    seg = sections.decouper(text.normaliser("accroche\nCompétences\nExcel"))
    assert sections.projets(seg) == ()


def test_le_decoupage_en_projets_est_exact_sur_les_dix_cv():
    """Mesure du 2026-12-02 : les 8 CV de développement à une colonne portent
    exactement 2 projets chacun, sauf SYN-10 qui n'en a aucun. Si ce nombre
    change, c'est que la règle a dérivé."""
    # Les DIX CV depuis le correctif D-027, et non plus les huit a une colonne.
    attendu = {
        "SYN-01": 2, "SYN-02": 2, "SYN-03": 2, "SYN-04": 2, "SYN-05": 2,
        "SYN-06": 2, "SYN-07": 2, "SYN-08": 2, "SYN-09": 2, "SYN-10": 0,
    }
    for cv_id, nombre in attendu.items():
        seg = sections.decouper(text.depuis_pdf(split.cv_path(cv_id)))
        assert len(sections.projets(seg)) == nombre, cv_id


def test_les_cv_a_deux_colonnes_donnent_les_bons_projets():
    """SYN-07 et SYN-09, apres le correctif D-027. Avant lui, leurs projets
    etaient melanges avec la colonne voisine et la section « Competences »
    contenait des morceaux de descriptions de projets.
    """
    attendu = {
        "SYN-07": ("Chaine d'integration continue", "Infrastructure as code"),
        "SYN-09": ("Station meteo connectee", "Traitement du signal"),
    }
    import unicodedata

    def sans_accents(x: str) -> str:
        x = unicodedata.normalize("NFD", x)
        return "".join(c for c in x if unicodedata.category(c) != "Mn")

    for cv_id, titres in attendu.items():
        seg = sections.decouper(text.depuis_pdf(split.cv_path(cv_id)))
        obtenus = [sans_accents(p.splitlines()[0]) for p in sections.projets(seg)]
        assert obtenus == list(titres), f"{cv_id} : {obtenus}"


def test_les_competences_des_cv_a_deux_colonnes_ne_contiennent_plus_de_projets():
    """Controle complementaire : avant D-027, la section « Competences » de
    SYN-09 contenait « Capteurs relies a un Arduino, envoi des mesures en MQTT
    vers un Raspberry », qui est une description de projet.
    """
    seg = sections.decouper(text.depuis_pdf(split.cv_path("SYN-09")))
    competences = seg.texte_de(sections.COMPETENCES)
    assert "Capteurs" not in competences
    assert "C/C++" in competences and "MATLAB" in competences


def test_une_ligne_de_continuation_ne_cree_pas_un_projet():
    """Cas reels apres le passage en deux colonnes (D-027) : une ligne revenue a
    la ligne ne doit pas passer pour un titre de projet.
    """
    # Minuscule initiale : cas réel de SYN-07.
    seg = sections.decouper(text.normaliser(
        "accroche\nProjets\nChaîne d'intégration continue\n"
        "- Pipeline de build et de déploiement d'une application Java\n"
        "sur un cluster Kubernetes local"
    ))
    projets_trouves = sections.projets(seg)
    assert len(projets_trouves) == 1
    assert "Kubernetes" in projets_trouves[0]

    # Fragment très court : cas réel de SYN-09, où « Pi » est le reste de
    # « Raspberry Pi » coupé en fin de ligne.
    seg = sections.decouper(text.normaliser(
        "accroche\nProjets\nStation météo connectée\n"
        "- Capteurs reliés à un Arduino, mesures envoyées vers un Raspberry\n"
        "Pi\n- Affichage des données sur une page web"
    ))
    assert len(sections.projets(seg)) == 1

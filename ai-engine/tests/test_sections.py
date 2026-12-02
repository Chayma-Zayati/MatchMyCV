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


def test_seuls_les_deux_cv_sur_deux_colonnes_sont_signales():
    """Mesure du 2026-12-02 : exactement SYN-07 et SYN-09 portent le piège de la
    mise en page sur deux colonnes (section 5.4). Si un autre CV se met à être
    signalé, c'est que la règle a dérivé — ce test le dira."""
    non_fiables = {
        cv
        for cv in split.cv_ids("dev")
        if not sections.decouper(text.depuis_pdf(split.cv_path(cv))).est_fiable
    }
    assert non_fiables == {"SYN-07", "SYN-09"}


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

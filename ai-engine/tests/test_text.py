"""Vérifie l'extraction et la normalisation du texte (section 7.1).

Chaque test correspond à un cas RÉELLEMENT rencontré dans le corpus ou dans les
CV synthétiques, pas à un cas imaginé : le commentaire dit lequel.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching_engine import split, text  # noqa: E402


# --- NFKC : le cas qui a motivé la règle ------------------------------------


def test_le_gras_unicode_redevient_du_latin():
    """Cas réel du corpus : « 𝗡𝗼𝘂𝘀 recherchons un développeur 𝗝𝗮𝘃𝗮 ».

    Sans NFKC, « Java » est introuvable et l'offre perd sa compétence principale.
    """
    # On construit le gras Unicode par décalage de bloc plutôt qu'en recopiant
    # des codepoints à la main : c'est vérifiable, et une faute de frappe dans
    # un codepoint testerait autre chose que ce qu'annonce le nom du test.
    def en_gras(s: str) -> str:
        MAJ, MIN = 0x1D5D4, 0x1D5EE  # SANS-SERIF BOLD CAPITAL A / SMALL A
        sortie = []
        for c in s:
            if "A" <= c <= "Z":
                sortie.append(chr(MAJ + ord(c) - ord("A")))
            elif "a" <= c <= "z":
                sortie.append(chr(MIN + ord(c) - ord("a")))
            else:
                sortie.append(c)
        return "".join(sortie)

    brut = en_gras("Nous") + " recherchons un " + en_gras("Java")
    assert "Java" not in brut  # le piège : la chaîne brute ne contient PAS « Java »
    assert "Nous" not in brut
    assert text.normaliser(brut) == "Nous recherchons un Java"


def test_les_ligatures_sont_decomposees():
    """« identiﬁcation » avec la ligature fi (U+FB01), fréquent en PDF composé."""
    assert text.normaliser("identiﬁcation") == "identification"


def test_les_pleines_largeurs_sont_ramenees():
    assert text.normaliser("Ｊａｖａ") == "Java"


# --- ce que la normalisation doit PRÉSERVER ---------------------------------


def test_la_casse_est_preservee():
    """`aliases_cs` distingue « ML » de « ml » : mettre en minuscules ici
    détruirait cette distinction pour tout le moteur (section 26)."""
    assert text.normaliser("ML et Machine Learning") == "ML et Machine Learning"


def test_les_signes_des_langages_sont_preserves():
    """C++, C# et .NET ne survivent pas à un nettoyage de ponctuation."""
    sortie = text.normaliser("C, C++, C#, .NET, Node.js")
    for attendu in ("C++", "C#", ".NET", "Node.js"):
        assert attendu in sortie


def test_les_accents_sont_preserves():
    assert "génie logiciel" in text.normaliser("génie logiciel")


# --- espaces et signes typographiques ---------------------------------------


def test_l_espace_insecable_devient_un_espace_simple():
    """Word justifie « Spring Boot » ; sans cette règle, la frontière de mot
    de skills.py échoue et la compétence est perdue."""
    assert text.normaliser("Spring Boot") == "Spring Boot"


def test_l_espace_nulle_est_neutralisee():
    """U+200B (césure invisible) coupe un mot sans rien afficher."""
    assert text.normaliser("Postgre​SQL") == "Postgre SQL"


def test_les_apostrophes_et_tirets_courbes_deviennent_ascii():
    assert text.normaliser("l’API — REST") == "l'API - REST"


def test_les_espaces_multiples_sont_compactes():
    assert text.normaliser("Java     Spring") == "Java Spring"


def test_les_sauts_de_ligne_sont_conserves():
    """sections.py repère les titres ligne par ligne : les perdre casserait
    toute la segmentation."""
    assert text.normaliser("Compétences\nJava\nPython") == "Compétences\nJava\nPython"


def test_au_plus_une_ligne_vide():
    assert text.normaliser("Projets\n\n\n\nJava") == "Projets\n\nJava"


# --- puces ------------------------------------------------------------------


def test_les_puces_sont_ramenees_a_une_forme_canonique():
    """Les puces ne sont PAS supprimées : elles portent l'information « ceci est
    une description, pas un titre », dont `sections.projets` a besoin pour
    découper les projets (section 9.2). Toutes les variantes deviennent « - ».
    """
    assert text.normaliser("• Java\n- Python\n* SQL") == "- Java\n- Python\n- SQL"
    assert text.normaliser("– Java") == "- Java"      # tiret demi-cadratin, cas réel
    assert text.normaliser("● Java") == "- Java"


def test_une_ligne_sans_puce_n_en_recoit_pas():
    """C'est la distinction qui fait tout : un titre de projet reste nu."""
    assert text.normaliser("Gestion de stock") == "Gestion de stock"
    assert text.normaliser("Java-Spring") == "Java-Spring"


def test_la_puce_ne_gene_pas_l_extraction_des_competences():
    """Le caractère qui précède le premier mot est une espace, donc la frontière
    de `skills.py` reste libre."""
    from matching_engine import skills as mod_skills

    dico = mod_skills.Dictionnaire.charger()
    trouvees = [s for _, _, _, s in dico.occurrences(text.normaliser("• Java et Docker"))]
    assert trouvees == ["java", "docker"]


def test_un_tiret_interne_n_est_pas_retire():
    """« e-commerce » et « back-end » doivent survivre."""
    assert text.normaliser("Projet e-commerce back-end") == "Projet e-commerce back-end"


def test_un_tiret_non_suivi_d_espace_n_est_pas_une_puce():
    assert text.normaliser("-- Compétences --") == "-- Compétences --"


# --- le garde-fou des PDF scannés (section 6.1) -----------------------------


def test_un_pdf_sans_texte_est_refuse(tmp_path: Path):
    """Un PDF scanné ne doit pas produire un CV vide traité silencieusement :
    un CV vide obtiendrait un score de 0 partout, ce qui ressemble à un
    résultat alors que c'est une panne (section 6.1, risque R4).

    On fabrique le cas avec une page vierge, qui est exactement ce que rend un
    scan : une image, aucune couche de texte.
    """
    from pypdf import PdfWriter

    chemin = tmp_path / "scan.pdf"
    w = PdfWriter()
    w.add_blank_page(width=595, height=842)  # A4
    with chemin.open("wb") as f:
        w.write(f)

    with pytest.raises(text.PdfInexploitable) as err:
        text.depuis_pdf(chemin)
    # Le message doit dire quoi faire, pas seulement que ça a raté (section 17.3).
    assert "scanné" in str(err.value)
    assert "PDF" in str(err.value)


def test_le_seuil_ne_refuse_aucun_cv_valide():
    """MIN_CARACTERES doit laisser passer tout CV réellement textuel.

    Mesure du 2026-12-02 sur les 10 CV de développement : de 492 (SYN-10) à
    999 caractères (SYN-01). La marge au seuil est donc d'un facteur 2,5 sur le
    pire cas, et non de l'ordre de 10 comme le laisserait croire un « vrai » CV
    d'une page. Ces CV sont synthétiques, donc volontairement compacts : c'est
    une limite connue (section 31). Le seuil reste à 200 parce qu'un PDF scanné
    rend typiquement moins de 50 caractères, très loin en dessous.
    """
    longueurs = {cv: len(text.depuis_pdf(split.cv_path(cv))) for cv in split.cv_ids("dev")}
    plus_court = min(longueurs, key=longueurs.get)
    assert longueurs[plus_court] > text.MIN_CARACTERES * 2, (
        f"{plus_court} ne rend que {longueurs[plus_court]} caractères : la marge "
        "au seuil devient trop faible, revoir MIN_CARACTERES ou le CV."
    )


# --- sur les vrais CV de développement --------------------------------------


@pytest.mark.parametrize("cv_id", split.cv_ids("dev"))
def test_chaque_cv_de_developpement_est_extractible(cv_id: str):
    """Les 10 CV SYN-*, y compris SYN-07 et SYN-09 sur deux colonnes (piège
    volontaire de la section 5.4, risque R4)."""
    contenu = text.depuis_pdf(split.cv_path(cv_id))
    assert len(contenu) >= text.MIN_CARACTERES
    assert " " not in contenu
    assert "  " not in contenu  # aucun double espace résiduel


def test_l_extraction_est_deterministe():
    """Section 7 : même entrée, même sortie. Sans cela, aucune métrique n'est
    reproductible et la section 25 est inapplicable."""
    chemin = split.cv_path("SYN-01")
    assert text.depuis_pdf(chemin) == text.depuis_pdf(chemin)


def test_aucun_cv_de_test_n_est_lu_ici():
    """Garde-fou croisé : lire un CVT depuis ce module doit rester refusé."""
    with pytest.raises(split.TestDataLocked):
        text.depuis_pdf(split.cv_path("CVT-01"))


# --- détection des colonnes (décision D-027) ---------------------------------


CV_UNE_COLONNE = ("SYN-01", "SYN-02", "SYN-03", "SYN-04", "SYN-05", "SYN-06", "SYN-08", "SYN-10")
CV_DEUX_COLONNES = ("SYN-07", "SYN-09")


def _texte_sans_detection(cv_id: str) -> str:
    """Le texte qu'on obtiendrait sans le correctif D-027."""
    import pdfplumber

    with pdfplumber.open(split.cv_path(cv_id)) as pdf:
        return text.normaliser("\n\n".join(p.extract_text() or "" for p in pdf.pages))


@pytest.mark.parametrize("cv_id", CV_UNE_COLONNE)
def test_un_cv_a_une_colonne_n_est_pas_touche(cv_id: str):
    """GARDE-FOU 2 DE D-027, le plus important de ce correctif.

    Le texte des CV à une colonne doit rester identique AU CARACTÈRE PRÈS. Un
    correctif qui améliorerait deux CV en abîmant les huit autres serait une
    perte nette. C'est pour cela que la reconstruction par coordonnées ne
    s'active que si deux colonnes sont détectées.
    """
    assert text.depuis_pdf(split.cv_path(cv_id)) == _texte_sans_detection(cv_id)


@pytest.mark.parametrize("cv_id", CV_DEUX_COLONNES)
def test_un_cv_a_deux_colonnes_est_reordonne(cv_id: str):
    assert text.depuis_pdf(split.cv_path(cv_id)) != _texte_sans_detection(cv_id)


@pytest.mark.parametrize("cv_id", CV_UNE_COLONNE + CV_DEUX_COLONNES)
def test_la_detection_de_colonnes_ne_se_trompe_sur_aucun_cv(cv_id: str):
    """Le risque réel : un CV à une colonne dont les dates sont alignées à
    droite ressemble à un CV à deux colonnes. C'est le contrôle de part minimale
    par colonne qui l'écarte."""
    import pdfplumber

    with pdfplumber.open(split.cv_path(cv_id)) as pdf:
        detecte = any(text._texte_en_colonnes(p) is not None for p in pdf.pages)
    assert detecte == (cv_id in CV_DEUX_COLONNES)


def test_les_titres_de_colonnes_accoles_sont_separes():
    """« Outils Projets » et « Compétences Projets » étaient deux titres de
    colonnes fusionnés sur une ligne. Après D-027, chaque colonne a son titre."""
    for cv_id, attendus in (
        ("SYN-07", ("Outils", "Projets")),
        ("SYN-09", ("Compétences", "Projets")),
    ):
        lignes = text.depuis_pdf(split.cv_path(cv_id)).splitlines()
        for titre in attendus:
            assert titre in lignes, f"{cv_id} : « {titre} » n'est pas une ligne à part"


def test_une_entree_longue_qui_deborde_reste_dans_sa_colonne():
    """Cas qui a fait abandonner la détection par bande vide : dans SYN-07, la
    ligne « - Jenkins, GitLab CI » appartient à la colonne de gauche alors
    qu'elle s'étend jusqu'à 82 % de la largeur de page."""
    lignes = text.depuis_pdf(split.cv_path("SYN-07")).splitlines()
    i_outils, i_projets = lignes.index("Outils"), lignes.index("Projets")
    gauche = lignes[i_outils:i_projets]
    assert any("Jenkins" in l for l in gauche), "l'entrée longue a basculé à droite"


# =============================================================================
# Puces non décodables : (cid:N) — bug D-038
# =============================================================================
#
# pdfplumber rend « (cid:N) » quand un glyphe n'a pas de table ToUnicode. C'est
# le cas de la puce « • » dans des PDF produits par certains générateurs : 10
# des 12 CV de test en portent, aucun CV de développement. La ligne n'était donc
# pas reconnue comme une puce, et l'étape 4 de `normaliser` (section 7.2)
# n'était pas appliquée à ce cas — d'où de faux titres de projet.
#
# Les fixtures ci-dessous sont INVENTÉES : aucun texte n'est recopié d'un CV de
# test. La règle de D-036 l'exige — un test écrit depuis un CVT serait un test
# ajusté aux données de test.


def test_une_puce_non_decodable_en_debut_de_ligne_est_une_puce():
    """(cid:N) en début de ligne vaut « • » : section 7.2, étape 4."""
    texte = text.normaliser(
        "Portail de covoiturage\n"
        "(cid:127) Conception du moteur de recherche en Python.\n"
        "(cid:127) Tests avec pytest.\n"
    )
    lignes = texte.split("\n")
    assert lignes[0] == "Portail de covoiturage", "un titre ne reçoit pas de puce"
    assert lignes[1] == f"{text.MARQUEUR_PUCE} Conception du moteur de recherche en Python."
    assert lignes[2] == f"{text.MARQUEUR_PUCE} Tests avec pytest."


def test_le_numero_du_cid_n_importe_pas():
    """Le correctif est générique : tout (cid:N) de tête est une puce.

    Le numéro dépend de la police du PDF, pas de la nature du caractère : le
    figer à 127 ferait repasser le bug au premier générateur qui en choisit un
    autre.
    """
    for numero in (3, 127, 160, 8226):
        ligne = text.normaliser(f"(cid:{numero}) Déploiement avec Docker.")
        assert ligne == f"{text.MARQUEUR_PUCE} Déploiement avec Docker.", numero


def test_un_cid_ailleurs_qu_en_debut_de_ligne_n_est_pas_une_puce():
    """Le correctif est MINIMAL : il ne touche que le début de ligne.

    Au milieu d'une ligne, un (cid:N) n'est pas un marqueur de structure, et le
    supprimer changerait le texte soumis à l'extraction des compétences.
    """
    texte = text.normaliser("Java (cid:127) Python (cid:127) SQL")
    assert texte.count(text.MARQUEUR_PUCE + " ") == 0
    assert "Java" in texte and "Python" in texte and "SQL" in texte


def test_une_puce_non_decodable_restitue_le_decoupage_en_projets():
    """L'effet que le bug détruisait : deux projets, pas quatre.

    Même fixture inventée, vue par `sections.projets` : le titre est la ligne
    SANS puce, les descriptions sont les lignes à puce (section 9.2).
    """
    from matching_engine import sections

    texte = text.normaliser(
        "PROJETS\n"
        "Portail de covoiturage\n"
        "(cid:127) Conception du moteur de recherche en Python.\n"
        "(cid:127) Tests avec pytest.\n"
        "Suivi de consommation électrique\n"
        "(cid:127) Relevés horaires stockés en base.\n"
        "(cid:127) Graphiques mensuels.\n"
    )
    projets = list(sections.projets(sections.decouper(texte)))
    assert len(projets) == 2, projets
    assert projets[0].startswith("Portail de covoiturage")
    assert projets[1].startswith("Suivi de consommation électrique")

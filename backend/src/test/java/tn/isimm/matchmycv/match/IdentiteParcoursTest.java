package tn.isimm.matchmycv.match;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import tn.isimm.matchmycv.cv.CvDtos;
import tn.isimm.matchmycv.cv.CvService;
import tn.isimm.matchmycv.job.ChargeurCatalogue;

/**
 * LA REGLE D'IDENTITE DE LA SECTION 17.1, MESUREE DE BOUT EN BOUT.
 *
 * <p>« Meme CV + meme texte d'offre + meme configuration = meme score, quel que
 * soit le parcours. » C'est la propriete qui rend l'application credible : si
 * verifier une offre seule, classer le catalogue et coller un texte donnaient
 * trois scores, aucun des trois ne voudrait rien dire, et les chiffres du rapport
 * ne decriraient pas ce que le jury verrait a l'ecran.
 *
 * <p>CE TEST EXIGE LES DEUX SERVICES : PostgreSQL et le moteur gele derriere
 * FastAPI. Il ne peut pas etre simule -- un moteur simule rendrait les scores
 * qu'on lui dicte, et prouverait seulement qu'on sait ecrire un mock. Il est donc
 * conditionne a {@code MATCHMYCV_DB_URL} et {@code MATCHMYCV_AI_URL}.
 *
 * <p>TOLERANCE : 1e-6, celle de D-035. L'encodeur met ses vecteurs en cache par
 * texte et la composition des lots passes a {@code encode} deplace les scores de
 * 2 a 5e-9. Or les parcours ne soumettent PAS les memes lots -- une offre seule
 * d'un cote, sept offres de l'autre. Exiger l'egalite binaire serait donc exiger
 * une propriete que le moteur n'a pas et que la section 7 ne promet pas : elle
 * promet « a entree et configuration identiques, resultat identique ». Le seuil
 * de D-035 vaut 2 766 fois moins que l'ecart consecutif le plus serre mesure au
 * test (1,38e-5), donc aucun classement ne peut basculer dans cette marge.
 */
@SpringBootTest
@EnabledIfEnvironmentVariable(named = "MATCHMYCV_DB_URL", matches = ".+")
@EnabledIfEnvironmentVariable(named = "MATCHMYCV_AI_URL", matches = ".+")
class IdentiteParcoursTest {

    /** D-035 : en dessous, deux scores sont declares egaux. */
    private static final double TOLERANCE = 1e-6;

    @Autowired
    private CvService cvs;

    @Autowired
    private MatchService matchs;

    @Autowired
    private AnalyseService analyses;

    @Autowired
    private ChargeurCatalogue chargeur;

    @Autowired
    private JdbcTemplate jdbc;

    private Long cvId;

    @BeforeEach
    void charger() throws Exception {
        jdbc.update("DELETE FROM match_skill_results");
        jdbc.update("DELETE FROM match_results");
        jdbc.update("DELETE FROM job_skills");
        jdbc.update("DELETE FROM jobs");
        jdbc.update("DELETE FROM cv_skills");
        jdbc.update("DELETE FROM projects");
        jdbc.update("DELETE FROM education");
        jdbc.update("DELETE FROM cvs");

        chargeur.charger(Path.of(System.getenv().getOrDefault(
                "MATCHMYCV_SEEDS", "../database/seeds/jobs")));

        byte[] pdf = Files.readAllBytes(Path.of("../dataset/cvs/synthetic/SYN-01.pdf"));
        CvDtos.CvVue vue = cvs.enregistrer(pdf, "SYN-01", true);
        cvId = vue.id();
    }

    // =========================================================================
    // Parcours 1 et 2 : offre seule contre catalogue entier
    // =========================================================================

    /**
     * Verifier une offre seule et la trouver dans le classement donnent le meme
     * score, ses quatre sous-scores et ses etiquettes comprises.
     *
     * <p>C'est le coeur de la regle. Les deux appels passent par le meme moteur
     * mais pas par le meme lot d'encodage : un seul texte d'offre d'un cote, sept
     * de l'autre. Si les scores divergeaient au-dela de 1e-6, cela voudrait dire
     * que le classement depend du nombre d'offres soumises -- donc que la page
     * « catalogue » et le bouton « analyser cette offre » se contredisent.
     */
    @Test
    void une_offre_seule_et_le_catalogue_entier_donnent_le_meme_score() {
        MatchDtos.ClassementVue entier = matchs.classer(cvId, null);
        assertThat(entier.resultats())
                .as("D-040 : le catalogue ENTIER est classe, quel que soit son effectif")
                .hasSize(7);

        for (MatchDtos.MatchVue duClassement : entier.resultats()) {
            Long offreId = jdbc.queryForObject(
                    "SELECT id FROM jobs WHERE external_id = ?",
                    Long.class, duClassement.offreId());
            MatchDtos.MatchVue seule = matchs.classer(cvId, offreId)
                    .resultats().get(0);

            assertThat(seule.score())
                    .as("score de %s", duClassement.offreId())
                    .isCloseTo(duClassement.score(), org.assertj.core.data.Offset.offset(TOLERANCE));
            assertThat(seule.sousScores().skills())
                    .isCloseTo(duClassement.sousScores().skills(), org.assertj.core.data.Offset.offset(TOLERANCE));
            assertThat(seule.sousScores().projects())
                    .isCloseTo(duClassement.sousScores().projects(), org.assertj.core.data.Offset.offset(TOLERANCE));
            assertThat(seule.sousScores().education())
                    .isCloseTo(duClassement.sousScores().education(), org.assertj.core.data.Offset.offset(TOLERANCE));
            assertThat(seule.sousScores().global())
                    .isCloseTo(duClassement.sousScores().global(), org.assertj.core.data.Offset.offset(TOLERANCE));
            assertThat(etiquettes(seule))
                    .as("etiquettes de %s", duClassement.offreId())
                    .isEqualTo(etiquettes(duClassement));
        }
    }

    /** Le classement est decroissant, et les egalites suivent l'identifiant d'offre. */
    @Test
    void le_classement_est_decroissant() {
        List<MatchDtos.MatchVue> resultats = matchs.classer(cvId, null).resultats();
        for (int i = 1; i < resultats.size(); i++) {
            assertThat(resultats.get(i).score())
                    .isLessThanOrEqualTo(resultats.get(i - 1).score());
        }
    }

    // =========================================================================
    // Parcours 3 : le texte colle (section 26, cas AVIDEA / JOB-103)
    // =========================================================================

    /**
     * L'IDENTITE EXACTE, AVEC LE DOMAINE FOURNI (D-043).
     *
     * <p>C'est le controle que la section 26 demande, et il est desormais
     * atteignable : le domaine est un champ facultatif de {@code /api/analyses},
     * donc le texte colle peut porter la meme information que l'offre
     * enregistree. Score, quatre sous-scores et etiquettes doivent coincider.
     *
     * <p>Le texte colle vient d'une FIXTURE, et non de la base : prendre le texte
     * dans la base des deux cotes testerait surtout que la base rend deux fois la
     * meme chaine. Le fichier est verifie par le test suivant.
     */
    @Test
    void avec_le_domaine_fourni_le_texte_colle_donne_exactement_le_meme_score()
            throws Exception {
        MatchDtos.MatchVue enregistree = parIdentifiant("JOB-103");
        MatchDtos.MatchVue collee = analyses.analyser(
                cvId, fixture("avidea_qa_automatisation.txt"), "genie-logiciel");

        assertThat(collee.score())
                .isCloseTo(enregistree.score(), org.assertj.core.data.Offset.offset(TOLERANCE));
        assertThat(collee.sousScores().skills())
                .isCloseTo(enregistree.sousScores().skills(), org.assertj.core.data.Offset.offset(TOLERANCE));
        assertThat(collee.sousScores().projects())
                .isCloseTo(enregistree.sousScores().projects(), org.assertj.core.data.Offset.offset(TOLERANCE));
        assertThat(collee.sousScores().education())
                .isCloseTo(enregistree.sousScores().education(), org.assertj.core.data.Offset.offset(TOLERANCE));
        assertThat(collee.sousScores().global())
                .isCloseTo(enregistree.sousScores().global(), org.assertj.core.data.Offset.offset(TOLERANCE));
        assertThat(etiquettes(collee)).isEqualTo(etiquettes(enregistree));
        assertThat(collee.educationEvaluable()).isTrue();
    }

    /**
     * La fixture est le texte de {@code JOB-103}, au caractere pres.
     *
     * <p>Sans ce controle, la fixture pourrait deriver et le test precedent
     * comparerait a nouveau DEUX TEXTES DIFFERENTS sans le dire -- exactement le
     * piege que la fixture du moteur tendait avec sa ligne de bandeau
     * (« AVIDEA - Tunis, Tunisie »), que la section 6.2 fait retirer d'une
     * description enregistree.
     */
    @Test
    void la_fixture_collee_est_bien_le_texte_de_l_offre_enregistree() throws Exception {
        java.util.Map<String, Object> offre = jdbc.queryForMap(
                "SELECT title, description FROM jobs WHERE external_id = 'JOB-103'");
        assertThat(fixture("avidea_qa_automatisation.txt"))
                .isEqualTo(offre.get("title") + "\n" + offre.get("description"));
    }

    /**
     * Sans domaine : {@code S_education} vaut 0, et la reponse le DECLARE non
     * evaluable.
     *
     * <p>La nuance est tout l'objet de D-043. Un vrai zero existe -- celui du
     * domaine {@code autre}, dont la colonne vaut 0,0 pour les sept domaines de
     * formation (D-042) -- et l'interface doit pouvoir les distinguer : une
     * absence d'information n'est pas une mesure.
     *
     * <p>Les trois sous-scores qui ne dependent que du texte restent identiques,
     * et l'ecart de score vient du SEUL terme de formation, au poids pres (0,05
     * dans le jeu gele B). Si un jour il venait d'ailleurs, ce test le dirait.
     */
    @Test
    void sans_domaine_le_sous_score_de_formation_est_declare_non_evaluable()
            throws Exception {
        MatchDtos.MatchVue enregistree = parIdentifiant("JOB-103");
        MatchDtos.MatchVue collee =
                analyses.analyser(cvId, fixture("avidea_qa_automatisation.txt"), null);

        assertThat(collee.educationEvaluable()).isFalse();
        assertThat(collee.sousScores().education()).isZero();
        assertThat(enregistree.educationEvaluable())
                .as("une offre du catalogue porte toujours un domaine")
                .isTrue();

        assertThat(collee.sousScores().skills())
                .isCloseTo(enregistree.sousScores().skills(), org.assertj.core.data.Offset.offset(TOLERANCE));
        assertThat(collee.sousScores().projects())
                .isCloseTo(enregistree.sousScores().projects(), org.assertj.core.data.Offset.offset(TOLERANCE));
        assertThat(collee.sousScores().global())
                .isCloseTo(enregistree.sousScores().global(), org.assertj.core.data.Offset.offset(TOLERANCE));
        assertThat(enregistree.score() - collee.score())
                .as("l'ecart vient du SEUL terme de formation")
                .isCloseTo(0.05 * enregistree.sousScores().education(),
                        org.assertj.core.data.Offset.offset(1e-3));
    }

    /**
     * Un zero du domaine {@code autre} reste un VRAI zero, et se declare evaluable.
     *
     * <p>{@code JOB-101} est classee {@code autre} (D-042), dont la colonne vaut
     * 0,0 partout. Le sous-score est donc nul par mesure et non par absence
     * d'information : c'est le cas que D-043 oblige a ne pas confondre avec le
     * precedent. Et comme les deux cotes valent 0, l'identite y est exacte meme
     * sans domaine fourni.
     */
    @Test
    void sur_le_domaine_autre_le_zero_est_une_mesure_et_l_identite_tient() {
        MatchDtos.MatchVue enregistree = parIdentifiant("JOB-101");
        MatchDtos.MatchVue collee = analyses.analyser(cvId, texteDe("JOB-101"), "autre");

        assertThat(enregistree.sousScores().education())
                .as("D-042 : la colonne « autre » vaut 0,0 pour les sept domaines")
                .isZero();
        assertThat(enregistree.educationEvaluable()).isTrue();
        assertThat(collee.educationEvaluable()).isTrue();
        assertThat(collee.score())
                .isCloseTo(enregistree.score(), org.assertj.core.data.Offset.offset(TOLERANCE));
        assertThat(etiquettes(collee)).isEqualTo(etiquettes(enregistree));
    }

    /** Un domaine hors des douze valeurs est refuse, sans appeler le moteur. */
    @Test
    void un_domaine_inconnu_est_refuse() {
        org.assertj.core.api.Assertions
                .assertThatThrownBy(() -> analyses.analyser(cvId, "Titre\nCorps.", "fullstak"))
                .isInstanceOf(AnalyseService.DomaineInconnu.class)
                .hasMessageContaining("fullstack");
    }

    // =========================================================================
    // L'analyse ponctuelle n'ecrit rien
    // =========================================================================

    /**
     * Les neuf tables portent exactement le meme nombre de lignes avant et apres.
     *
     * <p>Ce test compte plutot que de faire confiance. La section 17.1 dit « rien
     * n'est enregistre », la section 16 « les textes colles ne creent aucune
     * ligne » et la section 27 que le texte colle n'est pas conserve : trois
     * formulations de la meme promesse, qu'un seul {@code save} oublie suffirait a
     * rompre. Et le texte colle d'une candidate est precisement ce qu'on n'a pas
     * le droit de garder.
     */
    @Test
    void une_analyse_ponctuelle_ne_cree_aucune_ligne_dans_aucune_table() {
        List<String> tables = List.of("cvs", "projects", "education", "skills",
                "cv_skills", "jobs", "job_skills", "match_results",
                "match_skill_results");
        Map<String, Long> avant = compter(tables);

        MatchDtos.MatchVue vue = analyses.analyser(cvId, texteDe("JOB-103"), null);
        assertThat(vue.score()).isBetween(0.0, 1.0);
        assertThat(vue.id()).as("aucune ligne, donc aucun identifiant").isNull();

        assertThat(compter(tables)).isEqualTo(avant);
    }

    /** Reclasser deux fois n'accumule pas de lignes : unicite (cv, job, config). */
    @Test
    void reclasser_le_catalogue_deux_fois_n_ajoute_aucune_ligne() {
        matchs.classer(cvId, null);
        Map<String, Long> apresLePremier =
                compter(List.of("match_results", "match_skill_results"));

        matchs.classer(cvId, null);

        assertThat(compter(List.of("match_results", "match_skill_results")))
                .isEqualTo(apresLePremier);
        assertThat(apresLePremier.get("match_results")).isEqualTo(7L);
    }

    /** Relire un resultat rend ce qui a ete enregistre, sans rappeler le moteur. */
    @Test
    void un_resultat_relu_est_identique_a_celui_qui_a_ete_enregistre() {
        MatchDtos.MatchVue calcule = matchs.classer(cvId, null).resultats().get(0);
        MatchDtos.MatchVue relu = matchs.consulter(calcule.id());

        assertThat(relu.score()).isEqualTo(calcule.score());
        assertThat(relu.sousScores()).isEqualTo(calcule.sousScores());
        assertThat(relu.versionConfiguration()).isEqualTo(calcule.versionConfiguration());
        assertThat(etiquettes(relu)).isEqualTo(etiquettes(calcule));
        // La reserve de decoupage traverse l'enregistrement : c'est ce que `V7`
        // sert a garantir. Sans la colonne, le badge serait present au sortir du
        // classement et perdu a la relecture, donc deux reponses differentes pour
        // la meme ligne -- ce que la regle d'identite de la section 17.1 refuse.
        assertThat(fiabilites(relu)).isEqualTo(fiabilites(calcule));
    }

    /**
     * La reserve de decoupage arrive du MOTEUR, et pas d'un simulacre.
     *
     * <p>Test de contrat de la quatrieme couche (parade R9) : le champ est
     * produit par l'enveloppe FastAPI ({@code cv_section_reliable}), transporte
     * par Jackson dans {@code AiContracts.SkillResult}, recopie dans
     * {@code MatchDtos.CompetenceResultatVue}. Un moteur simule rendrait ce
     * qu'on lui dicte et ne prouverait rien ; ici c'est le moteur gele qui
     * repond.
     *
     * <p>Ce qui est verifie est la REGLE, pas une valeur : une competence du CV
     * en face implique une reserve renseignee, et son absence implique l'inverse.
     * Affirmer « SYN-01 a tant de sections douteuses » figerait un resultat
     * d'extraction dans un test d'integration.
     */
    @Test
    void la_reserve_de_decoupage_vient_du_moteur_et_suit_la_cascade() {
        List<MatchDtos.MatchVue> resultats = matchs.classer(cvId, null).resultats();

        int renseignees = 0;
        for (MatchDtos.MatchVue vue : resultats) {
            for (MatchDtos.CompetenceResultatVue competence : vue.competences()) {
                if (competence.competenceCv() == null) {
                    // Aucune competence du CV en face : il n'y a aucune preuve a
                    // qualifier. `null` et non `false` -- une reserve inconnue
                    // n'est pas une reserve constatee.
                    assertThat(competence.sectionFiable())
                            .as("%s / %s : MISSING sans competence du CV",
                                    vue.offreId(), competence.competenceOffre())
                            .isNull();
                } else {
                    assertThat(competence.sectionFiable())
                            .as("%s / %s : %s avec « %s » en face",
                                    vue.offreId(), competence.competenceOffre(),
                                    competence.etiquette(), competence.competenceCv())
                            .isNotNull();
                    renseignees++;
                }
            }
        }

        // Sans ce garde-fou, le test passerait sur un classement ou AUCUNE
        // competence n'est appariee : il ne verifierait alors que des `null`.
        assertThat(renseignees)
                .as("au moins une competence appariee, sinon le test ne teste rien")
                .isPositive();
    }

    // =========================================================================

    /**
     * Le texte d'une offre enregistree, tel qu'une candidate le collerait.
     *
     * <p>Intitule puis corps, c'est-a-dire exactement ce que
     * {@code AnalyseService.decouper} reconstruira. Utilise pour les offres sans
     * fixture dediee ; {@code JOB-103} en a une, dans
     * {@code src/test/resources/offres-collees/}. La fixture du MOTEUR
     * ({@code ai-engine/tests/fixtures/pasted_offers/}) ne convient pas a ce
     * controle : elle porte une ligne de bandeau (« AVIDEA - Tunis, Tunisie ») que
     * la section 6.2 fait retirer d'une description enregistree, donc la comparer
     * a {@code JOB-103} comparerait deux textes DIFFERENTS.
     */
    private String texteDe(String identifiant) {
        Map<String, Object> offre = jdbc.queryForMap(
                "SELECT title, description FROM jobs WHERE external_id = ?", identifiant);
        return offre.get("title") + "\n" + offre.get("description");
    }

    /** Le texte d'une offre collee, lu dans {@code src/test/resources}. */
    private String fixture(String nom) throws Exception {
        try (var flux = getClass().getResourceAsStream("/offres-collees/" + nom)) {
            if (flux == null) {
                throw new AssertionError("fixture absente : " + nom);
            }
            return new String(flux.readAllBytes(), java.nio.charset.StandardCharsets.UTF_8);
        }
    }

    private MatchDtos.MatchVue parIdentifiant(String identifiant) {
        return matchs.classer(cvId, null).resultats().stream()
                .filter(vue -> identifiant.equals(vue.offreId()))
                .findFirst()
                .orElseThrow(() -> new AssertionError(identifiant + " absente du catalogue"));
    }

    private static List<String> etiquettes(MatchDtos.MatchVue vue) {
        return vue.competences().stream()
                .map(c -> c.competenceOffre() + "=" + c.etiquette())
                .sorted()
                .toList();
    }

    /** Les reserves de decoupage, dans l'ordre des competences. */
    private static List<Boolean> fiabilites(MatchDtos.MatchVue vue) {
        return vue.competences().stream()
                .map(MatchDtos.CompetenceResultatVue::sectionFiable)
                .toList();
    }

    private Map<String, Long> compter(List<String> tables) {
        Map<String, Long> comptes = new java.util.LinkedHashMap<>();
        for (String table : tables) {
            comptes.put(table, jdbc.queryForObject(
                    "SELECT count(*) FROM " + table, Long.class));
        }
        return comptes;
    }
}

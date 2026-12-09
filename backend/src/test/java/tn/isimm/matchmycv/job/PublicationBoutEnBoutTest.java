package tn.isimm.matchmycv.job;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import tn.isimm.matchmycv.ai.AiRefus;
import tn.isimm.matchmycv.cv.CvService;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.match.MatchDtos;
import tn.isimm.matchmycv.match.MatchService;
import tn.isimm.matchmycv.repository.JobRepository;

/**
 * PUBLIER UNE OFFRE, PUIS LA RETROUVER CLASSEE. Le parcours 4 en entier.
 *
 * <p>C'est le test qui repond a la demande telle qu'elle a ete formulee : une
 * entreprise remplit un formulaire, l'offre apparait dans le catalogue, et elle
 * est <strong>testee contre les competences</strong> d'un CV. Les trois parties
 * sont verifiees d'affilee, contre PostgreSQL et le moteur gele -- un depot
 * simule rendrait les scores qu'on lui dicte et ne prouverait rien.
 *
 * <p>CE QUE L'ENCHAINEMENT MONTRE, ET QU'AUCUN TEST UNITAIRE NE POUVAIT MONTRER :
 * l'offre publiee entre dans le classement <em>sans qu'aucun code ne l'y mette</em>.
 * {@code GET /api/jobs} et {@code POST /api/matches} lisent tous deux par origine
 * ({@code PUBLISHED}), donc une offre correctement enregistree est classee par
 * construction. C'est la contrepartie de D-040 : le catalogue ENTIER est classe,
 * quel que soit son effectif -- y compris apres une publication.
 *
 * <p>IL EXIGE POSTGRESQL ET LE MOTEUR GELE, comme {@code ChargeurIdempotentTest}
 * et {@code IdentiteParcoursTest}. Lecon du 2026-12-06 : les trois defauts
 * d'ecriture de ce jour-la avaient traverse des tests a depot simule justes mais
 * insuffisants, parce qu'un depot simule n'insere jamais.
 */
@SpringBootTest
@EnabledIfEnvironmentVariable(named = "MATCHMYCV_DB_URL", matches = ".+")
@EnabledIfEnvironmentVariable(named = "MATCHMYCV_AI_URL", matches = ".+")
class PublicationBoutEnBoutTest {

    /**
     * Un texte d'offre ecrit pour ce test, et non copie du corpus.
     *
     * <p>R12 : recopier une offre du corpus la ferait entrer dans l'application
     * par la porte du formulaire, ce que le cloisonnement interdit. Ce texte est
     * donc inedit, et nomme assez de competences du dictionnaire pour franchir
     * le seuil des trois (section 7.6).
     */
    private static final String TEXTE = """
            Nous recherchons un stagiaire pour renforcer notre equipe produit.
            Vous travaillerez sur une application web dont le back end est ecrit
            en Java avec Spring Boot, sur une base PostgreSQL. La maitrise de
            Docker est appreciee. Les tests sont ecrits avec JUnit.
            """;

    @Autowired
    private PublicationService publication;

    @Autowired
    private JobRepository offres;

    @Autowired
    private MatchService matchs;

    @Autowired
    private CvService cvs;

    @Autowired
    private JdbcTemplate jdbc;

    @BeforeEach
    void vider() {
        jdbc.update("DELETE FROM match_skill_results");
        jdbc.update("DELETE FROM match_results");
        jdbc.update("DELETE FROM job_skills");
        jdbc.update("DELETE FROM jobs");
        jdbc.update("DELETE FROM cv_skills");
        jdbc.update("DELETE FROM projects");
        jdbc.update("DELETE FROM education");
        jdbc.update("DELETE FROM cvs");
    }

    private static PublicationService.DonneesOffre donnees(String titre) {
        return new PublicationService.DonneesOffre(
                titre, "Entreprise de test", TEXTE, "internship", "backend", "Sousse");
    }

    // -------------------------------------------------------------------------

    @Test
    void une_offre_publiee_est_enregistree_avec_ses_competences_extraites() {
        Job publiee = publication.publier(donnees("Stage back end Java"));

        assertThat(publiee.getId()).as("la ligne existe vraiment en base").isNotNull();
        assertThat(publiee.getExternalId()).isEqualTo("JOB-101");
        assertThat(publiee.getOrigin()).isEqualTo("PUBLISHED");

        // Les competences viennent du MOTEUR, pas du formulaire : l'entreprise
        // n'en saisit aucune. C'est tout l'interet de ce parcours -- et c'est
        // aussi pourquoi une offre dont rien ne s'extrait est refusee.
        List<String> extraites = jdbc.queryForList(
                "SELECT skill_id FROM job_skills WHERE job_id = ? ORDER BY skill_id",
                String.class, publiee.getId());
        assertThat(extraites)
                .hasSizeGreaterThanOrEqualTo(3)
                .contains("java", "spring-boot", "postgresql");
    }

    @Test
    void la_publication_suivante_prend_l_identifiant_suivant() {
        publication.publier(donnees("Premiere offre"));
        Job seconde = publication.publier(donnees("Seconde offre"));

        assertThat(seconde.getExternalId()).isEqualTo("JOB-102");
        assertThat(offres.findByOriginOrderByExternalIdAsc("PUBLISHED"))
                .as("deux offres distinctes, pas un ecrasement")
                .hasSize(2);
    }

    @Test
    void une_offre_dont_rien_ne_s_extrait_n_ecrit_AUCUNE_ligne() {
        // Section 7.6, et le controle porte sur la base, pas sur l'exception :
        // une offre a demi enregistree serait pire qu'un refus.
        PublicationService.DonneesOffre pauvre = new PublicationService.DonneesOffre(
                "Chef de projet senior",
                "Entreprise de test",
                "Vous animerez une equipe pluridisciplinaire et porterez la "
                        + "relation client. Autonomie et sens du service attendus.",
                "job", "autre", null);

        assertThatThrownBy(() -> publication.publier(pauvre)).isInstanceOf(AiRefus.class);

        assertThat(jdbc.queryForObject("SELECT count(*) FROM jobs", Integer.class)).isZero();
        assertThat(jdbc.queryForObject("SELECT count(*) FROM job_skills", Integer.class))
                .isZero();
    }

    @Test
    void l_offre_publiee_est_CLASSEE_pour_un_CV_sans_qu_on_l_y_mette() throws Exception {
        Job publiee = publication.publier(donnees("Stage back end Java"));

        byte[] pdf = Files.readAllBytes(Path.of("../dataset/cvs/synthetic/SYN-01.pdf"));
        Long cvId = cvs.enregistrer(pdf, "SYN-01", true).id();

        MatchDtos.ClassementVue classement = matchs.classer(cvId, null);

        assertThat(classement.resultats())
                .as("D-040 : le catalogue ENTIER est classe, publication comprise")
                .extracting(MatchDtos.MatchVue::offreId)
                .contains(publiee.getExternalId());

        MatchDtos.MatchVue resultat = classement.resultats().stream()
                .filter(v -> publiee.getExternalId().equals(v.offreId()))
                .findFirst()
                .orElseThrow();

        // Le score est un nombre reel du moteur gele, pas une valeur inventee
        // ici : on verifie son domaine de definition et le fait que les
        // competences du CV ont ete CONFRONTEES a celles de l'offre -- aucune
        // valeur attendue n'est ecrite, ce serait un resultat invente.
        assertThat(resultat.score()).isBetween(0.0, 1.0);
        assertThat(resultat.competences())
                .as("chaque competence de l'offre porte une etiquette de la section 8")
                .isNotEmpty()
                .allSatisfy(c -> assertThat(c.etiquette())
                        .isIn("EXACT", "ALIAS", "SEMANTIC", "MISSING"));
        assertThat(resultat.competences())
                .extracting(MatchDtos.CompetenceResultatVue::competenceOffre)
                .contains("java", "spring-boot");
    }

    @Test
    void republier_le_meme_texte_cree_une_SECONDE_offre_et_n_ecrase_pas_la_premiere() {
        // La difference avec le chargeur du catalogue, qui est idempotent : lui
        // tient son identifiant du fichier et doit pouvoir rejouer. Le
        // formulaire, lui, n'accepte aucun identifiant, donc il ne peut
        // qu'AJOUTER -- ce qui est precisement la protection voulue sans comptes.
        Job premiere = publication.publier(donnees("Stage back end Java"));
        Job seconde = publication.publier(donnees("Stage back end Java"));

        assertThat(seconde.getId()).isNotEqualTo(premiere.getId());
        assertThat(jdbc.queryForObject("SELECT count(*) FROM jobs", Integer.class)).isEqualTo(2);
    }
}

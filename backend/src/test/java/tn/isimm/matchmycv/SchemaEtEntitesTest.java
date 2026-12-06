package tn.isimm.matchmycv;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.repository.JobRepository;
import tn.isimm.matchmycv.repository.SkillRepository;

/**
 * Le seul test qui exige une base. Il verifie ce qu'aucun test hors ligne ne
 * peut verifier : que les entites JPA correspondent aux tables que Flyway
 * cree.
 *
 * <p>Il est volontairement <strong>conditionne</strong> a la presence de
 * {@code MATCHMYCV_DB_URL}. La lecon tiree des tests de migration vaut ici :
 * un test qui exige un conteneur finit par ne plus tourner, donc tout ce qui
 * peut etre verifie sans base l'est ailleurs, et seul ce qui demande vraiment
 * PostgreSQL atterrit ici.
 *
 * <p>Ce qui le rend utile tient a {@code spring.jpa.hibernate.ddl-auto:
 * validate} : si une entite nommait une colonne absente, ou se trompait de
 * type, le contexte Spring ne demarrerait pas. Le test echouerait donc avant
 * la premiere assertion.
 */
@SpringBootTest
@EnabledIfEnvironmentVariable(named = "MATCHMYCV_DB_URL", matches = ".+")
class SchemaEtEntitesTest {

    @Autowired
    private JdbcTemplate jdbc;

    @Autowired
    private SkillRepository competences;

    @Autowired
    private JobRepository offres;

    @Test
    void le_contexte_demarre_donc_les_entites_correspondent_aux_migrations() {
        // Hibernate a valide les 9 tables au demarrage. Reste a prouver que
        // Flyway a bien joue les migrations du depot et non un schema vide.
        assertThat(competences.count())
                .as("les 231 competences de skills.yaml, chargees par V4")
                .isEqualTo(231L);
    }

    @Test
    void le_dictionnaire_garde_les_accents_et_les_caracteres_speciaux() {
        assertThat(competences.findById("csharp")).isPresent();
        assertThat(competences.findById("access-control"))
                .get()
                .extracting(c -> c.getLabel())
                .isEqualTo("Contrôle d'accès");
    }

    /**
     * Ce que ce test affirme ne depend PAS de ce que les autres ont laisse.
     *
     * <p>Il affirmait d'abord que le catalogue est vide, sur une base vierge.
     * C'etait un couplage a l'ordre des tests : des que le test d'identite charge
     * les sept offres de demonstration dans la meme base, l'affirmation tombe --
     * alors que rien n'est casse. Un test qui echoue parce qu'un autre a travaille
     * ne dit rien sur le code.
     *
     * <p>Ce qui compte, et qui est vrai dans les deux cas : la lecture par origine
     * ne rend QUE des offres publiees, et aucune offre du corpus n'existe en base
     * (R12).
     */
    @Test
    void le_catalogue_se_lit_par_origine_et_non_par_findAll() {
        List<Job> catalogue = offres.findByOriginOrderByExternalIdAsc("PUBLISHED");
        assertThat(catalogue).allSatisfy(offre ->
                assertThat(offre.getOrigin()).isEqualTo("PUBLISHED"));
        assertThat(offres.countByOrigin("CORPUS"))
                .as("aucune offre du corpus dans la base de l'application")
                .isZero();
        assertThat(offres.count())
                .as("toute offre en base vient du catalogue de demonstration")
                .isEqualTo(catalogue.size());
    }

    /**
     * La contrainte de similarite est controlee en lui soumettant les trois cas.
     *
     * <p>Elle a ete RELACHEE par {@code V6} : une competence MISSING peut porter
     * la similarite mesuree, parce que le moteur gele la rend quand elle est sous
     * tau -- `ci-cd` a 0,2973, constate le 2026-12-06 en executant le moteur
     * contre PostgreSQL pour la premiere fois. La section 8 interdit le CREDIT
     * partiel sous le seuil, pas la tracabilite de la mesure.
     *
     * <p>Ce qui reste refuse est l'essentiel : une similarite sur EXACT ou ALIAS,
     * ou il n'y a aucun cosinus a mesurer -- m vaut 1 par identite d'identifiant
     * canonique, et un nombre y laisserait croire a une mesure de proximite.
     */
    @Test
    void la_contrainte_de_similarite_accepte_MISSING_et_refuse_EXACT() {
        Long cvId = jdbc.queryForObject(
                "INSERT INTO cvs (label, pdf_path, raw_text) VALUES "
                        + "('CV-CONTRAINTE', '/tmp/x.pdf', ?) RETURNING id",
                Long.class, "x".repeat(250));
        Long offreId = jdbc.queryForObject(
                "INSERT INTO jobs (external_id, title, company, description, "
                        + "offer_type, domain, origin) VALUES "
                        + "('JOB-999', 't', 'c', 'd', 'job', 'autre', 'PUBLISHED') "
                        + "RETURNING id", Long.class);
        Long matchId = jdbc.queryForObject(
                "INSERT INTO match_results (cv_id, job_id, score, score_skills, "
                        + "score_projects, score_education, score_global, config_version) "
                        + "VALUES (?, ?, 0.5, 0.5, 0.5, 0.5, 0.5, 'frozen-test') "
                        + "RETURNING id", Long.class, cvId, offreId);
        try {
            // MISSING avec sa similarite mesuree : accepte depuis V6.
            jdbc.update("INSERT INTO match_skill_results (match_id, job_skill, weight, "
                    + "label, similarity) VALUES (?, 'ci-cd', 2, 'MISSING', 0.2973)",
                    matchId);
            // MISSING sans similarite : accepte aussi, les deux sont legitimes.
            jdbc.update("INSERT INTO match_skill_results (match_id, job_skill, weight, "
                    + "label) VALUES (?, 'kafka', 2, 'MISSING')", matchId);
            // SEMANTIC sans similarite : toujours refuse.
            assertThat(refuse("INSERT INTO match_skill_results (match_id, job_skill, "
                    + "weight, label, cv_skill) VALUES (" + matchId
                    + ", 'api-development', 1, 'SEMANTIC', 'rest-api')"))
                    .as("SEMANTIC sans similarite n'explique pas son rapprochement")
                    .isTrue();
            // EXACT avec similarite : toujours refuse.
            assertThat(refuse("INSERT INTO match_skill_results (match_id, job_skill, "
                    + "weight, label, cv_skill, similarity) VALUES (" + matchId
                    + ", 'java', 2, 'EXACT', 'java', 0.94)"))
                    .as("un nombre a cote de EXACT laisserait croire a une mesure")
                    .isTrue();
        } finally {
            jdbc.update("DELETE FROM match_skill_results WHERE match_id = ?", matchId);
            jdbc.update("DELETE FROM match_results WHERE id = ?", matchId);
            jdbc.update("DELETE FROM jobs WHERE id = ?", offreId);
            jdbc.update("DELETE FROM cvs WHERE id = ?", cvId);
        }
    }

    private boolean refuse(String sql) {
        try {
            jdbc.update(sql);
            return false;
        } catch (org.springframework.dao.DataIntegrityViolationException attendu) {
            return true;
        }
    }
}

package tn.isimm.matchmycv.job;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;

import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;

/**
 * CHARGER DEUX FOIS DE SUITE : meme resultat, aucune erreur.
 *
 * <p>POURQUOI CE TEST EXISTE. Le javadoc de {@link ChargeurCatalogue} annoncait
 * « idempotent » depuis le premier jour, et ce n'etait pas vrai. Le premier vrai
 * {@code docker compose up} relance sur une base deja remplie, le 2026-12-06, a
 * echoue par {@code NonUniqueObjectException} sur {@code JobSkill} : le chargeur
 * vidait la collection puis recreait des lignes portant la MEME cle composite,
 * encore attachees a la session Hibernate dans le meme flush.
 *
 * <p>Ce n'est pas un defaut theorique. Une demonstration, c'est
 * {@code docker compose up} relance plusieurs fois, y compris le matin de la
 * soutenance ; si le rechargement plante sur une base remplie, la pile ne
 * redemarre pas devant le jury. D'ou l'ordre de priorite donne a ce point.
 *
 * <p>IL EXIGE POSTGRESQL ET LE MOTEUR GELE. Un depot simule n'insere jamais,
 * donc il ne peut pas voir une collision de cle -- c'est exactement la raison
 * pour laquelle les trois defauts du 2026-12-06 avaient traverse les tests du
 * jour precedent.
 */
@SpringBootTest
@EnabledIfEnvironmentVariable(named = "MATCHMYCV_DB_URL", matches = ".+")
@EnabledIfEnvironmentVariable(named = "MATCHMYCV_AI_URL", matches = ".+")
class ChargeurIdempotentTest {

    private static final Path CATALOGUE = Path.of("..", "database", "seeds", "jobs");

    @Autowired
    private ChargeurCatalogue chargeur;

    @Autowired
    private JdbcTemplate jdbc;

    @BeforeEach
    void table_rase() {
        jdbc.update("DELETE FROM match_skill_results");
        jdbc.update("DELETE FROM match_results");
        jdbc.update("DELETE FROM job_skills");
        jdbc.update("DELETE FROM jobs");
    }

    @Test
    void charger_deux_fois_de_suite_ne_leve_rien() {
        int premier = chargeur.charger(CATALOGUE);
        // C'EST CETTE LIGNE qui echouait, et nulle part ailleurs : la base n'est
        // plus vierge au second appel.
        assertThatCode(() -> chargeur.charger(CATALOGUE)).doesNotThrowAnyException();
        assertThat(chargeur.charger(CATALOGUE)).isEqualTo(premier);
    }

    @Test
    void le_catalogue_est_identique_apres_un_second_chargement() {
        chargeur.charger(CATALOGUE);
        List<Map<String, Object>> premier = etat();

        chargeur.charger(CATALOGUE);

        // Ni duplication, ni perte, ni permutation : l'etat observable est le
        // meme. Un chargeur qui ne planterait plus mais doublerait les lignes
        // serait tout aussi inutilisable.
        assertThat(etat()).isEqualTo(premier);
    }

    @Test
    void aucune_offre_n_est_dupliquee() {
        chargeur.charger(CATALOGUE);
        chargeur.charger(CATALOGUE);

        Integer offres = jdbc.queryForObject("SELECT count(*) FROM jobs", Integer.class);
        Integer identifiants = jdbc.queryForObject(
                "SELECT count(DISTINCT external_id) FROM jobs", Integer.class);
        assertThat(offres).isEqualTo(identifiants).isPositive();
    }

    /** Tout ce que le chargeur ecrit, dans un ordre stable. */
    private List<Map<String, Object>> etat() {
        return jdbc.queryForList("""
                SELECT j.external_id, j.title, j.company, j.offer_type, j.domain,
                       j.location, j.origin, s.skill_id, js.raw_term, js.requirement
                  FROM jobs j
                  LEFT JOIN job_skills js ON js.job_id = j.id
                  LEFT JOIN skills s ON s.skill_id = js.skill_id
                 ORDER BY j.external_id, s.skill_id
                """);
    }
}

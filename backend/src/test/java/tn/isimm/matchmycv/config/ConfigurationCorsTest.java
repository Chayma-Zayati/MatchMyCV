package tn.isimm.matchmycv.config;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.options;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import tn.isimm.matchmycv.job.JobController;
import tn.isimm.matchmycv.job.PublicationService;
import tn.isimm.matchmycv.repository.JobRepository;

/**
 * Le CORS de la section 27, verifie par une vraie requete preliminaire.
 *
 * <p>Les origines du test sont donnees par {@link TestPropertySource} et ne sont
 * PAS celles de {@code application.yml} : un test qui recopierait la liste reelle
 * passerait aussi bien si cette liste devenait un joker, puisqu'un joker autorise
 * ce qu'il enumere. En nommant une origine autorisee et une autre qui ne l'est
 * pas, l'echec devient possible.
 */
@WebMvcTest(JobController.class)
@TestPropertySource(properties = "matchmycv.cors-origins=http://autorisee.test, http://aussi.test")
class ConfigurationCorsTest {

    private static final String AUTORISEE = "http://autorisee.test";
    private static final String INCONNUE = "http://ailleurs.test";

    @Autowired
    private MockMvc mvc;

    @MockitoBean
    private JobRepository offres;

    /** Le controleur en a besoin pour exister ; le CORS ne l'appelle pas. */
    @MockitoBean
    private PublicationService publication;

    @Test
    void une_origine_autorisee_passe() throws Exception {
        mvc.perform(options("/api/jobs")
                        .header("Origin", AUTORISEE)
                        .header("Access-Control-Request-Method", "GET"))
                .andExpect(status().isOk())
                .andExpect(header().string("Access-Control-Allow-Origin", AUTORISEE));
    }

    /**
     * Et surtout : une autre est REFUSEE.
     *
     * <p>C'est la moitie du test qui compte. Sans elle, une configuration qui
     * autorise tout le monde passerait le cas precedent.
     */
    @Test
    void une_origine_inconnue_est_refusee() throws Exception {
        mvc.perform(options("/api/jobs")
                        .header("Origin", INCONNUE)
                        .header("Access-Control-Request-Method", "GET"))
                .andExpect(status().isForbidden())
                .andExpect(header().doesNotExist("Access-Control-Allow-Origin"));
    }

    /**
     * Les methodes d'ecriture que l'API n'a pas ne sont pas autorisees non plus.
     *
     * <p>Les huit endpoints de la section 17.2 sont tous en GET ou en POST : il
     * n'y a ni PUT, ni DELETE, ni PATCH, donc rien a autoriser.
     */
    @Test
    void seules_les_methodes_de_l_API_sont_autorisees() throws Exception {
        mvc.perform(options("/api/jobs")
                        .header("Origin", AUTORISEE)
                        .header("Access-Control-Request-Method", "DELETE"))
                .andExpect(status().isForbidden());
    }

    /** Le defaut n'est jamais un joker : le MVP n'a aucune authentification. */
    @Test
    void le_defaut_ne_contient_aucun_joker() {
        assertThat(ConfigurationCors.DEFAUT).doesNotContain("*");

        List<String> origines = new ConfigurationCors(ConfigurationCors.DEFAUT).origines();
        assertThat(origines).allSatisfy(origine -> assertThat(origine).startsWith("http://localhost"));
        assertThat(origines).hasSize(2);
    }

    /** Les espaces d'une liste ecrite a la main ne font pas echouer la lecture. */
    @Test
    void les_espaces_et_les_entrees_vides_sont_ignores() {
        assertThat(new ConfigurationCors(" http://un.test , , http://deux.test ").origines())
                .containsExactly("http://un.test", "http://deux.test");
    }
}

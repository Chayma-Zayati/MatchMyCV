package tn.isimm.matchmycv.config;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.servlet.MockMvc;
import org.yaml.snakeyaml.Yaml;

/**
 * La reponse de {@code GET /api/config} doit etre le FICHIER gele, et non des
 * valeurs qui lui ressemblent.
 *
 * <p>Meme controle que {@code DictionnaireEnBaseTest} pour la table
 * {@code skills}, et pour la meme raison : l'interface affiche tau et les
 * quatre poids, donc si cet endpoint derivait de {@code frozen.yaml}, le jury
 * lirait a l'ecran des chiffres que le moteur n'applique pas. Le test compare
 * donc la reponse HTTP au fichier lui-meme, champ par champ, sans aucune valeur
 * recopiee dans ce source -- une valeur recopiee ici serait une TROISIEME
 * source, et le test deviendrait le probleme qu'il doit empecher.
 *
 * <p>Aucune base, aucun moteur : le test tourne sans Docker.
 */
@WebMvcTest(ConfigController.class)
@Import(ConfigurationGelee.class)
class ConfigurationGeleeExposeeTest {

    private static final Path FIGEE = Path.of("..", "config", "frozen.yaml");

    @Autowired
    private MockMvc mvc;

    @SuppressWarnings("unchecked")
    private static Map<String, Object> fichier() throws Exception {
        try (InputStream flux = Files.newInputStream(FIGEE)) {
            return (Map<String, Object>) new Yaml().load(flux);
        }
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> sous(Map<String, Object> source, String... cles) {
        Map<String, Object> courant = source;
        for (String cle : cles) {
            courant = (Map<String, Object>) courant.get(cle);
        }
        return courant;
    }

    @Test
    void la_reponse_egale_le_fichier_gele_champ_par_champ() throws Exception {
        Map<String, Object> gele = fichier();
        Map<String, Object> poids = sous(gele, "matching", "weights");
        Map<String, Object> semantique = sous(gele, "matching", "semantic");
        Map<String, Object> modele = sous(gele, "matching", "embedding_model");

        mvc.perform(get("/api/config"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.configVersion").value(gele.get("config_version")))
                .andExpect(jsonPath("$.seuilSemantique").value(semantique.get("threshold")))
                .andExpect(jsonPath("$.poids.skills").value(poids.get("skills")))
                .andExpect(jsonPath("$.poids.projects").value(poids.get("projects")))
                .andExpect(jsonPath("$.poids.education").value(poids.get("education")))
                .andExpect(jsonPath("$.poids.global").value(poids.get("global")))
                .andExpect(jsonPath("$.modele.nom").value(modele.get("name")))
                .andExpect(jsonPath("$.modele.revision").value(modele.get("revision")));
    }

    /**
     * Les quatre poids somment a 1. Ce n'est pas une verification du fichier --
     * il est gele -- mais de la LECTURE : intervertir deux cles passerait les
     * egalites une a une si on les lisait mal, pas cette somme.
     */
    @Test
    void les_quatre_poids_somment_a_un() throws Exception {
        Map<String, Object> poids = sous(fichier(), "matching", "weights");
        double somme = poids.values().stream()
                .mapToDouble(valeur -> ((Number) valeur).doubleValue())
                .sum();
        assertThat(somme).isCloseTo(1.0, org.assertj.core.data.Offset.offset(1e-9));
    }

    /**
     * Ce que l'endpoint NE DOIT PAS rendre.
     *
     * <p>{@code frozen.yaml} porte aussi les empreintes SHA-256 des fichiers de
     * donnees et une description de la machine du gel. Rien de secret, mais
     * rien d'utile a l'interface non plus : un endpoint public rend ce dont il
     * a besoin, et pas le fichier entier.
     */
    @Test
    void la_reponse_ne_rend_ni_empreintes_ni_chemin_de_fichier() throws Exception {
        String corps = mvc.perform(get("/api/config"))
                .andReturn().getResponse().getContentAsString();

        assertThat(corps).doesNotContain("data_fingerprints", "fingerprint", "empreinte");
        assertThat(corps).doesNotContain("frozen.yaml", "skills.yaml", "environment");
        // Aucun champ URL nulle part dans l'application (section 17.2).
        assertThat(corps.toLowerCase(java.util.Locale.ROOT)).doesNotContain("url", "http");
    }

    /**
     * Sans configuration gelee, l'application REFUSE DE DEMARRER.
     *
     * <p>L'alternative -- afficher « configuration inconnue » -- laisserait
     * tourner une demonstration dont personne ne pourrait dire quelle
     * configuration elle montre. FastAPI applique deja cette regle.
     */
    @Test
    void sans_le_fichier_gele_le_composant_refuse_de_se_construire() {
        assertThatThrownBy(() -> new ConfigurationGelee("../config/absent.yaml"))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("introuvable");
    }

    /** Un fichier present mais tronque est refuse aussi, en nommant la cle. */
    @Test
    void une_cle_manquante_est_refusee_en_la_nommant() throws Exception {
        Path tronque = Files.createTempFile("frozen-tronque", ".yaml");
        try {
            Files.writeString(tronque, "config_version: frozen-v1\n");
            assertThatThrownBy(() -> new ConfigurationGelee(tronque.toString()))
                    .isInstanceOf(IllegalStateException.class)
                    .hasMessageContaining("matching");
        } finally {
            Files.deleteIfExists(tronque);
        }
    }
}

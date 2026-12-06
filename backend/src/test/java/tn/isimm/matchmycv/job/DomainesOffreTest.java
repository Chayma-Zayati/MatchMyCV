package tn.isimm.matchmycv.job;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;

/**
 * La liste des domaines ne peut pas deriver du schema sans qu'un test le dise.
 *
 * <p>{@link DomainesOffre} recopie les douze valeurs de
 * {@code dataset/schema/job.schema.json} pour valider le domaine facultatif d'une
 * offre collee (D-043) -- domaine qui n'est jamais enregistre, donc qu'aucune
 * contrainte de base ne verifie. Une recopie sans controle serait une seconde
 * source de verite ; avec ce test, c'est un cache dont la peremption est bruyante.
 *
 * <p>Meme discipline que la table {@code skills} face a {@code skills.yaml} et que
 * le SQL face a {@code job.schema.json}. Le test tourne SANS Docker et sans base :
 * un test qui exige un conteneur finit par ne plus tourner.
 */
class DomainesOffreTest {

    private static final Path SCHEMA =
            Path.of("..", "dataset", "schema", "job.schema.json");

    @Test
    void les_douze_domaines_sont_exactement_ceux_du_schema() throws Exception {
        assertThat(DomainesOffre.VALEURS)
                .as("l'ordre aussi, pour qu'une difference se lise d'un coup d'oeil")
                .isEqualTo(domainesDuSchema());
    }

    /**
     * {@code autre} en fait partie, et ce n'est pas un oubli.
     *
     * <p>C'est un piege documente (section 36) : sa colonne vaut 0,0 pour les sept
     * domaines de formation, donc une offre classee {@code autre} donne
     * {@code S_education = 0} a tout le monde. Mais c'est une valeur LEGITIME du
     * schema -- {@code JOB-101} l'emploie a bon droit (D-042) -- et la refuser ici
     * empecherait de coller une offre que le catalogue accepte.
     */
    @Test
    void le_domaine_autre_est_admis_puisque_le_schema_l_admet() {
        assertThat(DomainesOffre.connu("autre")).isTrue();
    }

    @Test
    void une_faute_de_frappe_n_est_pas_reconnue() {
        // Le moteur rend S_education = 0 pour un domaine inconnu, exactement comme
        // pour un domaine absent : sans cette validation, « fullstak » passerait
        // pour une mesure.
        assertThat(DomainesOffre.connu("fullstak")).isFalse();
        assertThat(DomainesOffre.connu("Fullstack")).isFalse();
        assertThat(DomainesOffre.connu("")).isFalse();
    }

    private static List<String> domainesDuSchema() throws Exception {
        JsonNode doc = new ObjectMapper().readTree(Files.readString(SCHEMA));
        List<String> valeurs = new ArrayList<>();
        for (JsonNode valeur : doc.path("properties").path("domain").path("enum")) {
            valeurs.add(valeur.asText());
        }
        assertThat(valeurs).as("le schema doit porter l'enumeration").isNotEmpty();
        return valeurs;
    }
}

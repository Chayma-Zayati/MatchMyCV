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
 * Les quatre types d'opportunite ne peuvent pas deriver du schema en silence.
 *
 * <p>Meme discipline que {@link DomainesOffreTest} : {@link TypesOffre} recopie
 * l'enumeration de {@code dataset/schema/job.schema.json} pour valider le
 * formulaire de publication AVANT d'appeler le moteur, et ce test fait de la
 * recopie un cache dont la peremption est bruyante.
 *
 * <p>Il tourne SANS Docker et sans base : un test qui exige un conteneur finit
 * par ne plus tourner.
 */
class TypesOffreTest {

    private static final Path SCHEMA =
            Path.of("..", "dataset", "schema", "job.schema.json");

    @Test
    void les_quatre_types_sont_exactement_ceux_du_schema() throws Exception {
        assertThat(TypesOffre.VALEURS)
                .as("l'ordre aussi, pour qu'une difference se lise d'un coup d'oeil")
                .isEqualTo(typesDuSchema());
    }

    /**
     * Le produit accepte les quatre ; l'EVALUATION n'en voit qu'un.
     *
     * <p>La section 5.1 ouvre le catalogue aux stages, alternances et emplois de
     * tout niveau, tandis que le corpus scientifique est limite a
     * {@code internship} -- et {@code job.schema.json} refuse dans le corpus
     * toute offre qui ne soit pas {@code CORPUS} + {@code internship}. Les deux
     * perimetres sont volontairement differents (section 0.4), et ce test fixe
     * celui du produit pour qu'on ne le resserre pas par inadvertance.
     */
    @Test
    void le_produit_accepte_les_emplois_pas_seulement_les_stages() {
        assertThat(TypesOffre.connu("internship")).isTrue();
        assertThat(TypesOffre.connu("apprenticeship")).isTrue();
        assertThat(TypesOffre.connu("junior_job")).isTrue();
        assertThat(TypesOffre.connu("job")).isTrue();
    }

    @Test
    void une_faute_de_frappe_ou_une_autre_casse_n_est_pas_reconnue() {
        // Sans cette validation, la contrainte CHECK de V2 refuserait la valeur
        // au flush -- donc apres avoir fait travailler le moteur, et par une
        // erreur d'integrite qui ne nomme pas le champ.
        assertThat(TypesOffre.connu("stage")).isFalse();
        assertThat(TypesOffre.connu("Internship")).isFalse();
        assertThat(TypesOffre.connu("")).isFalse();
    }

    private static List<String> typesDuSchema() throws Exception {
        JsonNode doc = new ObjectMapper().readTree(Files.readString(SCHEMA));
        List<String> valeurs = new ArrayList<>();
        for (JsonNode valeur : doc.path("properties").path("offer_type").path("enum")) {
            valeurs.add(valeur.asText());
        }
        assertThat(valeurs).as("le schema doit porter l'enumeration").isNotEmpty();
        return valeurs;
    }
}

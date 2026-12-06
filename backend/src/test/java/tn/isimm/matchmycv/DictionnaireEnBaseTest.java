package tn.isimm.matchmycv;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.yaml.snakeyaml.Yaml;
import tn.isimm.matchmycv.domain.Skill;
import tn.isimm.matchmycv.repository.SkillRepository;

/**
 * La table {@code skills} doit etre le dictionnaire gele, et non une seconde
 * liste qui lui ressemble.
 *
 * <p>Pourquoi ce test existe : la table est remplie par la migration V4, du SQL
 * litteral. Rien n'empeche techniquement ce SQL de deriver du
 * {@code skills.yaml} que le moteur lit. Si cela arrivait, l'application
 * afficherait un libelle, une categorie ou une competence que le moteur evalue
 * ne connait pas -- deux listes, deux verites, et les chiffres du rapport ne
 * decriraient plus ce que le jury voit.
 *
 * <p>Le controle remonte donc jusqu'au bout de la chaine : il compare le
 * <strong>contenu de la base</strong> au <strong>fichier</strong>, apres avoir
 * verifie que ce fichier est bien celui du gel par son empreinte SHA-256 telle
 * que {@code frozen.yaml} l'a relevee. Un test qui lirait seulement le SQL
 * laisserait passer une migration jamais appliquee ou appliquee a moitie.
 */
@SpringBootTest
@EnabledIfEnvironmentVariable(named = "MATCHMYCV_DB_URL", matches = ".+")
class DictionnaireEnBaseTest {

    private static final Path RACINE = Path.of("..").toAbsolutePath().normalize();
    private static final String CHEMIN_DICTIONNAIRE = "ai-engine/data/skills.yaml";

    @Autowired
    private SkillRepository competences;

    /** Une competence du dictionnaire, telle que le fichier la decrit. */
    private record Attendue(String id, String label, String category, String escoUri) {
    }

    @Test
    void le_fichier_lu_est_bien_celui_du_gel() throws Exception {
        // Sans ce controle, le test comparerait la base a un dictionnaire
        // quelconque et ne dirait rien du moteur evalue.
        assertThat(empreinte(RACINE.resolve(CHEMIN_DICTIONNAIRE)))
                .as("SHA-256 de %s, a comparer a frozen.yaml", CHEMIN_DICTIONNAIRE)
                .isEqualTo(empreinteRelevee());
    }

    @Test
    void la_table_contient_exactement_les_competences_du_fichier_gele() throws Exception {
        Map<String, Attendue> attendues = dictionnaire();
        Map<String, Skill> enBase = competences.findAll().stream()
                .collect(Collectors.toMap(Skill::getSkillId, s -> s));

        assertThat(enBase.keySet())
                .as("ni competence en trop, ni competence manquante")
                .containsExactlyInAnyOrderElementsOf(attendues.keySet());

        // Les champs, et pas seulement les identifiants : un libelle recopie a
        // la main divergerait sans qu'aucun compte ne change.
        for (Attendue attendue : attendues.values()) {
            Skill trouvee = enBase.get(attendue.id());
            assertThat(trouvee.getLabel()).as("libelle de %s", attendue.id())
                    .isEqualTo(attendue.label());
            assertThat(trouvee.getCategory()).as("categorie de %s", attendue.id())
                    .isEqualTo(attendue.category());
            assertThat(trouvee.getEscoUri()).as("URI ESCO de %s", attendue.id())
                    .isEqualTo(attendue.escoUri());
        }
    }

    @Test
    void la_base_ne_stocke_aucun_alias() throws Exception {
        // La normalisation appartient au moteur gele (section 4). Un alias
        // stocke en base serait une seconde table de normalisation, qui
        // pourrait repondre autrement que le moteur.
        List<String> identifiants = competences.findAll().stream()
                .map(Skill::getSkillId)
                .toList();
        Map<String, Attendue> attendues = dictionnaire();
        assertThat(identifiants).allSatisfy(id ->
                assertThat(attendues).containsKey(id));
    }

    // -------------------------------------------------------------------------

    @SuppressWarnings("unchecked")
    private Map<String, Attendue> dictionnaire() throws IOException {
        Map<String, Object> doc;
        try (var flux = Files.newInputStream(RACINE.resolve(CHEMIN_DICTIONNAIRE))) {
            doc = new Yaml().load(flux);
        }
        Map<String, Attendue> resultat = new HashMap<>();
        for (Map<String, Object> entree : (List<Map<String, Object>>) doc.get("skills")) {
            String id = (String) entree.get("id");
            resultat.put(id, new Attendue(
                    id,
                    (String) entree.get("label"),
                    (String) entree.get("category"),
                    (String) entree.get("esco_uri")));
        }
        return resultat;
    }

    /** L'empreinte relevee au gel, lue dans frozen.yaml -- jamais recopiee ici. */
    @SuppressWarnings("unchecked")
    private String empreinteRelevee() throws IOException {
        Map<String, Object> doc;
        try (var flux = Files.newInputStream(RACINE.resolve("config/frozen.yaml"))) {
            doc = new Yaml().load(flux);
        }
        Map<String, String> empreintes =
                (Map<String, String>) doc.get("data_fingerprints");
        String relevee = empreintes.get(CHEMIN_DICTIONNAIRE);
        assertThat(relevee)
                .as("frozen.yaml doit relever l'empreinte de %s", CHEMIN_DICTIONNAIRE)
                .isNotNull();
        return relevee;
    }

    private String empreinte(Path fichier) throws IOException, NoSuchAlgorithmException {
        byte[] octets = Files.readAllBytes(fichier);
        byte[] resume = MessageDigest.getInstance("SHA-256").digest(octets);
        StringBuilder hexa = new StringBuilder();
        for (byte b : resume) {
            hexa.append(String.format("%02x", b));
        }
        return hexa.toString();
    }
}

package tn.isimm.matchmycv;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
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

    @Test
    void le_catalogue_se_lit_par_origine_et_non_par_findAll() {
        // Base vierge : le catalogue est vide, et surtout aucune offre du
        // corpus ne peut s'y trouver (R12).
        List<Job> catalogue = offres.findByOriginOrderByExternalIdAsc("PUBLISHED");
        assertThat(catalogue).isEmpty();
        assertThat(offres.countByOrigin("CORPUS"))
                .as("aucune offre du corpus dans la base de l'application")
                .isZero();
    }
}

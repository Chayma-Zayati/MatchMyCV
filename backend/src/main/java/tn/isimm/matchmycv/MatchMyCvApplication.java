package tn.isimm.matchmycv;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

/**
 * Point d'entree de l'API REST.
 *
 * <p>Spring Boot est, selon la section 15 du cahier des charges, le <em>seul
 * proprietaire des donnees</em> : FastAPI est sans etat et n'ouvre aucune
 * connexion a PostgreSQL. Aucune formule de score n'est recrite ici ; les
 * scores viennent du moteur gele, par HTTP.
 */
@SpringBootApplication
@ConfigurationPropertiesScan
public class MatchMyCvApplication {

    public static void main(String[] args) {
        SpringApplication.run(MatchMyCvApplication.class, args);
    }
}

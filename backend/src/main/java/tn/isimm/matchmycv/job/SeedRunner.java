package tn.isimm.matchmycv.job;

import java.nio.file.Path;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;

/**
 * Charge le catalogue, et seulement sur demande explicite.
 *
 * <p>Active par {@code --spring.profiles.active=seed} : un chargement
 * automatique a chaque demarrage appellerait le service d'IA sept fois pour
 * rien, et rendrait l'application dependante de sa presence pour demarrer.
 */
@Component
@Profile("seed")
public class SeedRunner implements ApplicationRunner {

    private final ChargeurCatalogue chargeur;
    private final Path dossier;

    public SeedRunner(ChargeurCatalogue chargeur,
                      @org.springframework.beans.factory.annotation.Value(
                              "${matchmycv.seeds:../database/seeds/jobs}") Path dossier) {
        this.chargeur = chargeur;
        this.dossier = dossier;
    }

    @Override
    public void run(ApplicationArguments args) {
        chargeur.charger(dossier);
    }
}

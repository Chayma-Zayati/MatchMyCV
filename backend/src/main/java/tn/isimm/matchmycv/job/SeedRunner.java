package tn.isimm.matchmycv.job;

import java.nio.file.Files;
import java.nio.file.Path;
import org.springframework.beans.factory.annotation.Value;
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
 *
 * <p><strong>LE CHEMIN EST CONVERTI ICI, PAS PAR SPRING.</strong> Le parametre
 * etait auparavant injecte directement en {@link Path}, et son defaut
 * {@code ../database/seeds/jobs} faisait echouer la creation du bean :
 * « The resource path [/../database/seeds/jobs] has been normalized to [null]
 * which is not valid ». Spring convertit une chaine vers {@code Path} en la
 * traitant comme un chemin de RESSOURCE, et un chemin de ressource qui remonte
 * au-dessus de la racine se normalise en {@code null}. L'application refusait
 * donc de demarrer avec le profil {@code seed}.
 *
 * <p>Le defaut, lui, etait JUSTE : c'est bien la conversion qui etait en cause.
 * Le defaut n'avait jamais ete exerce parce que le catalogue avait toujours ete
 * charge par des tests qui passent un chemin explicite -- d'ou
 * {@code SeedRunnerTest}, qui demarre le contexte SANS chemin, seule facon
 * d'empecher le defaut de se recreer.
 */
@Component
@Profile("seed")
public class SeedRunner implements ApplicationRunner {

    /** Relatif au dossier de travail : {@code backend/} en developpement. */
    static final String DEFAUT = "../database/seeds/jobs";

    private final ChargeurCatalogue chargeur;
    private final Path dossier;

    public SeedRunner(ChargeurCatalogue chargeur,
                      @Value("${matchmycv.seeds:" + DEFAUT + "}") String chemin) {
        this.chargeur = chargeur;
        this.dossier = resoudre(chemin);
    }

    /**
     * Le dossier, en absolu et normalise.
     *
     * <p>ECHOUE AU DEMARRAGE s'il est introuvable, et en le nommant. Le profil
     * {@code seed} n'a pas d'autre raison d'exister que ce chargement : demarrer
     * sans trouver le catalogue, puis echouer plus tard dans un
     * {@code ApplicationRunner}, donnerait un message plus loin de la cause. Le
     * dossier de travail est cite parce que le chemin est relatif, et que c'est
     * la premiere chose a verifier.
     */
    static Path resoudre(String chemin) {
        Path dossier = Path.of(chemin).toAbsolutePath().normalize();
        if (!Files.isDirectory(dossier)) {
            throw new IllegalStateException(
                    "catalogue introuvable : " + dossier
                            + " (demande : « " + chemin + " », dossier de travail : "
                            + Path.of("").toAbsolutePath() + ").\n"
                            + "Le profil `seed` ne sert qu'a charger le catalogue : sans le "
                            + "dossier, il n'y a rien a faire. Passer "
                            + "--matchmycv.seeds=<chemin> si l'application ne demarre pas "
                            + "depuis backend/.");
        }
        return dossier;
    }

    /** Visible pour les tests : ce que le bean a reellement resolu. */
    Path dossier() {
        return dossier;
    }

    @Override
    public void run(ApplicationArguments args) {
        chargeur.charger(dossier);
    }
}

package tn.isimm.matchmycv.config;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.yaml.snakeyaml.Yaml;

/**
 * La configuration gelee, lue dans {@code config/frozen.yaml} AU DEMARRAGE.
 *
 * <p>POURQUOI CE COMPOSANT EXISTE. L'interface doit afficher tau et les quatre
 * poids -- la barre laterale et la fenetre « Comment le score est calcule ».
 * Les ecrire dans le front creerait une SECONDE SOURCE a cote de
 * {@code frozen.yaml} : le jour ou l'une bouge, l'application annoncerait des
 * poids que le moteur n'applique pas, et le jury lirait des chiffres faux sans
 * qu'aucun test n'echoue. Meme raisonnement que pour le dictionnaire, ou
 * {@code V4} est GENEREE depuis {@code skills.yaml} plutot que recopiee.
 *
 * <p>CE QUE CE COMPOSANT NE FAIT PAS. Il ne calcule rien et ne configure rien :
 * c'est le moteur gele, derriere FastAPI, qui applique tau et les poids. Ces
 * valeurs ne servent ici qu'a ETRE AFFICHEES. Si Spring Boot s'en servait pour
 * un calcul, ce serait la « seconde implementation du score » que la section 15
 * interdit.
 *
 * <p>LE DEMARRAGE ECHOUE si le fichier est absent ou incomplet, et c'est voulu.
 * L'alternative -- afficher « configuration inconnue » -- laisserait tourner une
 * demonstration dont personne ne pourrait dire quelle configuration elle montre.
 * FastAPI refuse deja de demarrer sans la configuration gelee ; l'enveloppe REST
 * suit la meme regle.
 */
@Component
public class ConfigurationGelee {

    /** Ce que l'API rend. Aucun chemin de fichier, aucune empreinte. */
    public record Vue(
            String configVersion,
            double seuilSemantique,
            Poids poids,
            Modele modele) {
    }

    /** Les quatre poids de la section 9.6, jeu B depuis D-032. */
    public record Poids(double skills, double projects, double education, double global) {
    }

    /** Nom ET revision : la revision seule ne dit pas de quel modele il s'agit. */
    public record Modele(String nom, String revision) {
    }

    private final Vue vue;

    public ConfigurationGelee(
            @Value("${matchmycv.frozen-config:../config/frozen.yaml}") String chemin)
            throws IOException {
        this.vue = lire(Path.of(chemin));
    }

    public Vue vue() {
        return vue;
    }

    @SuppressWarnings("unchecked")
    private static Vue lire(Path fichier) throws IOException {
        if (!Files.isRegularFile(fichier)) {
            throw new IllegalStateException(
                    "Configuration gelee introuvable : " + fichier.toAbsolutePath()
                            + ". L'application refuse de demarrer sans elle (section 24).");
        }
        Map<String, Object> racine;
        try (InputStream flux = Files.newInputStream(fichier)) {
            racine = new Yaml().load(flux);
        }

        Map<String, Object> matching = (Map<String, Object>) exiger(racine, "matching");
        Map<String, Object> poids = (Map<String, Object>) exiger(matching, "weights");
        Map<String, Object> semantique = (Map<String, Object>) exiger(matching, "semantic");
        Map<String, Object> modele = (Map<String, Object>) exiger(matching, "embedding_model");

        return new Vue(
                String.valueOf(exiger(racine, "config_version")),
                nombre(semantique, "threshold"),
                new Poids(
                        nombre(poids, "skills"),
                        nombre(poids, "projects"),
                        nombre(poids, "education"),
                        nombre(poids, "global")),
                new Modele(
                        String.valueOf(exiger(modele, "name")),
                        String.valueOf(exiger(modele, "revision"))));
    }

    private static Object exiger(Map<String, Object> source, String cle) {
        Object valeur = source == null ? null : source.get(cle);
        if (valeur == null) {
            throw new IllegalStateException(
                    "Cle absente de la configuration gelee : " + cle
                            + ". Le fichier n'est pas celui du gel.");
        }
        return valeur;
    }

    private static double nombre(Map<String, Object> source, String cle) {
        return ((Number) exiger(source, cle)).doubleValue();
    }
}

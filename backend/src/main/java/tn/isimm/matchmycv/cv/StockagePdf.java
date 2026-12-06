package tn.isimm.matchmycv.cv;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

/**
 * Range les PDF televerses, hors du dossier servi (section 27).
 *
 * <p>Trois regles, toutes de la section 27 :
 * <ul>
 *   <li>le fichier est <strong>renomme</strong> par un identifiant opaque, donc
 *       le nom d'origine -- qui porte souvent le nom du candidat -- ne survit
 *       pas au televersement ;
 *   <li>il est ecrit <strong>hors de toute arborescence servie</strong> : aucun
 *       controleur ne rend un fichier, et le dossier est un volume Docker ;
 *   <li>l'extension est imposee, jamais reprise de l'entree : un nom fourni
 *       par le client ne doit pas decider du chemin ecrit sur le disque.
 * </ul>
 */
@Component
public class StockagePdf {

    private final Path dossier;

    public StockagePdf(@Value("${matchmycv.cv-storage}") Path dossier) {
        this.dossier = dossier;
    }

    /**
     * Ecrit le PDF et rend son chemin.
     *
     * @return le chemin absolu du fichier ecrit
     */
    public Path ranger(byte[] pdf) {
        try {
            Files.createDirectories(dossier);
            Path cible = dossier.resolve(UUID.randomUUID() + ".pdf");
            Files.write(cible, pdf);
            return cible;
        } catch (IOException erreur) {
            throw new IllegalStateException(
                    "impossible d'ecrire le PDF dans " + dossier, erreur);
        }
    }
}

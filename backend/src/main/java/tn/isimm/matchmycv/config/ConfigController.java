package tn.isimm.matchmycv.config;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * {@code GET /api/config} -- ce que l'interface a besoin de SAVOIR, pas de
 * calculer.
 *
 * <p>Un huitieme endpoint, alors que la section 17.2 en annonce sept. L'ecart
 * est assume et trace : il n'ajoute aucune fonction au produit, il EMPECHE une
 * duplication. Sans lui, tau et les quatre poids seraient ecrits en dur dans le
 * front, donc dans un second fichier qui pourrait diverger de
 * {@code frozen.yaml} -- exactement ce que la section 15 cherche a eviter quand
 * elle veut une seule implementation du score.
 *
 * <p>Il ne lit aucune donnee, n'en ecrit aucune, et ne touche pas a la base.
 */
@RestController
@RequestMapping("/api")
public class ConfigController {

    private final ConfigurationGelee configuration;

    public ConfigController(ConfigurationGelee configuration) {
        this.configuration = configuration;
    }

    @GetMapping("/config")
    public ConfigurationGelee.Vue consulter() {
        return configuration.vue();
    }
}

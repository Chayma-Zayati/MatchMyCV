package tn.isimm.matchmycv.config;

import java.util.Arrays;
import java.util.List;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.CorsRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/**
 * CORS limite au front, comme la section 27 l'exige.
 *
 * <p>POURQUOI CETTE CLASSE EXISTE ALORS QUE RIEN NE L'EXERCE EN PRODUCTION. Dans
 * les deux modes prevus, le navigateur ne voit qu'UNE SEULE ORIGINE : le serveur
 * de developpement de Vite relaie {@code /api} vers Spring Boot, et dans la pile
 * Docker Compose c'est nginx qui relaie. Le CORS ne se pose donc dans aucun des
 * deux. Mais la section 27 demande explicitement « CORS limite au frontend », et
 * une regle du cahier des charges qui n'existe nulle part dans le code est une
 * regle qu'on ne peut pas montrer. Elle couvre aussi le cas ou le front serait
 * servi depuis une autre origine -- par exemple {@code npm run dev} contre un
 * backend lance a la main, sans le proxy.
 *
 * <p>CE QU'ELLE NE FAIT PAS. Elle n'ouvre pas {@code *}. Spring Boot refuse de
 * toute facon {@code allowCredentials} avec un joker, mais la vraie raison est
 * ailleurs : le MVP n'a aucune authentification (section 27), donc une origine
 * autorisee est une origine qui peut lire et ecrire la base par l'API. La liste
 * reste courte, explicite, et configurable par
 * {@code MATCHMYCV_CORS_ORIGINS} -- jamais devinee a l'execution.
 *
 * <p>Aucun cookie, aucun jeton : {@code allowCredentials} reste a sa valeur par
 * defaut, qui est {@code false}. Il n'y a rien a transporter.
 */
@Configuration
public class ConfigurationCors implements WebMvcConfigurer {

    /**
     * Les origines autorisees. Defaut : le serveur de developpement de Vite et le
     * front servi par Compose. Les deux sont locaux -- le MVP n'est pas deploye
     * (section 27).
     */
    static final String DEFAUT = "http://localhost:5173,http://localhost:8081";

    private final List<String> origines;

    public ConfigurationCors(@Value("${matchmycv.cors-origins:" + DEFAUT + "}") String valeur) {
        this.origines = Arrays.stream(valeur.split(","))
                .map(String::trim)
                .filter(origine -> !origine.isEmpty())
                .toList();
    }

    List<String> origines() {
        return origines;
    }

    @Override
    public void addCorsMappings(CorsRegistry registre) {
        registre.addMapping("/api/**")
                .allowedOrigins(origines.toArray(String[]::new))
                // Les methodes reellement utilisees par les huit endpoints de la
                // section 17.2, et pas une de plus : il n'y a ni PUT, ni DELETE,
                // ni PATCH dans cette API.
                .allowedMethods("GET", "POST")
                .allowedHeaders("Content-Type")
                .maxAge(3600);
    }
}

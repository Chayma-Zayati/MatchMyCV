package tn.isimm.matchmycv.company;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Properties;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.config.YamlPropertiesFactoryBean;
import org.springframework.core.io.ClassPathResource;
import org.junit.jupiter.api.BeforeAll;

/**
 * LE COOKIE DE SESSION EST {@code HttpOnly} ET {@code SameSite=Strict} (D-052).
 *
 * <p>Sans authentification, le cookie de session EST la preuve de propriete
 * d'une offre. Les deux attributs ferment deux trous distincts :
 *
 * <ul>
 *   <li>{@code HttpOnly} : aucun script de la page ne peut LIRE le cookie, donc
 *       une injection de script ne peut pas l'exfiltrer. Le navigateur le joint
 *       seul a chaque requete, et {@code GET /api/companies/me} suffit au front
 *       pour savoir qui est connecte -- il n'a donc jamais besoin de le lire.
 *   <li>{@code SameSite=Strict} : le cookie n'est PAS joint a une requete venue
 *       d'un autre site, donc une page tierce ne peut pas faire publier une
 *       offre au nom d'une entreprise connectee. C'est la parade CSRF, et sans
 *       elle il faudrait un jeton anti-CSRF que ce MVP n'a pas.
 * </ul>
 *
 * <p><strong>CE QUE CE TEST VERIFIE, ET CE QU'IL NE VERIFIE PAS.</strong> Il lit
 * la CONFIGURATION, pas un en-tete {@code Set-Cookie} reellement emis : le
 * cookie de session est pose par le conteneur de servlets, que ni {@code MockMvc}
 * ni un test de tranche web ne font tourner. Le verifier ainsi est la meme
 * demarche que {@code contrastes.test.ts}, qui lit {@code index.css} : la valeur
 * n'est recopiee nulle part, donc un changement silencieux fait tomber le test.
 * Le controle de bout en bout, lui, se fait au navigateur a la demonstration.
 *
 * <p>{@code secure} est volontairement a {@code false} : la demonstration est en
 * HTTP sur {@code localhost}, et {@code true} empecherait le navigateur d'emettre
 * le cookie -- donc la connexion ne fonctionnerait pas du tout. Le test fige ce
 * choix pour qu'il reste un choix declare, et non un oubli : un deploiement en
 * HTTPS devrait le passer a {@code true}, et ce test le rappellera.
 */
class CookieDeSessionTest {

    private static Properties configuration;

    @BeforeAll
    static void lireApplicationYml() {
        YamlPropertiesFactoryBean lecteur = new YamlPropertiesFactoryBean();
        lecteur.setResources(new ClassPathResource("application.yml"));
        configuration = lecteur.getObject();
        assertThat(configuration).isNotNull();
    }

    private static String valeur(String cle) {
        return String.valueOf(configuration.get(cle));
    }

    @Test
    void le_cookie_de_session_est_http_only() {
        assertThat(valeur("server.servlet.session.cookie.http-only")).isEqualTo("true");
    }

    @Test
    void le_cookie_de_session_est_same_site_strict() {
        assertThat(valeur("server.servlet.session.cookie.same-site"))
                .isEqualToIgnoringCase("strict");
    }

    @Test
    void le_drapeau_secure_est_un_choix_declare_et_non_un_oubli() {
        // La cle EXISTE, et elle vaut false : « absente » et « a false » se
        // comportent pareil, mais seule la premiere serait un oubli.
        assertThat(configuration).containsKey("server.servlet.session.cookie.secure");
        assertThat(valeur("server.servlet.session.cookie.secure")).isEqualTo("false");
    }

    /** Une session qui ne finit jamais est une session volee qui ne finit jamais. */
    @Test
    void la_session_expire() {
        assertThat(valeur("server.servlet.session.timeout")).isNotBlank().isNotEqualTo("null");
    }
}

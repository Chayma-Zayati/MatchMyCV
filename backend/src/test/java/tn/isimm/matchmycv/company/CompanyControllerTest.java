package tn.isimm.matchmycv.company;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.test.web.servlet.MockMvc;
import tn.isimm.matchmycv.domain.Company;

/**
 * L'enveloppe HTTP de l'espace entreprise (D-052).
 *
 * <p>Le service est SIMULE : ce qui est verifie ici, ce sont les codes, la forme
 * des reponses, et surtout LA SESSION -- qu'elle s'ouvre, que son identifiant
 * change, qu'elle se detruise, et qu'aucune reponse ne porte d'empreinte de mot
 * de passe. Le hachage lui-meme est teste a part ({@code CompanyServiceTest}).
 */
@WebMvcTest(CompanyController.class)
class CompanyControllerTest {

    @Autowired
    private MockMvc mvc;

    @MockitoBean
    private CompanyService comptes;

    /**
     * Un compte avec un identifiant.
     *
     * <p>{@code Company} n'a AUCUN accesseur d'ecriture sur {@code id} -- c'est la
     * base qui le genere -- donc le test le pose par reflexion. C'est le prix a
     * payer pour que l'entite ne porte pas un setter dont la production n'a pas
     * besoin, et c'est le bon compromis : un setter public serait un chemin
     * d'ecriture reel, cette ligne ne vit que dans le test.
     */
    private static Company compte() {
        Company compte =
                new Company(
                        "contact@entreprise.tn",
                        "$2a$10$0123456789012345678901234567890123456789012345678901",
                        "Entreprise");
        ReflectionTestUtils.setField(compte, "id", 42L);
        return compte;
    }

    private static String json(String... paires) {
        return "{" + String.join(",", paires) + "}";
    }

    /** Inscription : 201, et la reponse ne porte AUCUNE trace du mot de passe. */
    @Test
    void l_inscription_rend_201_et_jamais_le_mot_de_passe() throws Exception {
        when(comptes.inscrire(any(), any(), any())).thenReturn(compte());

        String corps =
                mvc.perform(
                                post("/api/companies")
                                        .contentType(MediaType.APPLICATION_JSON)
                                        .content(
                                                json(
                                                        "\"email\":\"contact@entreprise.tn\"",
                                                        "\"motDePasse\":\"motdepasse123\"",
                                                        "\"nom\":\"Entreprise\"")))
                        .andExpect(status().isCreated())
                        .andExpect(jsonPath("$.id").value(42))
                        .andExpect(jsonPath("$.nom").value("Entreprise"))
                        .andReturn()
                        .getResponse()
                        .getContentAsString();

        assertThat(corps).doesNotContain("motdepasse").doesNotContain("$2a$").doesNotContain("Hash");
    }

    /**
     * HUIT CARACTERES, REFUSES A LA FRONTIERE -- et le service n'est meme pas
     * appele.
     *
     * <p>La seconde moitie de la regle (le service refuse aussi, pour l'appel qui
     * contournerait la validation) est tenue par {@code CompanyServiceTest}. Les
     * deux sont necessaires : celle-ci donne le message au formulaire, celle-la
     * ferme le contournement.
     */
    @Test
    void un_mot_de_passe_trop_court_est_refuse_sans_atteindre_le_service() throws Exception {
        mvc.perform(
                        post("/api/companies")
                                .contentType(MediaType.APPLICATION_JSON)
                                .content(
                                        json(
                                                "\"email\":\"contact@entreprise.tn\"",
                                                "\"motDePasse\":\"1234567\"",
                                                "\"nom\":\"Entreprise\"")))
                .andExpect(status().isBadRequest());

        verify(comptes, never()).inscrire(any(), any(), any());
    }

    /**
     * ADRESSE INCONNUE ET MOT DE PASSE FAUX : LA MEME REPONSE, AU CARACTERE PRES.
     *
     * <p>Le test compare les deux corps entre eux ET au message unique du
     * service. Comparer seulement le code aurait laisse passer deux messages
     * differents -- c'est-a-dire la fuite elle-meme.
     */
    @Test
    void une_adresse_inconnue_et_un_mot_de_passe_faux_rendent_la_meme_reponse() throws Exception {
        when(comptes.verifier(any(), any()))
                .thenThrow(new CompanyService.IdentifiantsRefuses());

        String inconnue = echecDeConnexion("inconnue@x.tn", "motdepasse123");
        String mauvais = echecDeConnexion("contact@entreprise.tn", "pasLeBonDuTout");

        // Horodatage retire : c'est le SEUL champ qui doive differer, et le
        // comparer ferait echouer le test pour une raison sans rapport. Tout le
        // reste du corps est compare en bloc, donc un champ ajoute un jour --
        // « compte inconnu », par exemple -- ferait tomber ce test.
        assertThat(sansHorodatage(inconnue))
                .isEqualTo(sansHorodatage(mauvais))
                .contains(CompanyService.IDENTIFIANTS_REFUSES);
        // Et la reponse ne nomme ni le champ fautif, ni l'existence du compte.
        assertThat(inconnue).doesNotContain("inconnue@x.tn").doesNotContain("introuvable");
    }

    private static String sansHorodatage(String corps) {
        return corps.replaceAll("\"timestamp\":\"[^\"]*\",?", "");
    }

    private String echecDeConnexion(String adresse, String motDePasse) throws Exception {
        return mvc.perform(
                        post("/api/sessions")
                                .contentType(MediaType.APPLICATION_JSON)
                                .content(
                                        json(
                                                "\"email\":\"" + adresse + "\"",
                                                "\"motDePasse\":\"" + motDePasse + "\"")))
                .andExpect(status().isUnauthorized())
                .andReturn()
                .getResponse()
                .getContentAsString();
    }

    /**
     * L'IDENTIFIANT DE SESSION CHANGE A LA CONNEXION -- parade a la fixation de
     * session.
     *
     * <p>Une session EXISTANTE est fournie, comme le ferait un identifiant depose
     * avant la connexion ; le test verifie que celui qui ressort n'est plus le
     * meme. Sans cette parade, un identifiant obtenu avant la connexion resterait
     * valable apres, donc authentifie.
     *
     * <p><strong>Controle par mutation</strong> : {@code changeSessionId()} retire
     * de {@code ouvrirSession}, ce test echoue en montrant deux identifiants
     * egaux ; les autres passent encore, donc c'est bien lui qui porte la regle.
     */
    @Test
    void la_connexion_change_l_identifiant_de_session() throws Exception {
        when(comptes.verifier(any(), any())).thenReturn(compte());
        MockHttpSession session = new MockHttpSession();
        String avant = session.getId();

        mvc.perform(
                        post("/api/sessions")
                                .session(session)
                                .contentType(MediaType.APPLICATION_JSON)
                                .content(
                                        json(
                                                "\"email\":\"contact@entreprise.tn\"",
                                                "\"motDePasse\":\"motdepasse123\"")))
                .andExpect(status().isOk());

        assertThat(session.getId()).isNotEqualTo(avant);
        assertThat(session.getAttribute(CompanyController.ATTRIBUT_SESSION)).isEqualTo(42L);
    }

    /** Sans session, « qui est connecte » rend 401 -- pas un corps vide. */
    @Test
    void sans_session_personne_n_est_connecte() throws Exception {
        mvc.perform(get("/api/companies/me")).andExpect(status().isUnauthorized());
    }

    /**
     * Une session QUI EXISTE mais ne porte pas d'entreprise ne vaut pas une
     * connexion.
     *
     * <p>Sans ce test, un garde qui se contenterait de {@code getSession() != null}
     * passerait -- or toute requete peut creer une session.
     */
    @Test
    void une_session_sans_attribut_ne_vaut_pas_une_connexion() throws Exception {
        mvc.perform(get("/api/companies/me").session(new MockHttpSession()))
                .andExpect(status().isUnauthorized());
    }

    /** Avec une session, « qui est connecte » rend le compte RELU en base. */
    @Test
    void avec_une_session_le_compte_est_relu_et_non_recopie_de_la_session() throws Exception {
        when(comptes.parIdentifiant(42L)).thenReturn(compte());
        MockHttpSession session = new MockHttpSession();
        session.setAttribute(CompanyController.ATTRIBUT_SESSION, 42L);

        mvc.perform(get("/api/companies/me").session(session))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.email").value("contact@entreprise.tn"));

        // La session ne portait que l'identifiant : le reste vient du depot.
        verify(comptes).parIdentifiant(42L);
    }

    /**
     * LA DECONNEXION DETRUIT LA SESSION COTE SERVEUR.
     *
     * <p>Effacer le cookie seul laisserait une session vivante, rejouable par
     * quiconque en tiendrait l'identifiant. Le test verifie l'invalidation du
     * cote du serveur, la ou elle a lieu.
     */
    @Test
    void la_deconnexion_invalide_la_session_cote_serveur() throws Exception {
        MockHttpSession session = new MockHttpSession();
        session.setAttribute(CompanyController.ATTRIBUT_SESSION, 42L);

        mvc.perform(delete("/api/sessions").session(session))
                .andExpect(status().isNoContent())
                .andExpect(content().string(""));

        assertThat(session.isInvalid()).isTrue();
    }

    /** Se deconnecter sans session est 204 aussi : idempotent, et sans aveu. */
    @Test
    void se_deconnecter_sans_session_reste_un_204() throws Exception {
        mvc.perform(delete("/api/sessions")).andExpect(status().isNoContent());
    }

    /** Une adresse deja prise est un 409, pas un 500 d'integrite. */
    @Test
    void une_adresse_deja_prise_rend_409() throws Exception {
        when(comptes.inscrire(any(), any(), any()))
                .thenThrow(new CompanyService.AdresseDejaPrise("contact@entreprise.tn"));

        mvc.perform(
                        post("/api/companies")
                                .contentType(MediaType.APPLICATION_JSON)
                                .content(
                                        json(
                                                "\"email\":\"contact@entreprise.tn\"",
                                                "\"motDePasse\":\"motdepasse123\"",
                                                "\"nom\":\"Entreprise\"")))
                .andExpect(status().isConflict());
    }
}

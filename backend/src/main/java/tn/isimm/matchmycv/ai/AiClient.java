package tn.isimm.matchmycv.ai;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.util.List;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.core.io.Resource;
import org.springframework.http.MediaType;
import org.springframework.boot.http.client.ClientHttpRequestFactoryBuilder;
import org.springframework.boot.http.client.ClientHttpRequestFactorySettings;
import org.springframework.http.client.ClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

/**
 * Le seul point de contact avec FastAPI.
 *
 * <p>Pourquoi un seul : la section 15 veut que Spring Boot soit le proprietaire
 * des donnees et que FastAPI reste sans etat. Si plusieurs services appelaient
 * l'IA chacun a sa facon, la regle d'identite de la section 17.1 -- meme CV,
 * meme texte d'offre, meme configuration, meme score -- ne serait plus
 * verifiable d'un seul endroit.
 *
 * <p>Ce client ne calcule rien. Il n'interprete pas un score, n'arrondit pas,
 * ne trie pas : il transporte. Toute arithmetique ici serait la seconde
 * implementation que la section 15 interdit.
 *
 * <p>Les delais sont explicites : sans eux, une requete peut attendre
 * indefiniment, et le critere « CV analyse en moins de 30 s » (section 29)
 * deviendrait invérifiable. Le premier appel reel est plus lent que les
 * suivants, le modele etant charge au demarrage du service d'IA.
 */
@Component
public class AiClient {

    private final RestClient rest;
    private final ObjectMapper json;

    public AiClient(AiProperties proprietes) {
        ClientHttpRequestFactory fabrique = ClientHttpRequestFactoryBuilder.detect()
                .build(ClientHttpRequestFactorySettings.defaults()
                        .withConnectTimeout(proprietes.timeout())
                        .withReadTimeout(proprietes.timeout()));
        this.rest = RestClient.builder()
                .baseUrl(proprietes.baseUrl())
                .requestFactory(fabrique)
                .build();
        this.json = new ObjectMapper();
    }

    /** L'etat du service d'IA, pour la demonstration et le diagnostic. */
    public AiContracts.HealthResponse sante() {
        return appeler("GET /health", () -> rest.get()
                .uri("/health")
                .retrieve()
                .body(AiContracts.HealthResponse.class));
    }

    /**
     * Extrait un CV a partir des octets de son PDF.
     *
     * @param pdf contenu du fichier
     * @param nomFichier nom transmis a FastAPI ; jamais celui d'origine, la
     *     section 27 imposant de renommer les televersements
     */
    public AiContracts.ExtractCvResponse extraireCv(byte[] pdf, String nomFichier) {
        MultiValueMap<String, Object> corps = new LinkedMultiValueMap<>();
        corps.add("file", fichier(pdf, nomFichier));
        return appeler("POST /ai/extract-cv", () -> rest.post()
                .uri("/ai/extract-cv")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(corps)
                .retrieve()
                .onStatus(code -> code.value() == 422, this::refus)
                .body(AiContracts.ExtractCvResponse.class));
    }

    /** Extrait les competences d'une offre, requises et souhaitees. */
    public AiContracts.ExtractJobResponse extraireOffre(String titre, String description) {
        AiContracts.ExtractJobRequest requete =
                new AiContracts.ExtractJobRequest(titre, description, true);
        return appeler("POST /ai/extract-job", () -> rest.post()
                .uri("/ai/extract-job")
                .contentType(MediaType.APPLICATION_JSON)
                .body(requete)
                .retrieve()
                .onStatus(code -> code.value() == 422, this::refus)
                .body(AiContracts.ExtractJobResponse.class));
    }

    /**
     * Classe des offres pour un CV, en un seul appel.
     *
     * <p>Un appel par offre donnerait les memes scores, mais le moteur encode
     * ses textes par lots : la section 31 note que la composition des lots
     * deplace les scores de 2 a 5·10⁻⁹. Un seul appel pour tout le catalogue
     * rend donc le classement reproductible a l'identique, ce que la section 7
     * exige.
     */
    public AiContracts.MatchResponse apparier(
            AiContracts.CvPayload cv, List<AiContracts.JobPayload> offres) {
        AiContracts.MatchRequest requete = new AiContracts.MatchRequest(cv, offres);
        return appeler("POST /ai/match", () -> rest.post()
                .uri("/ai/match")
                .contentType(MediaType.APPLICATION_JSON)
                .body(requete)
                .retrieve()
                .onStatus(code -> code.value() == 422, this::refus)
                .body(AiContracts.MatchResponse.class));
    }

    // -------------------------------------------------------------------------

    private static Resource fichier(byte[] contenu, String nom) {
        return new ByteArrayResource(contenu) {
            @Override
            public String getFilename() {
                return nom;
            }
        };
    }

    /**
     * Transforme un 422 de FastAPI en {@link AiRefus} portant son message.
     *
     * <p>Le message du moteur est repris tel quel : la section 6.1 veut « une
     * erreur claire », et la reecrire ici creerait deux textes a maintenir pour
     * un meme refus.
     */
    private void refus(org.springframework.http.HttpRequest requete,
                       org.springframework.http.client.ClientHttpResponse reponse)
            throws IOException {
        String corps = new String(reponse.getBody().readAllBytes(),
                java.nio.charset.StandardCharsets.UTF_8);
        throw new AiRefus(messageLisible(corps));
    }

    private String messageLisible(String corps) {
        try {
            JsonNode noeud = json.readTree(corps);
            JsonNode detail = noeud.get("detail");
            if (detail != null && detail.isTextual()) {
                return detail.asText();
            }
            if (detail != null) {
                return detail.toString();
            }
        } catch (IOException ignore) {
            // Corps illisible : on rend le texte brut plutot que rien.
        }
        return corps;
    }

    private <T> T appeler(String quoi, java.util.function.Supplier<T> appel) {
        try {
            T resultat = appel.get();
            if (resultat == null) {
                throw new AiIndisponible(quoi + " : le service d'IA a repondu un corps vide");
            }
            return resultat;
        } catch (AiRefus refus) {
            throw refus;
        } catch (RestClientException erreur) {
            throw new AiIndisponible(
                    quoi + " : le service d'IA est injoignable ou a echoue", erreur);
        }
    }
}

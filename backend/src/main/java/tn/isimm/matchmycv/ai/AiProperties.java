package tn.isimm.matchmycv.ai;

import java.time.Duration;
import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Ou joindre FastAPI, et combien de temps l'attendre.
 *
 * <p>L'URL par defaut est celle du service Docker Compose,
 * {@code http://ai:8000} : FastAPI reste sur le reseau interne et n'expose
 * aucun port (section 15).
 *
 * @param baseUrl racine du service d'IA
 * @param timeoutSeconds delai d'attente, lecture comme connexion
 */
@ConfigurationProperties(prefix = "matchmycv.ai")
public record AiProperties(String baseUrl, int timeoutSeconds) {

    public Duration timeout() {
        return Duration.ofSeconds(timeoutSeconds);
    }
}

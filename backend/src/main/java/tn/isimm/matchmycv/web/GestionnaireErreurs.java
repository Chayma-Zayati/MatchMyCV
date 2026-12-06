package tn.isimm.matchmycv.web;

import java.time.OffsetDateTime;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import tn.isimm.matchmycv.ai.AiIndisponible;
import tn.isimm.matchmycv.ai.AiRefus;
import tn.isimm.matchmycv.cv.CvService;

/**
 * Traduit les refus en reponses HTTP, avec un message lisible.
 *
 * <p>Le vocabulaire compte : la section 14 interdit « non eligible », «
 * candidature impossible », « rejete ». Les messages d'ici decrivent un
 * probleme de document ou de service, jamais un jugement sur un candidat.
 *
 * <p>Les messages venus du moteur sont repris <strong>tels quels</strong> : il
 * explique quoi faire (exporter depuis Word plutot que scanner, par exemple),
 * et les reecrire ferait deux textes a maintenir pour un meme refus.
 */
@RestControllerAdvice
public class GestionnaireErreurs {

    /** Le corps d'une reponse d'erreur. */
    public record Probleme(int status, String message, OffsetDateTime timestamp) {
        static Probleme de(HttpStatus code, String message) {
            return new Probleme(code.value(), message, OffsetDateTime.now());
        }
    }

    /**
     * Un parametre de requete refuse par sa contrainte : 400.
     *
     * <p>Sans ce traducteur, une {@code ConstraintViolationException} levee par
     * {@code @Validated} sur un {@code @RequestParam} remonte en 500 : le
     * serveur annoncerait une panne la ou l'entree est simplement invalide. Le
     * cas est reel -- c'est un libelle de CV non anonyme (section 27) qui l'a
     * mis au jour.
     */
    @ExceptionHandler(jakarta.validation.ConstraintViolationException.class)
    public ResponseEntity<Probleme> contrainteViolee(
            jakarta.validation.ConstraintViolationException erreur) {
        // Le message de la contrainte, sans le prefixe « televerser.libelle: »
        // qui nomme la methode Java : l'utilisatrice n'a pas a le lire.
        String message = erreur.getConstraintViolations().stream()
                .map(jakarta.validation.ConstraintViolation::getMessage)
                .reduce((a, b) -> a + " " + b)
                .orElse("Parametre invalide.");
        return reponse(HttpStatus.BAD_REQUEST, message);
    }

    /** Un PDF inexploitable ou une offre trop pauvre : 422, comme FastAPI. */
    @ExceptionHandler(AiRefus.class)
    public ResponseEntity<Probleme> refusDuMoteur(AiRefus erreur) {
        return reponse(HttpStatus.UNPROCESSABLE_ENTITY, erreur.getMessage());
    }

    /**
     * Le service d'IA est injoignable : 503, et non 500.
     *
     * <p>La distinction n'est pas cosmetique : 503 dit que le service
     * d'analyse est absent, donc qu'il faut le demarrer, alors qu'un 500
     * laisserait croire a un defaut de l'application.
     */
    @ExceptionHandler(AiIndisponible.class)
    public ResponseEntity<Probleme> iaInjoignable(AiIndisponible erreur) {
        return reponse(HttpStatus.SERVICE_UNAVAILABLE,
                "Le service d'analyse n'a pas repondu. " + erreur.getMessage());
    }

    @ExceptionHandler(CvService.CvIntrouvable.class)
    public ResponseEntity<Probleme> cvIntrouvable(CvService.CvIntrouvable erreur) {
        return reponse(HttpStatus.NOT_FOUND, erreur.getMessage());
    }

    @ExceptionHandler(CvService.LibelleDejaPris.class)
    public ResponseEntity<Probleme> libelleDejaPris(CvService.LibelleDejaPris erreur) {
        return reponse(HttpStatus.CONFLICT, erreur.getMessage());
    }

    /**
     * Les trois sources du dictionnaire ont diverge : 500, parce que c'est un
     * defaut de deploiement et non une faute de l'utilisatrice.
     */
    @ExceptionHandler(CvService.CompetenceHorsDictionnaire.class)
    public ResponseEntity<Probleme> dictionnaireDivergent(
            CvService.CompetenceHorsDictionnaire erreur) {
        return reponse(HttpStatus.INTERNAL_SERVER_ERROR, erreur.getMessage());
    }

    private static ResponseEntity<Probleme> reponse(HttpStatus code, String message) {
        return ResponseEntity.status(code).body(Probleme.de(code, message));
    }
}

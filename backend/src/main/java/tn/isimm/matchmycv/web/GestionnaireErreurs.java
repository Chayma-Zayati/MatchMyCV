package tn.isimm.matchmycv.web;

import java.time.OffsetDateTime;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import tn.isimm.matchmycv.ai.AiIndisponible;
import tn.isimm.matchmycv.ai.AiRefus;
import tn.isimm.matchmycv.company.CompanyService;
import tn.isimm.matchmycv.cv.CvService;
import tn.isimm.matchmycv.job.PublicationService;
import tn.isimm.matchmycv.match.AnalyseService;
import tn.isimm.matchmycv.match.MatchService;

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

    @ExceptionHandler(MatchService.MatchIntrouvable.class)
    public ResponseEntity<Probleme> matchIntrouvable(MatchService.MatchIntrouvable erreur) {
        return reponse(HttpStatus.NOT_FOUND, erreur.getMessage());
    }

    /**
     * 404 pour une offre inconnue ET pour une offre du corpus.
     *
     * <p>Les deux cas sont volontairement indistinguables de l'exterieur. Repondre
     * 403 pour une offre du corpus confirmerait qu'elle existe en base, alors que
     * R12 veut precisement qu'elle n'existe pas pour l'application.
     */
    @ExceptionHandler(MatchService.OffreIntrouvable.class)
    public ResponseEntity<Probleme> offreIntrouvable(MatchService.OffreIntrouvable erreur) {
        return reponse(HttpStatus.NOT_FOUND, erreur.getMessage());
    }

    /**
     * 409 et non 500 : la base est saine, c'est le catalogue qui n'a pas ete
     * charge. Le message dit quoi faire, parce que c'est le premier ecueil d'un
     * clone propre (section 25).
     */
    @ExceptionHandler(MatchService.CatalogueVide.class)
    public ResponseEntity<Probleme> catalogueVide(MatchService.CatalogueVide erreur) {
        return reponse(HttpStatus.CONFLICT, erreur.getMessage());
    }

    /** Domaine hors des douze valeurs du schema : 400, l'entree est fautive. */
    @ExceptionHandler(AnalyseService.DomaineInconnu.class)
    public ResponseEntity<Probleme> domaineInconnu(AnalyseService.DomaineInconnu erreur) {
        return reponse(HttpStatus.BAD_REQUEST, erreur.getMessage());
    }

    @ExceptionHandler(AnalyseService.TexteVide.class)
    public ResponseEntity<Probleme> texteVide(AnalyseService.TexteVide erreur) {
        return reponse(HttpStatus.BAD_REQUEST, erreur.getMessage());
    }

    /**
     * Type ou domaine hors des valeurs du schema a la publication : 400.
     *
     * <p>Sans ce handler, la contrainte {@code CHECK} de {@code V2} rendrait une
     * erreur d'integrite -- donc un 500 -- pour une faute de frappe dans un menu
     * deroulant. L'entree est fautive, le serveur va bien.
     */
    @ExceptionHandler(PublicationService.ChampInvalide.class)
    public ResponseEntity<Probleme> champInvalide(PublicationService.ChampInvalide erreur) {
        return reponse(HttpStatus.BAD_REQUEST, erreur.getMessage());
    }

    /**
     * Connexion refusee, ou requete sans session sur un endpoint qui en exige
     * une : 401, et TOUJOURS le meme message (D-052).
     *
     * <p>Les trois cas passent par ici et deviennent indistinguables -- adresse
     * inconnue, mot de passe faux, et absence de session. C'est voulu :
     * distinguer les deux premiers permettrait d'enumerer les entreprises
     * inscrites, en demandant simplement a l'application si telle adresse
     * existe.
     */
    @ExceptionHandler(CompanyService.IdentifiantsRefuses.class)
    public ResponseEntity<Probleme> identifiantsRefuses(
            CompanyService.IdentifiantsRefuses erreur) {
        return reponse(HttpStatus.UNAUTHORIZED, erreur.getMessage());
    }

    /**
     * Session qui designe un compte disparu : 401 et non 404. Rendre 404
     * laisserait croire que la connexion tient encore alors qu'elle ne vaut
     * plus rien.
     */
    @ExceptionHandler(CompanyService.CompteIntrouvable.class)
    public ResponseEntity<Probleme> compteIntrouvable(CompanyService.CompteIntrouvable erreur) {
        return reponse(HttpStatus.UNAUTHORIZED, erreur.getMessage());
    }

    /**
     * Adresse deja inscrite : 409, comme un libelle de CV deja pris. L'adresse
     * sert d'identifiant de connexion, elle ne peut pas servir deux fois.
     *
     * <p>Ce message-la, lui, N'EST PAS indifferencie, et c'est assume : une
     * inscription doit dire pourquoi elle echoue, sinon elle est inutilisable.
     * L'information divulguee est la meme dans les deux conceptions -- un
     * formulaire d'inscription dit toujours si une adresse est prise.
     */
    @ExceptionHandler(CompanyService.AdresseDejaPrise.class)
    public ResponseEntity<Probleme> adresseDejaPrise(CompanyService.AdresseDejaPrise erreur) {
        return reponse(HttpStatus.CONFLICT, erreur.getMessage());
    }

    /** Mot de passe sous les huit caracteres, verifie cote serveur : 400. */
    @ExceptionHandler(CompanyService.MotDePasseTropCourt.class)
    public ResponseEntity<Probleme> motDePasseTropCourt(
            CompanyService.MotDePasseTropCourt erreur) {
        return reponse(HttpStatus.BAD_REQUEST, erreur.getMessage());
    }

    /**
     * Corps de requete invalide : {@code cvId} absent, texte colle vide ou au-dela
     * des 20 000 caracteres de la section 17.2. 400, pas 500 -- l'entree est
     * fautive, le serveur va bien.
     */
    @ExceptionHandler(org.springframework.web.bind.MethodArgumentNotValidException.class)
    public ResponseEntity<Probleme> corpsInvalide(
            org.springframework.web.bind.MethodArgumentNotValidException erreur) {
        String details = erreur.getBindingResult().getFieldErrors().stream()
                .map(f -> f.getField() + " " + f.getDefaultMessage())
                .collect(java.util.stream.Collectors.joining(" ; "));
        return reponse(HttpStatus.BAD_REQUEST,
                details.isBlank() ? "Corps de requete invalide." : details);
    }

    private static ResponseEntity<Probleme> reponse(HttpStatus code, String message) {
        return ResponseEntity.status(code).body(Probleme.de(code, message));
    }
}

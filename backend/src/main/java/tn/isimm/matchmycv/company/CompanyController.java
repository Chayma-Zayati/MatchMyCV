package tn.isimm.matchmycv.company;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import tn.isimm.matchmycv.domain.Company;

/**
 * L'espace entreprise : inscription, connexion, deconnexion (D-052).
 *
 * <p>LA SESSION NE PORTE QU'UN IDENTIFIANT. Ni le nom, ni l'adresse, ni surtout
 * l'empreinte du mot de passe : tout le reste est relu en base a chaque requete.
 * Une session qui porterait une copie du compte continuerait d'afficher un nom
 * supprime, et surtout elle laisserait publier au nom d'un compte efface.
 *
 * <p>C'EST L'IDENTIFIANT DE LA SESSION QUI DESIGNE LE PUBLIEUR, JAMAIS LE CORPS
 * DE LA REQUETE. {@code POST /api/jobs} ne prend aucun champ d'entreprise
 * proprietaire ; s'il en prenait un, on publierait au nom de n'importe qui. Un
 * test verifie la FORME du record de publication, pour qu'un tel champ ajoute un
 * jour fasse echouer la suite avant que le trou n'existe -- exactement la
 * protection que D-050 a posee sur l'identifiant d'offre.
 */
@RestController
@RequestMapping("/api")
public class CompanyController {

    /** Le nom de l'attribut de session. Une seule ecriture, relue par le garde. */
    public static final String ATTRIBUT_SESSION = "matchmycv.entreprise";

    private final CompanyService comptes;

    public CompanyController(CompanyService comptes) {
        this.comptes = comptes;
    }

    /**
     * Inscription. 201, et le compte est connecte dans la foulee : demander de
     * se reconnecter juste apres s'etre inscrit n'apporte aucune securite et
     * perd la personne.
     *
     * <p>Le mot de passe n'est PAS rendu, et {@link EntrepriseVue} n'a aucun
     * champ pour le porter.
     */
    @PostMapping("/companies")
    @ResponseStatus(HttpStatus.CREATED)
    public EntrepriseVue inscrire(
            @Valid @RequestBody DemandeInscription demande, HttpServletRequest requete) {
        Company compte = comptes.inscrire(demande.email(), demande.motDePasse(), demande.nom());
        ouvrirSession(requete, compte);
        return vue(compte);
    }

    /**
     * Connexion. 200, et un echec rend 401 avec le message INDIFFERENCIE de
     * {@link CompanyService#IDENTIFIANTS_REFUSES} : adresse inconnue et mot de
     * passe faux se repondent exactement pareil, sans quoi on pourrait enumerer
     * les entreprises inscrites.
     */
    @PostMapping("/sessions")
    public EntrepriseVue connecter(
            @Valid @RequestBody DemandeConnexion demande, HttpServletRequest requete) {
        Company compte = comptes.verifier(demande.email(), demande.motDePasse());
        ouvrirSession(requete, compte);
        return vue(compte);
    }

    /**
     * Deconnexion. 204, et {@code invalidate()} detruit la session cote SERVEUR :
     * effacer le cookie seul laisserait une session vivante, reutilisable par
     * quiconque la rejouerait.
     *
     * <p>Idempotente : se deconnecter sans session connue rend 204 aussi. Un 401
     * ici n'apprendrait rien et compliquerait le front.
     */
    @DeleteMapping("/sessions")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void deconnecter(HttpServletRequest requete) {
        HttpSession session = requete.getSession(false);
        if (session != null) {
            session.invalidate();
        }
    }

    /**
     * Qui est connecte. C'est ce que le front interroge au chargement pour
     * garder l'ecran de publication -- et c'est pourquoi le cookie peut rester
     * {@code HttpOnly} : le navigateur le joint tout seul, le script n'a jamais
     * besoin de le lire.
     *
     * <p>Rend 401 si personne ne l'est. Pas 200 avec un corps vide : le front
     * distinguerait mal « pas connecte » de « reponse incomplete ».
     */
    @GetMapping("/companies/me")
    public EntrepriseVue courante(HttpServletRequest requete) {
        return vue(comptes.parIdentifiant(identifiantEnSession(requete)));
    }

    /**
     * Ouvre la session, et CHANGE SON IDENTIFIANT au passage.
     *
     * <p>{@code changeSessionId()} est la parade a la fixation de session : sans
     * lui, un identifiant de session obtenu AVANT la connexion -- par exemple
     * depose par un tiers -- resterait valable APRES, donc authentifie. Changer
     * l'identifiant au moment precis ou la session gagne des droits rend
     * l'ancien inutile.
     */
    private void ouvrirSession(HttpServletRequest requete, Company compte) {
        requete.getSession(true);
        requete.changeSessionId();
        requete.getSession().setAttribute(ATTRIBUT_SESSION, compte.getId());
    }

    /**
     * L'identifiant du compte connecte.
     *
     * @throws CompanyService.IdentifiantsRefuses s'il n'y a pas de session. Le
     *     meme type que l'echec de connexion, donc le meme 401 : une requete
     *     sans session et une requete mal authentifiee ne se distinguent pas.
     */
    public static Long identifiantEnSession(HttpServletRequest requete) {
        HttpSession session = requete.getSession(false);
        Object identifiant = session == null ? null : session.getAttribute(ATTRIBUT_SESSION);
        if (!(identifiant instanceof Long valeur)) {
            throw new CompanyService.IdentifiantsRefuses();
        }
        return valeur;
    }

    private static EntrepriseVue vue(Company compte) {
        return new EntrepriseVue(compte.getId(), compte.getEmail(), compte.getName());
    }

    /**
     * @param motDePasse au moins huit caracteres, et la regle est verifiee UNE
     *     SECONDE FOIS dans le service : cette annotation protege l'appel bien
     *     forme, le service protege contre l'appel qui contourne la validation.
     */
    public record DemandeInscription(
            @NotBlank @Email @Size(max = 200) String email,
            @NotBlank @Size(min = CompanyService.LONGUEUR_MINIMALE_MOT_DE_PASSE, max = 200)
                    String motDePasse,
            @NotBlank @Size(max = 200) String nom) {
    }

    /**
     * Pas de {@code @Size(min=...)} sur le mot de passe ici, et c'est delibere :
     * un refus de validation sur la LONGUEUR a la connexion dirait qu'aucun
     * compte ne peut porter un mot de passe court, donc renseignerait sur la
     * politique au lieu de rendre le message indifferencie.
     */
    public record DemandeConnexion(
            @NotBlank @Size(max = 200) String email,
            @NotBlank @Size(max = 200) String motDePasse) {
    }

    /** Aucun champ de mot de passe, par construction. */
    public record EntrepriseVue(Long id, String email, String nom) {
    }
}

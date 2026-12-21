package tn.isimm.matchmycv.company;

import java.util.Locale;
import java.util.UUID;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tn.isimm.matchmycv.domain.Company;
import tn.isimm.matchmycv.repository.CompanyRepository;

/**
 * Inscription et verification d'un compte entreprise (D-052).
 *
 * <p>C'EST LE SEUL ENDROIT OU UN MOT DE PASSE EST LU. Il y entre en clair, il en
 * ressort hache, et il n'est jamais journalise ni rendu dans une reponse.
 *
 * <p>QUATRE POINTS DE SECURITE SONT TENUS ICI PLUTOT QUE PROMIS, chacun avec son
 * test :
 *
 * <ol>
 *   <li><strong>BCrypt, pas un hachage maison.</strong> {@link BCryptPasswordEncoder}
 *       sale chaque empreinte et sa lenteur est deliberee : elle rend une
 *       attaque par dictionnaire couteuse. Un SHA-256 nu, rapide et sans sel, ne
 *       protegerait rien.
 *   <li><strong>Huit caracteres au minimum, verifies COTE SERVEUR.</strong> Une
 *       verification faite seulement dans le navigateur ne protege personne :
 *       elle se contourne avec une requete directe.
 *   <li><strong>Le meme message d'erreur pour une adresse inconnue et pour un
 *       mot de passe faux.</strong> Distinguer les deux dirait a un inconnu
 *       QUELLES entreprises sont inscrites -- une enumeration de comptes. Le
 *       message unique est {@link #IDENTIFIANTS_REFUSES}.
 *   <li><strong>Le hachage est calcule meme quand l'adresse est inconnue</strong>
 *       (voir {@link #verifier}). Sans cela, une reponse immediate trahirait
 *       l'absence du compte la ou une reponse lente trahirait sa presence : le
 *       message serait identique, le TEMPS ne le serait pas.
 * </ol>
 *
 * <p>Ce qui N'EST PAS fait, et qui est ecrit comme tel au rapport : aucune
 * verification d'adresse (la section 15 interdit toute requete sortante, donc
 * aucun courriel ne peut partir), aucune reinitialisation de mot de passe (meme
 * raison), aucune limitation du nombre de tentatives.
 */
@Service
public class CompanyService {

    /** La section 27 ne fixe aucune longueur ; huit est le minimum courant. */
    public static final int LONGUEUR_MINIMALE_MOT_DE_PASSE = 8;

    /**
     * LE MESSAGE UNIQUE DES DEUX ECHECS DE CONNEXION. Il ne dit jamais lequel
     * des deux champs est en cause -- c'est tout son interet.
     */
    public static final String IDENTIFIANTS_REFUSES =
            "Adresse ou mot de passe incorrect.";

    private final CompanyRepository comptes;
    private final PasswordEncoder encodeur = new BCryptPasswordEncoder();

    /**
     * Une empreinte BCrypt valide, d'un secret aleatoire qu'aucun compte ne
     * porte et que personne ne connait. Elle sert a faire travailler le
     * verificateur quand l'adresse est inconnue, pour que les deux echecs
     * coutent le meme temps.
     *
     * <p>Elle est CALCULEE et non ecrite en dur : une empreinte recopiee dans le
     * source pourrait etre mal formee -- et `matches` sur une empreinte invalide
     * sort immediatement, ce qui rendrait la protection inoperante sans que rien
     * ne le signale.
     */
    private final String empreinteFactice;

    public CompanyService(CompanyRepository comptes) {
        this.comptes = comptes;
        this.empreinteFactice = encodeur.encode(UUID.randomUUID().toString());
    }

    /**
     * Cree un compte. L'adresse est normalisee en minuscules AVANT le controle
     * d'unicite : sans cela, « Contact@X.tn » creerait un second compte pour la
     * meme entreprise et la contrainte de {@code V8} ferait echouer l'insertion
     * par un 500 au lieu d'un refus lisible.
     *
     * @throws AdresseDejaPrise si un compte porte deja cette adresse
     * @throws MotDePasseTropCourt si le mot de passe fait moins de huit
     *     caracteres
     */
    @Transactional
    public Company inscrire(String adresse, String motDePasse, String nom) {
        String normalisee = normaliser(adresse);
        if (motDePasse == null || motDePasse.length() < LONGUEUR_MINIMALE_MOT_DE_PASSE) {
            throw new MotDePasseTropCourt();
        }
        if (comptes.existsByEmail(normalisee)) {
            throw new AdresseDejaPrise(normalisee);
        }
        return comptes.save(new Company(normalisee, encodeur.encode(motDePasse), nom.trim()));
    }

    /**
     * Rend le compte si le couple est juste, et leve {@link IdentifiantsRefuses}
     * dans TOUS les autres cas -- adresse inconnue comme mot de passe faux.
     *
     * <p>Le branchement n'est pas une symetrie de facade : quand l'adresse est
     * inconnue, on verifie quand meme le mot de passe contre
     * {@code empreinteFactice}. BCrypt etant deliberement lent, une sortie
     * immediate sur « compte absent » rendrait les comptes existants
     * reconnaissables au chronometre, malgre un message identique.
     */
    @Transactional(readOnly = true)
    public Company verifier(String adresse, String motDePasse) {
        String normalisee = normaliser(adresse);
        Company compte = comptes.findByEmail(normalisee).orElse(null);
        String empreinte = compte == null ? empreinteFactice : compte.getPasswordHash();
        boolean juste = encodeur.matches(motDePasse == null ? "" : motDePasse, empreinte);
        if (compte == null || !juste) {
            throw new IdentifiantsRefuses();
        }
        return compte;
    }

    @Transactional(readOnly = true)
    public Company parIdentifiant(Long identifiant) {
        return comptes.findById(identifiant).orElseThrow(CompteIntrouvable::new);
    }

    private static String normaliser(String adresse) {
        return adresse == null ? "" : adresse.trim().toLowerCase(Locale.ROOT);
    }

    /** 409 : l'adresse sert d'identifiant, elle ne peut pas servir deux fois. */
    public static class AdresseDejaPrise extends RuntimeException {
        public AdresseDejaPrise(String adresse) {
            super("Un compte existe deja pour l'adresse " + adresse + ".");
        }
    }

    /** 400. Le message dit la regle, il ne reproche rien. */
    public static class MotDePasseTropCourt extends RuntimeException {
        public MotDePasseTropCourt() {
            super("Le mot de passe doit comporter au moins "
                    + LONGUEUR_MINIMALE_MOT_DE_PASSE + " caracteres.");
        }
    }

    /** 401, avec le message indifferencie. */
    public static class IdentifiantsRefuses extends RuntimeException {
        public IdentifiantsRefuses() {
            super(IDENTIFIANTS_REFUSES);
        }
    }

    /**
     * 401 aussi : une session qui designe un compte supprime n'est plus une
     * session valide. Rendre 404 laisserait croire que la connexion tient.
     */
    public static class CompteIntrouvable extends RuntimeException {
        public CompteIntrouvable() {
            super("Session expiree : reconnectez-vous.");
        }
    }
}

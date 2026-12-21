package tn.isimm.matchmycv.job;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.RestController;
import tn.isimm.matchmycv.company.CompanyController;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.repository.JobRepository;

/**
 * {@code GET} et {@code POST /api/jobs} : le catalogue de demonstration,
 * section 17.2.
 *
 * <p>{@code POST} EST LE PARCOURS 4 DE LA SECTION 17.1, ecrit le 2026-12-09
 * (D-050). Il etait specifie en P0 (section 28, « publication par formulaire »)
 * et compte parmi les sept endpoints de la section 17.2, mais il n'avait jamais
 * ete ecrit : la section 17.2 annoncait donc un endpoint absent, et D-044
 * affirmait a tort qu'il existait. L'ecrire referme cet ecart au lieu d'en creer
 * un, et sans ouvrir la porte aux comptes : la publication est
 * <strong>sans compte</strong>, comme la section 17.1 l'ecrit (« demonstration
 * locale »), et l'authentification reste hors perimetre M1 (section 28).
 *
 * <p>CLOISONNEMENT R12. La lecture passe par {@code findByOriginOrderByExternalIdAsc}
 * et non par {@code findAll} : une offre du corpus qui se retrouverait en base par
 * accident resterait invisible ici. Le cloisonnement ne depend donc pas de la
 * vigilance de l'appelant.
 *
 * <p>Les filtres de la section 18 -- type et domaine -- sont appliques APRES la
 * lecture par origine, jamais a sa place. La localisation n'est pas un filtre ici :
 * la section 14 en fait un filtre de catalogue, et la section 28 le met en P2.
 *
 * <p>Aucun champ d'URL n'est rendu : la colonne n'existe meme pas en base.
 */
@RestController
@RequestMapping("/api/jobs")
public class JobController {

    private static final String ORIGINE_CATALOGUE = "PUBLISHED";

    private final JobRepository offres;
    private final PublicationService publication;

    public JobController(JobRepository offres, PublicationService publication) {
        this.offres = offres;
        this.publication = publication;
    }

    /**
     * {@code readOnly} et transactionnel : {@code open-in-view} est desactive, et
     * les competences d'une offre sont chargees paresseusement. Sans transaction
     * ici, la lecture echouerait a la premiere offre -- ce que le test de
     * controleur ne verrait pas, puisqu'il simule le depot.
     */
    @Transactional(readOnly = true)
    @GetMapping
    public List<OffreVue> lister(
            @RequestParam(name = "type", required = false) String type,
            @RequestParam(name = "domain", required = false) String domaine) {
        return offres.findByOriginOrderByExternalIdAsc(ORIGINE_CATALOGUE).stream()
                .filter(offre -> type == null || type.equals(offre.getOfferType()))
                .filter(offre -> domaine == null || domaine.equals(offre.getDomain()))
                .map(JobController::vue)
                .toList();
    }

    /**
     * Publie une offre saisie au formulaire. Section 17.1, parcours 4.
     *
     * <p>201, et la reponse est une {@link OffreVue} -- exactement ce que
     * {@code GET /api/jobs} rendra pour cette offre. L'entreprise voit donc
     * aussitot CE QUE LE MOTEUR A COMPRIS de son texte : les competences
     * extraites, requises et souhaitees. C'est la contrepartie du refus
     * ci-dessous, et le seul moyen de corriger une annonce mal redigee.
     *
     * <p>CE QUI N'EST PAS DANS LA REQUETE, ET POURQUOI :
     * <ul>
     *   <li><strong>l'identifiant</strong> : genere par le serveur. Le recevoir
     *       permettrait d'ECRASER une offre existante -- l'upsert est idempotent
     *       par construction -- et, sans comptes, n'importe qui pourrait
     *       remplacer le contenu d'une autre entreprise ;
     *   <li><strong>l'origine</strong> : forcee a {@code PUBLISHED}. R12 devient
     *       structurel : aucune requete HTTP ne peut poser une offre du corpus
     *       en base ;
     *   <li><strong>une URL</strong> : la section 28 la met hors perimetre M1, la
     *       section 29 en fait un critere d'acceptation, et la colonne n'existe
     *       meme pas en base (D-049) ;
     *   <li><strong>les conditions</strong> : le module est abandonne (D-014), et
     *       la section 14 interdit de toute facon qu'elles touchent au score.
     * </ul>
     *
     * <p>UNE OFFRE DE MOINS DE 3 COMPETENCES EST REFUSEE (section 7.6), par un
     * 422 portant le message du moteur tel quel. Ce n'est pas une severite
     * gratuite : une offre dont rien n'est extrait recevrait
     * {@code S_skills = 0} pour tout le monde, donc figurerait dans le classement
     * sans qu'aucun score ne veuille dire quoi que ce soit. Cas reels mesures sur
     * le corpus : un poste de chef de projet senior, et un poste de relation
     * client intitule « informaticien ».
     */
    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public OffreVue publier(
            @Valid @RequestBody DemandePublication demande, HttpServletRequest requete) {
        // D-052 : 401 si personne n'est connecte, AVANT tout appel au moteur.
        // Extraire les competences d'une offre qu'on refusera ensuite ferait
        // travailler le moteur pour rien -- et renseignerait sur son
        // comportement sans etre authentifie.
        Long entrepriseId = CompanyController.identifiantEnSession(requete);
        return vue(publication.publier(new PublicationService.DonneesOffre(
                        demande.titre(),
                        demande.entreprise(),
                        demande.description(),
                        demande.type(),
                        demande.domaine(),
                        demande.localisation()),
                entrepriseId));
    }

    /**
     * @param type l'un des quatre {@code offer_type} du schema. La section 5.1
     *     l'ecrit : le type ne change JAMAIS le score.
     * @param domaine l'un des douze domaines du schema. Attention a
     *     {@code autre} : sa colonne vaut 0,0 pour les sept domaines de
     *     formation, donc une offre classee ainsi donne {@code S_education = 0} a
     *     tous les candidats (D-042). Valeur legitime, mais jamais par commodite.
     * @param description le texte de l'offre. Meme plafond que le texte colle de
     *     la section 17.2 : 20 000 caracteres. Le refus est une validation
     *     d'entree, pas une troncature silencieuse -- tronquer changerait les
     *     competences extraites sans le dire.
     * @param localisation facultative, et jamais une condition (section 14).
     */
    public record DemandePublication(
            @NotBlank @Size(max = 300) String titre,
            @Size(max = 200) String entreprise,
            @NotBlank @Size(max = 20_000) String description,
            @NotBlank String type,
            @NotBlank String domaine,
            @Size(max = 200) String localisation) {
    }

    private static OffreVue vue(Job offre) {
        return new OffreVue(
                offre.getId(),
                offre.getExternalId(),
                offre.getTitle(),
                offre.getCompany(),
                offre.getOfferType(),
                offre.getDomain(),
                offre.getLocation(),
                offre.getDescription(),
                offre.getSkills().stream()
                        .map(ligne -> new CompetenceOffreVue(
                                ligne.getSkill().getSkillId(),
                                ligne.getSkill().getLabel(),
                                ligne.getRawTerm(),
                                ligne.getRequirement()))
                        .toList());
    }

    /**
     * @param exigence {@code REQUIRED} ou {@code PREFERRED}. Le POIDS (2 ou 1)
     *     n'est pas rendu : il appartient a la configuration gelee et c'est le
     *     moteur qui l'applique (section 9.1).
     */
    public record CompetenceOffreVue(
            String competenceId, String libelle, String termeOffre, String exigence) {
    }

    public record OffreVue(
            Long id,
            String offreId,
            String titre,
            String entreprise,
            String type,
            String domaine,
            String localisation,
            String description,
            List<CompetenceOffreVue> competences) {
    }
}

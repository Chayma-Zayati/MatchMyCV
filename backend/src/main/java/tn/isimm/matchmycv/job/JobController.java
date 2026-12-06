package tn.isimm.matchmycv.job;

import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.RestController;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.repository.JobRepository;

/**
 * {@code GET /api/jobs} : le catalogue de demonstration, section 17.2.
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

    public JobController(JobRepository offres) {
        this.offres = offres;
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

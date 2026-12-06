package tn.isimm.matchmycv.match;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Les trois endpoints d'appariement de la section 17.2.
 *
 * <p>{@code POST /api/matches} couvre les deux premiers parcours de la section
 * 17.1 avec un seul endpoint, {@code jobId} etant optionnel. C'est la section
 * 17.2 qui le veut ainsi, et la raison est la regle d'identite : un classement et
 * la verification d'une offre seule doivent passer par le MEME calcul, sinon la
 * meme paire pourrait rendre deux scores selon la page d'ou on vient.
 */
@RestController
@RequestMapping("/api")
public class MatchController {

    private final MatchService matchs;
    private final AnalyseService analyses;

    public MatchController(MatchService matchs, AnalyseService analyses) {
        this.matchs = matchs;
        this.analyses = analyses;
    }

    /**
     * @param demande {@code jobId} absent : tout le catalogue est classe. D-040
     *     exige l'exhaustivite, donc il n'y a ni pagination ni plafond.
     */
    @PostMapping("/matches")
    public ResponseEntity<MatchDtos.ClassementVue> apparier(
            @Valid @RequestBody DemandeMatch demande) {
        return ResponseEntity.ok(matchs.classer(demande.cvId(), demande.jobId()));
    }

    @GetMapping("/matches/{id}")
    public MatchDtos.MatchVue consulter(@PathVariable Long id) {
        return matchs.consulter(id);
    }

    /**
     * Analyse ponctuelle. N'enregistre RIEN (section 17.1).
     *
     * <p>La reponse ne porte donc pas d'identifiant : il n'y a aucune ligne a
     * relire plus tard, et en rendre un laisserait croire le contraire.
     */
    @PostMapping("/analyses")
    public MatchDtos.MatchVue analyser(@Valid @RequestBody DemandeAnalyse demande) {
        return analyses.analyser(demande.cvId(), demande.jobText(), demande.domain());
    }

    /** @param jobId optionnel : {@code null} signifie « tout le catalogue ». */
    public record DemandeMatch(@NotNull Long cvId, Long jobId) {
    }

    /**
     * @param jobText le texte colle, limite a 20 000 caracteres par la section
     *     17.2. Le refus est une validation d'entree, pas une troncature
     *     silencieuse : tronquer changerait le score sans le dire.
     * @param domain FACULTATIF, l'un des douze domaines du schema (D-043). Fourni,
     *     la regle d'identite de la section 17.1 est exacte ; absent,
     *     {@code S_education} vaut 0 et la reponse porte
     *     {@code educationEvaluable = false}, a afficher « non evaluable : domaine
     *     non precise » et non comme un zero.
     */
    public record DemandeAnalyse(
            @NotNull Long cvId,
            @NotNull @Size(min = 1, max = AnalyseService.LONGUEUR_MAX) String jobText,
            String domain) {
    }
}

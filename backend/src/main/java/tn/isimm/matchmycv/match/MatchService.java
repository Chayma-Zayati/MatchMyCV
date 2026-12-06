package tn.isimm.matchmycv.match;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tn.isimm.matchmycv.ai.AiClient;
import tn.isimm.matchmycv.ai.AiContracts;
import tn.isimm.matchmycv.cv.CvService;
import tn.isimm.matchmycv.domain.Cv;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.domain.MatchResult;
import tn.isimm.matchmycv.domain.MatchSkillResult;
import tn.isimm.matchmycv.repository.CvRepository;
import tn.isimm.matchmycv.repository.JobRepository;
import tn.isimm.matchmycv.repository.MatchResultRepository;

/**
 * Les deux premiers parcours de la section 17.1 : classer le catalogue pour un
 * CV, et verifier une offre seule.
 *
 * <p>Spring Boot NE CALCULE RIEN. Il relit le CV et les offres, les passe au
 * moteur gele, et enregistre ce qui revient. Aucune formule de la section 9
 * n'apparait dans ce fichier -- la section 15 reserve le calcul a
 * {@code matching_engine}, et une seconde implementation donnerait deux scores
 * pour une meme paire.
 *
 * <p>UN SEUL APPEL POUR TOUT LE CATALOGUE. Ce n'est pas une optimisation :
 * l'encodeur met ses vecteurs en cache par texte et la composition des lots
 * passes a {@code encode} deplace les scores de 2 a 5e-9 (D-035). Un appel par
 * offre donnerait donc un classement qui depend du decoupage des appels.
 *
 * <p>CLOISONNEMENT R12. Seules les offres {@code PUBLISHED} sont apparies. Les 30
 * offres du corpus ne doivent jamais entrer dans l'application, et la verification
 * est faite ici meme pour une offre demandee par son identifiant -- sinon il
 * suffirait de connaitre une cle primaire pour noter une offre du corpus.
 */
@Service
public class MatchService {

    /** Section 16 : la colonne {@code origin} distingue le corpus du catalogue. */
    static final String ORIGINE_CATALOGUE = "PUBLISHED";

    private final AiClient ia;
    private final CvRepository cvs;
    private final JobRepository offres;
    private final MatchResultRepository resultats;
    private final ObjectMapper json = new ObjectMapper();

    public MatchService(AiClient ia, CvRepository cvs, JobRepository offres,
                        MatchResultRepository resultats) {
        this.ia = ia;
        this.cvs = cvs;
        this.offres = offres;
        this.resultats = resultats;
    }

    /**
     * Classe le catalogue pour un CV, ou evalue une seule offre.
     *
     * @param offreId {@code null} pour tout le catalogue. Le critere
     *     d'acceptation de la section 29, reformule par D-040, exige que le
     *     catalogue soit classe ENTIEREMENT, quel que soit son effectif : il n'y a
     *     donc ni pagination ni plafond ici.
     */
    @Transactional
    public MatchDtos.ClassementVue classer(Long cvId, Long offreId) {
        Cv cv = cvs.findById(cvId).orElseThrow(() -> new CvService.CvIntrouvable(cvId));
        List<Job> aApparier = offreId == null ? catalogue() : List.of(uneOffre(offreId));

        AiContracts.MatchResponse reponse = ia.apparier(
                Payloads.cv(cv, json),
                aApparier.stream().map(Payloads::offre).toList());

        Map<String, Job> parIdentifiant = new LinkedHashMap<>();
        for (Job offre : aApparier) {
            parIdentifiant.put(offre.getExternalId(), offre);
        }

        List<MatchDtos.MatchVue> vues = new ArrayList<>();
        for (AiContracts.MatchResult resultat : reponse.results()) {
            Job offre = parIdentifiant.get(resultat.jobId());
            if (offre == null) {
                throw new IllegalStateException(
                        "le moteur a rendu un resultat pour une offre non demandee : "
                                + resultat.jobId());
            }
            MatchResult ligne = enregistrer(cv, offre, resultat);
            // Une offre du catalogue porte toujours un domaine : la colonne est
            // NOT NULL (section 16) et le schema la contraint aux douze valeurs.
            vues.add(vue(ligne.getId(), offre, resultat, true, ligne.getCreatedAt()));
        }
        return new MatchDtos.ClassementVue(
                cv.getId(), cv.getLabel(), reponse.configVersion(), vues);
    }

    /** Relit un resultat deja calcule. Aucun appel au moteur : section 17.2. */
    @Transactional(readOnly = true)
    public MatchDtos.MatchVue consulter(Long id) {
        MatchResult ligne = resultats.findById(id)
                .orElseThrow(() -> new MatchIntrouvable(id));
        Job offre = ligne.getJob();
        List<MatchDtos.CompetenceResultatVue> competences = ligne.getSkills().stream()
                .map(detail -> new MatchDtos.CompetenceResultatVue(
                        detail.getJobSkill(),
                        detail.getWeight(),
                        detail.getLabel(),
                        detail.getCvSkill(),
                        detail.getCvTerm(),
                        detail.getSimilarity(),
                        chaines(detail.getEvidence()),
                        detail.getCvSectionReliable()))
                .toList();
        return new MatchDtos.MatchVue(
                ligne.getId(),
                offre.getExternalId(),
                offre.getTitle(),
                offre.getCompany(),
                offre.getOfferType(),
                offre.getDomain(),
                ligne.getScore(),
                (int) Math.round(100 * ligne.getScore()),
                new MatchDtos.SousScoresVue(
                        ligne.getScoreSkills(), ligne.getScoreProjects(),
                        ligne.getScoreEducation(), ligne.getScoreGlobal()),
                competences,
                List.of(),
                ligne.getConfigVersion(),
                // Relu depuis `match_results`, donc issu du catalogue : le
                // domaine etait connu. Une analyse ponctuelle n'ecrit rien, il
                // n'existe aucune ligne a relire pour elle.
                true,
                ligne.getCreatedAt());
    }

    // -------------------------------------------------------------------------

    private List<Job> catalogue() {
        List<Job> trouvees = offres.findByOriginOrderByExternalIdAsc(ORIGINE_CATALOGUE);
        if (trouvees.isEmpty()) {
            throw new CatalogueVide();
        }
        return trouvees;
    }

    private Job uneOffre(Long id) {
        Optional<Job> trouvee = offres.findById(id);
        Job offre = trouvee.orElseThrow(() -> new OffreIntrouvable(id));
        if (!ORIGINE_CATALOGUE.equals(offre.getOrigin())) {
            throw new OffreIntrouvable(id);
        }
        return offre;
    }

    /**
     * Enregistre ou met a jour la ligne de {@code match_results}.
     *
     * <p>L'unicite {@code (cv, job, config)} est une contrainte de la base
     * (section 16) : reclasser le catalogue ne doit pas accumuler une ligne de
     * plus a chaque fois. En mettant a jour, les lignes de detail sont REMPLACEES
     * et non completees -- une competence qui etait {@code MISSING} et devient
     * {@code ALIAS} ne doit pas apparaitre deux fois.
     */
    private MatchResult enregistrer(Cv cv, Job offre, AiContracts.MatchResult resultat) {
        MatchResult ligne = resultats
                .findByCvIdAndJobIdAndConfigVersion(
                        cv.getId(), offre.getId(), resultat.configVersion())
                .orElseGet(MatchResult::new);
        ligne.setCv(cv);
        ligne.setJob(offre);
        ligne.setScore(resultat.score());
        ligne.setScoreSkills(resultat.subscores().skills());
        ligne.setScoreProjects(resultat.subscores().projects());
        ligne.setScoreEducation(resultat.subscores().education());
        ligne.setScoreGlobal(resultat.subscores().globalScore());
        ligne.setConfigVersion(resultat.configVersion());

        ligne.getSkills().clear();
        for (AiContracts.SkillResult competence : resultat.skills()) {
            MatchSkillResult detail = new MatchSkillResult();
            detail.setJobSkill(competence.jobSkill());
            detail.setWeight(competence.weight());
            detail.setLabel(competence.label());
            detail.setCvSkill(competence.cvSkill());
            detail.setCvTerm(competence.cvTerm());
            detail.setSimilarity(competence.similarity());
            detail.setEvidence(enJson(
                    competence.evidence() == null ? List.of() : competence.evidence()));
            detail.setCvSectionReliable(competence.cvSectionReliable());
            ligne.addSkill(detail);
        }
        return resultats.save(ligne);
    }

    /**
     * @param educationEvaluable vrai des que le domaine de l'offre etait connu du
     *     moteur. Faux seulement pour une offre collee sans domaine (D-043).
     */
    static MatchDtos.MatchVue vue(Long id, Job offre, AiContracts.MatchResult resultat,
                                  boolean educationEvaluable,
                                  java.time.OffsetDateTime calculeLe) {
        return new MatchDtos.MatchVue(
                id,
                resultat.jobId(),
                offre == null ? null : offre.getTitle(),
                offre == null ? null : offre.getCompany(),
                offre == null ? null : offre.getOfferType(),
                offre == null ? null : offre.getDomain(),
                resultat.score(),
                resultat.percentage(),
                new MatchDtos.SousScoresVue(
                        resultat.subscores().skills(),
                        resultat.subscores().projects(),
                        resultat.subscores().education(),
                        resultat.subscores().globalScore()),
                resultat.skills().stream()
                        .map(competence -> new MatchDtos.CompetenceResultatVue(
                                competence.jobSkill(),
                                competence.weight(),
                                competence.label(),
                                competence.cvSkill(),
                                competence.cvTerm(),
                                competence.similarity(),
                                competence.evidence() == null
                                        ? List.of() : competence.evidence(),
                                competence.cvSectionReliable()))
                        .toList(),
                resultat.warnings() == null ? List.of() : resultat.warnings(),
                resultat.configVersion(),
                educationEvaluable,
                calculeLe);
    }

    private List<String> chaines(String jsonb) {
        try {
            return json.readerForListOf(String.class).readValue(jsonb);
        } catch (JsonProcessingException erreur) {
            throw new IllegalStateException("preuves illisibles en base", erreur);
        }
    }

    private String enJson(Object valeur) {
        try {
            return json.writeValueAsString(valeur);
        } catch (JsonProcessingException erreur) {
            throw new IllegalStateException("serialisation impossible", erreur);
        }
    }

    public static class MatchIntrouvable extends RuntimeException {
        public MatchIntrouvable(Long id) {
            super("Aucun resultat d'appariement d'identifiant " + id + ".");
        }
    }

    /** Une offre inconnue, ou une offre du corpus : indistinguables de dehors. */
    public static class OffreIntrouvable extends RuntimeException {
        public OffreIntrouvable(Long id) {
            super("Aucune offre du catalogue d'identifiant " + id + ".");
        }
    }

    public static class CatalogueVide extends RuntimeException {
        public CatalogueVide() {
            super("Le catalogue est vide : chargez les offres de demonstration "
                    + "avant de demander un classement.");
        }
    }
}

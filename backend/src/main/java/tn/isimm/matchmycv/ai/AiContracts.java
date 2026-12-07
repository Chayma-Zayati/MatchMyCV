package tn.isimm.matchmycv.ai;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

/**
 * Les contrats JSON de FastAPI, traduits en Java.
 *
 * <p>Un seul fichier, et non douze : c'est <strong>le</strong> contrat, miroir
 * litteral d'{@code ai-engine/app/schemas.py}. Les eparpiller inviterait a en
 * modifier un sans relire l'autre cote, ce qui est exactement le risque R9.
 *
 * <p>Ce que le contrat ne contient pas, deliberement : aucun champ URL
 * (section 17), aucun {@code gold_skills} ni {@code gold_conditions} (section
 * 6.3), et aucun poids de competence -- le moteur applique
 * {@code skill_weights} lui-meme, et Spring Boot ne doit jamais etre en
 * position de recalculer un score.
 *
 * <p>Les enregistrements Java ne serialisent que leurs composants, donc aucune
 * cle inattendue ne peut partir vers FastAPI, dont les schemas Pydantic
 * refusent tout champ inconnu.
 */
public final class AiContracts {

    private AiContracts() {
    }

    /** Ou et comment une competence a ete trouvee. Miroir de {@code skills.Preuve}. */
    public record Evidence(
            String term,
            String section,
            @JsonProperty("section_title") String sectionTitle,
            String excerpt,
            int position,
            @JsonProperty("section_reliable") boolean sectionReliable) {
    }

    public record CvSkill(
            @JsonProperty("skill_id") String skillId,
            List<String> terms,
            List<Evidence> evidence) {
    }

    public record JobSkill(
            @JsonProperty("skill_id") String skillId,
            String term,
            /** {@code REQUIRED} par defaut (section 7.6), {@code PREFERRED} sinon. */
            String requirement,
            List<Evidence> evidence) {
    }

    // --- POST /ai/extract-cv -------------------------------------------------

    public record ExtractCvResponse(
            @JsonProperty("raw_text") String rawText,
            List<CvSkill> skills,
            List<String> projects,
            @JsonProperty("education_domains") List<String> educationDomains,
            /**
             * Le texte de la section Formation, deja decoupe par le moteur.
             * Spring Boot ne redecoupe pas le CV : deux segmentations
             * pourraient repondre differemment, et la section 15 interdit
             * cette seconde implementation. N'entre dans aucun calcul.
             */
            @JsonProperty("education_text") String educationText,
            /**
             * A remonter jusqu'a l'interface : au test, 6 CV sur 12 sont
             * signales non fiables par le moteur. Les cacher donnerait une
             * fausse impression de surete.
             */
            List<String> warnings) {
    }

    // --- POST /ai/extract-job ------------------------------------------------

    public record ExtractJobRequest(
            String title,
            String description,
            @JsonProperty("require_minimum") boolean requireMinimum) {
    }

    public record ExtractJobResponse(List<JobSkill> skills, List<String> warnings) {
    }

    // --- POST /ai/match ------------------------------------------------------

    public record CvPayload(
            @JsonProperty("raw_text") String rawText,
            List<CvSkill> skills,
            List<String> projects,
            @JsonProperty("education_domains") List<String> educationDomains,
            List<String> warnings) {
    }

    public record JobPayload(
            String id,
            String title,
            String description,
            /** Absent : S_education vaut 0, comportement prevu (section 9.3). */
            String domain,
            List<JobSkill> skills) {
    }

    public record MatchRequest(CvPayload cv, List<JobPayload> jobs) {
    }

    public record SkillResult(
            @JsonProperty("job_skill") String jobSkill,
            int weight,
            /** {@code EXACT}, {@code ALIAS}, {@code SEMANTIC} ou {@code MISSING}. */
            String label,
            @JsonProperty("cv_skill") String cvSkill,
            @JsonProperty("cv_term") String cvTerm,
            /**
             * OBLIGATOIRE pour {@code SEMANTIC}, interdite pour {@code EXACT} et
             * {@code ALIAS}, FACULTATIVE pour {@code MISSING}. La description
             * precedente disait « pour SEMANTIC seulement, et jamais sous tau » :
             * elle etait fausse, et c'est la meme correction que dans
             * {@code schemas.py} et {@code MatchDtos}. Le moteur gele rend bien la
             * similarite mesuree SOUS tau (`ci-cd` a 0,2973) ; la section 8 interdit
             * le CREDIT partiel en dessous du seuil, pas la tracabilite de la mesure
             * (contrainte correspondante : migration V6).
             */
            Double similarity,
            List<String> evidence,
            /**
             * Faux quand au moins une preuve de la competence du CV vient d'une
             * section au decoupage incertain (D-028) ; {@code null} quand il n'y a
             * aucune competence du CV en face, donc pour tout {@code MISSING}.
             *
             * <p>CHAMP AJOUTE le 2026-12-06, rien n'a ete modifie ni retire. Le
             * moteur gele aplatit les preuves d'un resultat de matching en chaines
             * de caracteres, donc cette reserve arrivait sur
             * {@code /ai/extract-cv} et se perdait sur {@code /ai/match} :
             * l'interface ne pouvait pas poser le badge « section incertaine » par
             * competence qu'exige la section 18. L'enveloppe FastAPI la reconduit
             * depuis la MEME competence du CV que le moteur a appariee, celle que
             * {@code cvSkill} designe. Aucun score n'en depend.
             */
            @JsonProperty("cv_section_reliable") Boolean cvSectionReliable) {
    }

    public record Subscores(
            double skills,
            double projects,
            double education,
            /** {@code global} est un mot reserve en Python ; la cle JSON le reste. */
            @JsonProperty("global") double globalScore) {
    }

    public record MatchResult(
            @JsonProperty("job_id") String jobId,
            double score,
            int percentage,
            Subscores subscores,
            List<SkillResult> skills,
            /** Toujours vide : les conditions ne modifient jamais S_match (section 14). */
            List<String> conditions,
            @JsonProperty("config_version") String configVersion,
            List<String> warnings) {
    }

    public record MatchResponse(
            List<MatchResult> results,
            @JsonProperty("config_version") String configVersion) {
    }

    // --- GET /health ---------------------------------------------------------

    public record HealthResponse(
            String status,
            @JsonProperty("config_version") String configVersion,
            @JsonProperty("embedding_model") String embeddingModel,
            @JsonProperty("embedding_revision") String embeddingRevision,
            boolean frozen,
            /**
             * Empreinte du contenu de {@code ai-engine/} sur lequel l'image du
             * service a ete construite ; vide hors conteneur.
             *
             * <p>CHAMP AJOUTE le 2026-12-07, rien de modifie. Il existe parce
             * que le 2026-12-06 la suite a parle neuf heures durant a une image
             * perimee, et que l'echec a ete cherche dans le code avant de
             * l'etre dans l'environnement. {@code ImageAiAJourTest} compare
             * cette valeur a l'empreinte du depot. Aucun calcul n'en depend.
             */
            @JsonProperty("image_empreinte") String imageEmpreinte) {
    }
}

package tn.isimm.matchmycv.cv;

import java.time.OffsetDateTime;
import java.util.List;

/**
 * Ce que l'API rend pour un CV.
 *
 * <p>Ce qui n'y est PAS, deliberement : aucun niveau de maitrise -- la section
 * 13 l'interdit --, aucun score, et aucun chemin de fichier. Le chemin du PDF
 * est une donnee de serveur ; l'exposer inviterait a essayer de le telecharger,
 * alors que la section 27 veut ce fichier hors de portee.
 */
public final class CvDtos {

    private CvDtos() {
    }

    /** Une preuve, telle que le moteur l'a produite (section 7.5). */
    public record PreuveVue(
            String term,
            String section,
            String sectionTitle,
            String excerpt,
            int position,
            /**
             * Faux quand le decoupage en sections etait incertain. L'interface
             * doit alors presenter la section avec reserve, jamais comme une
             * certitude (section 13).
             */
            boolean sectionReliable) {
    }

    public record CompetenceVue(
            String skillId,
            String label,
            String category,
            /** Les ecritures rencontrees dans le CV, avant normalisation. */
            List<String> terms,
            List<PreuveVue> evidence) {
    }

    public record FormationVue(String degree, String fieldDomain) {
    }

    public record CvVue(
            Long id,
            String label,
            boolean synthetic,
            OffsetDateTime createdAt,
            List<CompetenceVue> skills,
            List<String> projects,
            List<FormationVue> education,
            /**
             * Les avertissements de segmentation du moteur. Remontes jusqu'ici
             * exprès : au test, 6 CV sur 12 sont signales non fiables, et les
             * taire donnerait une fausse impression de surete.
             */
            List<String> warnings) {
    }
}

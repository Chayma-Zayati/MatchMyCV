package tn.isimm.matchmycv.match;

import java.time.OffsetDateTime;
import java.util.List;

/**
 * Ce que l'interface recoit d'un appariement. Section 13.
 *
 * <p>CE QUI N'Y EST PAS, ET POURQUOI
 *
 * <p>Aucun niveau de maitrise. La section 13 l'interdit en propres termes
 * (« Java : 95 % ») : le moteur ne mesure pas un niveau, il constate une
 * presence et nomme sa preuve.
 *
 * <p>Aucune condition d'eligibilite, et le mot n'apparait pas. La section 14
 * interdit « non eligible », « candidature impossible », « rejete ». Le module de
 * conditions est d'ailleurs abandonne (D-014) ; la cle {@code conditions} du
 * contrat reste vide par construction, ce qui rend vrai SANS discipline le fait
 * qu'une condition ne modifie jamais {@code S_match}.
 *
 * <p>Aucun chemin de fichier, aucune donnee personnelle : un CV n'est designe que
 * par son libelle anonyme.
 */
public final class MatchDtos {

    private MatchDtos() {
    }

    /** Les quatre sous-scores de la section 9.6, jamais recomposes ici. */
    public record SousScoresVue(
            double skills,
            double projects,
            double education,
            double global) {
    }

    /**
     * Le sort d'une competence de l'offre.
     *
     * @param etiquette {@code EXACT}, {@code ALIAS}, {@code SEMANTIC} ou
     *     {@code MISSING} (section 8)
     * @param poids 2 pour une competence requise, 1 pour une souhaitee. Affiche
     *     parce que la section 13 veut « requises avant souhaitees » ; calcule par
     *     le moteur, jamais ici.
     * @param similarite OBLIGATOIRE pour {@code SEMANTIC}, interdite pour
     *     {@code EXACT} et {@code ALIAS} -- ou aucun cosinus n'est calcule --, et
     *     FACULTATIVE pour {@code MISSING}. Cette derniere ligne corrige une
     *     description qui disait « pour SEMANTIC seulement » : le moteur gele rend
     *     bien la similarite mesuree sous tau (`ci-cd` a 0,2973), et la section 8
     *     interdit le CREDIT partiel en dessous du seuil, pas la tracabilite de la
     *     mesure. Meme correction que dans {@code schemas.py}, meme cause que la
     *     contrainte relachee par {@code V6} : une regle ecrite d'apres une lecture
     *     du texte, pas d'apres une execution. L'interface ne doit JAMAIS la
     *     presenter comme un rapprochement : sous tau, il n'y a rien
     * @param sectionFiable faux si AU MOINS UNE preuve de la competence du CV
     *     vient d'une section au decoupage incertain (colonnes entrelacees,
     *     titre detache : D-028) ; {@code null} s'il n'y a aucune competence du
     *     CV en face, donc pour tout {@code MISSING} -- y ecrire {@code true}
     *     affirmerait une surete qu'on n'a pas mesuree. L'interface en fait le
     *     badge « section incertaine » qu'exige la section 18. CHAMP AJOUTE le
     *     2026-12-06 : le moteur gele aplatit les preuves d'un resultat en
     *     chaines de caracteres, donc la reserve arrivait sur
     *     {@code /ai/extract-cv} et se perdait sur {@code /ai/match} ;
     *     l'enveloppe FastAPI la reconduit depuis la competence du CV que
     *     {@code competenceCv} designe, et {@code V7} la persiste pour que
     *     {@code GET /api/matches/{id}} rende la meme chose que le classement.
     *     Aucun score n'en depend
     */
    public record CompetenceResultatVue(
            String competenceOffre,
            int poids,
            String etiquette,
            String competenceCv,
            String termeCv,
            Double similarite,
            List<String> preuves,
            Boolean sectionFiable) {
    }

    /**
     * Un score et son explication, pour une paire CV x offre.
     *
     * @param id identifiant de la ligne {@code match_results}, {@code null} pour
     *     une analyse ponctuelle -- qui n'enregistre rien (section 17.1)
     * @param score arrondi a quatre decimales par le moteur. Deux offres separees
     *     de moins de 5e-5 portent donc le meme nombre a l'ecran, alors que leur
     *     ORDRE est juste : le tri se fait sur les valeurs non arrondies, cote
     *     moteur (D-041). L'ecart consecutif le plus serre mesure au test vaut
     *     1,38e-5, donc le cas est reel.
     * @param versionConfiguration {@code frozen-v1}. Un score sans l'identifiant
     *     de la configuration qui l'a produit n'est pas interpretable (section 13).
     */
    /**
     * @param educationEvaluable faux UNIQUEMENT pour une offre collee sans
     *     domaine (D-043). {@code S_education} vaut alors 0 parce que la section
     *     9.3 le prevoit ainsi en l'absence de domaine, mais ce 0 n'est PAS une
     *     mesure : l'interface doit afficher « non evaluable : domaine non
     *     precise » et non un vrai zero. A distinguer du cas {@code autre}, ou le
     *     0 est une vraie mesure -- la colonne vaut 0,0 pour les sept domaines de
     *     formation (D-042) -- et doit s'afficher comme telle.
     */
    public record MatchVue(
            Long id,
            String offreId,
            String offreTitre,
            String offreEntreprise,
            String offreType,
            String offreDomaine,
            double score,
            int pourcentage,
            SousScoresVue sousScores,
            List<CompetenceResultatVue> competences,
            List<String> avertissements,
            String versionConfiguration,
            boolean educationEvaluable,
            OffsetDateTime calculeLe) {
    }

    /**
     * Le catalogue classe pour un CV.
     *
     * <p>L'ordre de la liste EST le classement : il vient du moteur, qui departage
     * les egalites par identifiant d'offre. Le retrier ici serait une seconde
     * implementation du classement, et deux executions pourraient differer.
     */
    public record ClassementVue(
            Long cvId,
            String cvLibelle,
            String versionConfiguration,
            List<MatchVue> resultats) {
    }
}

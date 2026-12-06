package tn.isimm.matchmycv.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

/**
 * Le detail d'une competence de l'offre dans un appariement : c'est ce qui
 * rend le score explicable (section 13).
 *
 * <p>{@code label} est l'une des quatre etiquettes de la cascade de la section
 * 8. La base impose leur coherence : {@code MISSING} sans competence du CV en
 * face, {@code SEMANTIC} avec une similarite et les trois autres sans. Une
 * similarite affichee pour un {@code EXACT} n'aurait aucun sens, puisque
 * m valant 1 par construction.
 */
@Entity
@Table(name = "match_skill_results")
public class MatchSkillResult {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "match_id", nullable = false)
    private MatchResult match;

    /** L'identifiant canonique de la competence attendue par l'offre. */
    @Column(name = "job_skill", nullable = false)
    private String jobSkill;

    /** 2 pour une competence requise, 1 pour une souhaitee (section 9.1). */
    @Column(nullable = false)
    private int weight;

    @Column(nullable = false)
    private String label;

    /** La competence du CV qui repond, nulle si {@code MISSING}. */
    @Column(name = "cv_skill")
    private String cvSkill;

    @Column(name = "cv_term")
    private String cvTerm;

    /**
     * OBLIGATOIRE pour {@code SEMANTIC}, interdite pour {@code EXACT} et
     * {@code ALIAS}, FACULTATIVE pour {@code MISSING} : sous tau, la similarite
     * est une mesure reelle, trop basse pour accorder du credit (section 8,
     * contrainte relachee par {@code V6}).
     */
    private Double similarity;

    /**
     * Faux si au moins une preuve de la competence du CV vient d'une section au
     * decoupage incertain (D-028) ; {@code null} si aucune competence du CV en
     * face, donc pour tout {@code MISSING}.
     *
     * <p>Persistee par {@code V7} et non seulement transportee :
     * {@code GET /api/matches/{id}} reconstruit sa reponse depuis cette table,
     * sans rappeler le moteur. Sans la colonne, le meme appariement porterait le
     * badge au sortir du classement et l'aurait perdu une fois relu.
     *
     * <p>Explication seulement (section 13) : aucun score n'en depend.
     */
    @Column(name = "cv_section_reliable")
    private Boolean cvSectionReliable;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(nullable = false)
    private String evidence = "[]";

    public Long getId() {
        return id;
    }

    public MatchResult getMatch() {
        return match;
    }

    public void setMatch(MatchResult match) {
        this.match = match;
    }

    public String getJobSkill() {
        return jobSkill;
    }

    public void setJobSkill(String jobSkill) {
        this.jobSkill = jobSkill;
    }

    public int getWeight() {
        return weight;
    }

    public void setWeight(int weight) {
        this.weight = weight;
    }

    public String getLabel() {
        return label;
    }

    public void setLabel(String label) {
        this.label = label;
    }

    public String getCvSkill() {
        return cvSkill;
    }

    public void setCvSkill(String cvSkill) {
        this.cvSkill = cvSkill;
    }

    public String getCvTerm() {
        return cvTerm;
    }

    public void setCvTerm(String cvTerm) {
        this.cvTerm = cvTerm;
    }

    public Double getSimilarity() {
        return similarity;
    }

    public void setSimilarity(Double similarity) {
        this.similarity = similarity;
    }

    public Boolean getCvSectionReliable() {
        return cvSectionReliable;
    }

    public void setCvSectionReliable(Boolean cvSectionReliable) {
        this.cvSectionReliable = cvSectionReliable;
    }

    public String getEvidence() {
        return evidence;
    }

    public void setEvidence(String evidence) {
        this.evidence = evidence;
    }
}

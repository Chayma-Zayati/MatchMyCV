package tn.isimm.matchmycv.domain;

import jakarta.persistence.Column;
import jakarta.persistence.EmbeddedId;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.MapsId;
import jakarta.persistence.Table;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

/**
 * Une competence reconnue dans un CV, avec ses preuves.
 *
 * <p>Les preuves sont stockees en JSON tel que FastAPI les transporte (D-041 :
 * preuves structurees, champ par champ). Elles restent une <em>chaine</em> cote
 * Java : l'enveloppe les a deja validees contre son schema Pydantic, et les
 * redecouper en objets JPA serait une seconde representation a maintenir. La
 * section 13 impose de n'afficher que des preuves presentes dans le CV ; c'est
 * le moteur qui les produit, pas la base.
 */
@Entity
@Table(name = "cv_skills")
public class CvSkill {

    @EmbeddedId
    private CvSkillId id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @MapsId("cvId")
    @JoinColumn(name = "cv_id", nullable = false)
    private Cv cv;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @MapsId("skillId")
    @JoinColumn(name = "skill_id", nullable = false)
    private Skill skill;

    /** Le terme tel qu'il est ecrit dans le CV, avant normalisation. */
    @Column(name = "raw_term")
    private String rawTerm;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(nullable = false)
    private String evidence = "[]";

    public CvSkillId getId() {
        return id;
    }

    public Cv getCv() {
        return cv;
    }

    public void setCv(Cv cv) {
        this.cv = cv;
    }

    public Skill getSkill() {
        return skill;
    }

    public void setSkill(Skill skill) {
        this.skill = skill;
    }

    public String getRawTerm() {
        return rawTerm;
    }

    public void setRawTerm(String rawTerm) {
        this.rawTerm = rawTerm;
    }

    public String getEvidence() {
        return evidence;
    }

    public void setEvidence(String evidence) {
        this.evidence = evidence;
    }
}

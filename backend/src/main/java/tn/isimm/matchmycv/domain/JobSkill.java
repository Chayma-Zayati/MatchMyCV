package tn.isimm.matchmycv.domain;

import jakarta.persistence.Column;
import jakarta.persistence.EmbeddedId;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.MapsId;
import jakarta.persistence.Table;

/**
 * Une competence attendue par une offre, requise ou souhaitee.
 *
 * <p>{@code requirement} vaut {@code REQUIRED} par defaut, comme la section
 * 7.6 l'impose pour un texte sans marqueur, et une competence portant les deux
 * marqueurs est comptee requise (D-018). La ponderation elle-meme
 * (2 contre 1) appartient au moteur gele, pas a la base.
 */
@Entity
@Table(name = "job_skills")
public class JobSkill {

    @EmbeddedId
    private JobSkillId id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @MapsId("jobId")
    @JoinColumn(name = "job_id", nullable = false)
    private Job job;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @MapsId("skillId")
    @JoinColumn(name = "skill_id", nullable = false)
    private Skill skill;

    @Column(name = "raw_term")
    private String rawTerm;

    @Column(nullable = false)
    private String requirement = "REQUIRED";

    public JobSkillId getId() {
        return id;
    }

    public Job getJob() {
        return job;
    }

    public void setJob(Job job) {
        this.job = job;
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

    public String getRequirement() {
        return requirement;
    }

    public void setRequirement(String requirement) {
        this.requirement = requirement;
    }
}

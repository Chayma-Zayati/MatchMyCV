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

    /**
     * INSTANCIEE DES LE DEPART, et ce n'est pas un detail de style.
     *
     * <p>Avec {@code @EmbeddedId} + {@code @MapsId}, c'est Hibernate qui ecrit
     * les deux parties de la cle au flush, a partir des entites associees. Il
     * ecrit DANS l'objet trouve sur ce champ : s'il est nul, l'ecriture echoue
     * sur un {@code NullPointerException} enveloppe dans un
     * « Could not set value of type [java.lang.Long] », message qui ne nomme pas
     * la vraie cause.
     *
     * <p>Le defaut ne pouvait pas se voir avant d'ecrire pour de bon en base :
     * un depot simule n'insere jamais, et les tests de controleur s'arretent
     * avant la persistance. C'est le test d'identite de la section 17.1, premier
     * a charger le catalogue dans PostgreSQL, qui l'a trouve -- sur {@code job_skills}
     * d'abord, mais {@code cv_skills} portait exactement le meme defaut.
     */
    @EmbeddedId
    private JobSkillId id = new JobSkillId();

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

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
     * a charger le catalogue dans PostgreSQL, qui l'a trouve -- sur {@code cv_skills}
     * d'abord, mais {@code job_skills} portait exactement le meme defaut.
     */
    @EmbeddedId
    private CvSkillId id = new CvSkillId();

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

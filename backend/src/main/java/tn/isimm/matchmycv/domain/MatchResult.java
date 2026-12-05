package tn.isimm.matchmycv.domain;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.OneToMany;
import jakarta.persistence.Table;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * Le resultat d'un appariement, tel que le moteur gele l'a calcule.
 *
 * <p>Les quatre sous-scores ont chacun leur colonne (section 16) : les
 * rassembler en JSON interdirait de les trier ou de les moyenner en SQL.
 * {@code configVersion} est la version de configuration qui a produit ces
 * nombres, et l'unicite porte sur {@code (cv, job, config)} : changer de
 * configuration ne remplace pas un resultat, il en ajoute un.
 *
 * <p>Aucun score n'est calcule ici. Spring Boot ne fait que conserver ce que
 * FastAPI a renvoye (section 15).
 */
@Entity
@Table(name = "match_results")
public class MatchResult {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "cv_id", nullable = false)
    private Cv cv;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "job_id", nullable = false)
    private Job job;

    @Column(nullable = false)
    private double score;

    @Column(name = "score_skills", nullable = false)
    private double scoreSkills;

    @Column(name = "score_projects", nullable = false)
    private double scoreProjects;

    @Column(name = "score_education", nullable = false)
    private double scoreEducation;

    @Column(name = "score_global", nullable = false)
    private double scoreGlobal;

    @Column(name = "config_version", nullable = false)
    private String configVersion;

    @Column(name = "created_at", nullable = false, insertable = false, updatable = false)
    private OffsetDateTime createdAt;

    @OneToMany(mappedBy = "match", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<MatchSkillResult> skills = new ArrayList<>();

    public Long getId() {
        return id;
    }

    public Cv getCv() {
        return cv;
    }

    public void setCv(Cv cv) {
        this.cv = cv;
    }

    public Job getJob() {
        return job;
    }

    public void setJob(Job job) {
        this.job = job;
    }

    public double getScore() {
        return score;
    }

    public void setScore(double score) {
        this.score = score;
    }

    public double getScoreSkills() {
        return scoreSkills;
    }

    public void setScoreSkills(double scoreSkills) {
        this.scoreSkills = scoreSkills;
    }

    public double getScoreProjects() {
        return scoreProjects;
    }

    public void setScoreProjects(double scoreProjects) {
        this.scoreProjects = scoreProjects;
    }

    public double getScoreEducation() {
        return scoreEducation;
    }

    public void setScoreEducation(double scoreEducation) {
        this.scoreEducation = scoreEducation;
    }

    public double getScoreGlobal() {
        return scoreGlobal;
    }

    public void setScoreGlobal(double scoreGlobal) {
        this.scoreGlobal = scoreGlobal;
    }

    public String getConfigVersion() {
        return configVersion;
    }

    public void setConfigVersion(String configVersion) {
        this.configVersion = configVersion;
    }

    public OffsetDateTime getCreatedAt() {
        return createdAt;
    }

    public List<MatchSkillResult> getSkills() {
        return skills;
    }

    public void addSkill(MatchSkillResult detail) {
        detail.setMatch(this);
        skills.add(detail);
    }
}

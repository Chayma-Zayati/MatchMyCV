package tn.isimm.matchmycv.domain;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.OneToMany;
import jakarta.persistence.Table;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.List;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

/**
 * Un CV analyse. Le libelle est anonyme (section 16) : jamais le nom du
 * candidat.
 *
 * <p>La colonne {@code embedding vector(384)} existe en base mais n'est
 * <strong>pas</strong> mappee : le MVP classe exhaustivement et ne calcule
 * aucun vecteur persistant (section 16). La mapper imposerait un type
 * Hibernate pour pgvector, donc une dependance de plus pour une colonne
 * toujours nulle. Hibernate en mode {@code validate} ignore une colonne non
 * mappee.
 */
@Entity
@Table(name = "cvs")
public class Cv {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true)
    private String label;

    @Column(name = "pdf_path")
    private String pdfPath;

    /** Texte brut extrait du PDF. La base exige au moins 200 caracteres (section 6.1). */
    @Column(name = "raw_text", nullable = false)
    private String rawText;

    @Column(name = "is_synthetic", nullable = false)
    private boolean synthetic = true;

    @Column(name = "created_at", nullable = false, insertable = false, updatable = false)
    private OffsetDateTime createdAt;

    /**
     * Les avertissements de segmentation du moteur, en JSON tel qu'il les a
     * emis. Conserves parce qu'ils doivent remonter a l'interface a chaque
     * consultation, et non seulement au televersement (voir V5).
     */
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(nullable = false)
    private String warnings = "[]";

    @OneToMany(mappedBy = "cv", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<Project> projects = new ArrayList<>();

    @OneToMany(mappedBy = "cv", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<Education> education = new ArrayList<>();

    @OneToMany(mappedBy = "cv", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<CvSkill> skills = new ArrayList<>();

    public Long getId() {
        return id;
    }

    public String getLabel() {
        return label;
    }

    public void setLabel(String label) {
        this.label = label;
    }

    public String getPdfPath() {
        return pdfPath;
    }

    public void setPdfPath(String pdfPath) {
        this.pdfPath = pdfPath;
    }

    public String getRawText() {
        return rawText;
    }

    public void setRawText(String rawText) {
        this.rawText = rawText;
    }

    public boolean isSynthetic() {
        return synthetic;
    }

    public void setSynthetic(boolean synthetic) {
        this.synthetic = synthetic;
    }

    public OffsetDateTime getCreatedAt() {
        return createdAt;
    }

    public String getWarnings() {
        return warnings;
    }

    public void setWarnings(String warnings) {
        this.warnings = warnings;
    }

    public List<Project> getProjects() {
        return projects;
    }

    public List<Education> getEducation() {
        return education;
    }

    public List<CvSkill> getSkills() {
        return skills;
    }

    public void addProject(Project projet) {
        projet.setCv(this);
        projects.add(projet);
    }

    public void addEducation(Education formation) {
        formation.setCv(this);
        education.add(formation);
    }

    public void addSkill(CvSkill competence) {
        competence.setCv(this);
        skills.add(competence);
    }
}

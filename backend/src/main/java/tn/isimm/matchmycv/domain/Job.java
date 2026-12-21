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

/**
 * Une opportunite du catalogue.
 *
 * <p>Il n'y a <strong>aucun champ URL</strong> : la section 17 l'interdit au
 * formulaire comme au DTO, et {@code source_url} de la section 16 ne servait
 * qu'a la tracabilite du corpus. Or le corpus n'entre jamais dans
 * l'application (R12), donc la colonne n'est meme pas creee.
 *
 * <p>{@code origin} valant {@code CORPUS} ne doit jamais apparaitre ici : le
 * chargeur du catalogue refuse une offre du corpus, et un test le verifie.
 */
@Entity
@Table(name = "jobs")
public class Job {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /** L'identifiant lisible, {@code JOB-101} et suivants pour le catalogue. */
    @Column(name = "external_id", nullable = false, unique = true)
    private String externalId;

    @Column(nullable = false)
    private String title;

    private String company;

    @Column(nullable = false)
    private String description;

    @Column(name = "offer_type", nullable = false)
    private String offerType;

    @Column(nullable = false)
    private String domain;

    /** Filtre du catalogue en P2 ; jamais une condition, jamais dans le score. */
    private String location;

    @Column(nullable = false)
    private String origin = "PUBLISHED";

    @Column(name = "created_at", nullable = false, insertable = false, updatable = false)
    private OffsetDateTime createdAt;

    /**
     * L'entreprise qui a publie cette offre (D-052, colonne ajoutee par
     * {@code V8}).
     *
     * <p>NULLABLE, et ce n'est pas un relachement : les sept offres du catalogue
     * de demonstration ({@code JOB-101} a {@code JOB-107}) sont chargees par
     * script, sans compte, et n'ont donc aucun proprietaire. Leur en inventer un
     * serait faux. Une offre du CORPUS ne peut jamais en avoir -- la contrainte
     * {@code corpus_sans_proprietaire} de {@code V8} le rend structurel.
     *
     * <p>Une association {@code @ManyToOne} n'apporterait rien ici : on n'a
     * jamais besoin de l'entreprise a partir de l'offre, seulement de comparer
     * l'identifiant a celui de la session. Un identifiant nu evite un
     * chargement paresseux de plus sur un trajet -- le classement -- qui lit
     * toutes les offres.
     */
    @Column(name = "company_id")
    private Long companyId;

    @OneToMany(mappedBy = "job", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<JobSkill> skills = new ArrayList<>();

    public Long getId() {
        return id;
    }

    public String getExternalId() {
        return externalId;
    }

    public void setExternalId(String externalId) {
        this.externalId = externalId;
    }

    public String getTitle() {
        return title;
    }

    public void setTitle(String title) {
        this.title = title;
    }

    public String getCompany() {
        return company;
    }

    public void setCompany(String company) {
        this.company = company;
    }

    public String getDescription() {
        return description;
    }

    public void setDescription(String description) {
        this.description = description;
    }

    public String getOfferType() {
        return offerType;
    }

    public void setOfferType(String offerType) {
        this.offerType = offerType;
    }

    public String getDomain() {
        return domain;
    }

    public void setDomain(String domain) {
        this.domain = domain;
    }

    public String getLocation() {
        return location;
    }

    public void setLocation(String location) {
        this.location = location;
    }

    public String getOrigin() {
        return origin;
    }

    public void setOrigin(String origin) {
        this.origin = origin;
    }

    public OffsetDateTime getCreatedAt() {
        return createdAt;
    }

    public List<JobSkill> getSkills() {
        return skills;
    }

    public void addSkill(JobSkill competence) {
        competence.setJob(this);
        skills.add(competence);
    }

    public Long getCompanyId() {
        return companyId;
    }

    public void setCompanyId(Long companyId) {
        this.companyId = companyId;
    }
}

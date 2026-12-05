package tn.isimm.matchmycv.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

/**
 * Une competence du dictionnaire versionne.
 *
 * <p>La cle primaire est l'identifiant canonique (section 4), pas un entier
 * genere : c'est lui l'identite. La table est <strong>remplie par la migration
 * V4</strong>, elle-meme generee depuis {@code skills.yaml} ; l'application ne
 * cree jamais de competence. La section 15 l'exige : Spring Boot verifie
 * qu'une competence renvoyee par FastAPI appartient au dictionnaire avant de
 * l'enregistrer.
 *
 * <p>Les alias ne sont pas stockes : la normalisation appartient au moteur
 * gele, et deux sources de verite se contrediraient un jour.
 */
@Entity
@Table(name = "skills")
public class Skill {

    @Id
    @Column(name = "skill_id", nullable = false, updatable = false)
    private String skillId;

    @Column(nullable = false)
    private String label;

    @Column(nullable = false)
    private String category;

    @Column(name = "esco_uri")
    private String escoUri;

    public String getSkillId() {
        return skillId;
    }

    public void setSkillId(String skillId) {
        this.skillId = skillId;
    }

    public String getLabel() {
        return label;
    }

    public void setLabel(String label) {
        this.label = label;
    }

    public String getCategory() {
        return category;
    }

    public void setCategory(String category) {
        this.category = category;
    }

    public String getEscoUri() {
        return escoUri;
    }

    public void setEscoUri(String escoUri) {
        this.escoUri = escoUri;
    }
}

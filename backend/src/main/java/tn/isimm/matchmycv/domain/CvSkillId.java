package tn.isimm.matchmycv.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;
import java.io.Serializable;
import java.util.Objects;

/** Cle composite de {@code cv_skills} : une competence apparait une fois par CV. */
@Embeddable
public class CvSkillId implements Serializable {

    @Column(name = "cv_id")
    private Long cvId;

    @Column(name = "skill_id")
    private String skillId;

    protected CvSkillId() {
    }

    public CvSkillId(Long cvId, String skillId) {
        this.cvId = cvId;
        this.skillId = skillId;
    }

    public Long getCvId() {
        return cvId;
    }

    public String getSkillId() {
        return skillId;
    }

    @Override
    public boolean equals(Object autre) {
        if (this == autre) {
            return true;
        }
        if (!(autre instanceof CvSkillId id)) {
            return false;
        }
        return Objects.equals(cvId, id.cvId) && Objects.equals(skillId, id.skillId);
    }

    @Override
    public int hashCode() {
        return Objects.hash(cvId, skillId);
    }
}

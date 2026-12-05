package tn.isimm.matchmycv.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;
import java.io.Serializable;
import java.util.Objects;

/** Cle composite de {@code job_skills}. */
@Embeddable
public class JobSkillId implements Serializable {

    @Column(name = "job_id")
    private Long jobId;

    @Column(name = "skill_id")
    private String skillId;

    protected JobSkillId() {
    }

    public JobSkillId(Long jobId, String skillId) {
        this.jobId = jobId;
        this.skillId = skillId;
    }

    public Long getJobId() {
        return jobId;
    }

    public String getSkillId() {
        return skillId;
    }

    @Override
    public boolean equals(Object autre) {
        if (this == autre) {
            return true;
        }
        if (!(autre instanceof JobSkillId id)) {
            return false;
        }
        return Objects.equals(jobId, id.jobId) && Objects.equals(skillId, id.skillId);
    }

    @Override
    public int hashCode() {
        return Objects.hash(jobId, skillId);
    }
}

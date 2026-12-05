package tn.isimm.matchmycv.repository;

import java.util.Collection;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import tn.isimm.matchmycv.domain.Skill;

/**
 * Lecture seule en pratique : la table est remplie par la migration V4,
 * generee depuis {@code skills.yaml}. L'application n'ajoute pas de
 * competence, elle verifie que celles renvoyees par FastAPI existent deja
 * (section 15).
 */
public interface SkillRepository extends JpaRepository<Skill, String> {

    List<Skill> findBySkillIdIn(Collection<String> skillIds);
}

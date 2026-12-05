package tn.isimm.matchmycv.repository;

import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import tn.isimm.matchmycv.domain.MatchResult;

public interface MatchResultRepository extends JpaRepository<MatchResult, Long> {

    Optional<MatchResult> findByCvIdAndJobIdAndConfigVersion(Long cvId, Long jobId, String configVersion);

    /**
     * Le classement d'un CV, de la meilleure offre a la moins bonne. Les
     * egalites sont departagees par l'identifiant de l'offre, comme dans le
     * moteur : deux offres a 5e-5 pres portent le meme pourcentage a l'ecran
     * (D-041), mais leur ordre ne doit pas varier d'un appel a l'autre.
     */
    List<MatchResult> findByCvIdAndConfigVersionOrderByScoreDescJobIdAsc(Long cvId, String configVersion);
}

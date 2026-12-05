package tn.isimm.matchmycv.repository;

import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import tn.isimm.matchmycv.domain.Cv;

public interface CvRepository extends JpaRepository<Cv, Long> {

    Optional<Cv> findByLabel(String label);

    boolean existsByLabel(String label);
}

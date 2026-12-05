package tn.isimm.matchmycv.repository;

import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import tn.isimm.matchmycv.domain.Job;

public interface JobRepository extends JpaRepository<Job, Long> {

    Optional<Job> findByExternalId(String externalId);

    /**
     * Le catalogue, et lui seul. L'evaluation lit {@code CORPUS} par import
     * direct du moteur ; l'application ne doit jamais le voir (R12). Toutes les
     * lectures du catalogue passent par cette methode plutot que par
     * {@code findAll()}, pour que le cloisonnement ne depende pas de la
     * vigilance de l'appelant.
     */
    List<Job> findByOriginOrderByExternalIdAsc(String origin);

    long countByOrigin(String origin);
}

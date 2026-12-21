package tn.isimm.matchmycv.repository;

import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import tn.isimm.matchmycv.domain.Company;

/** Les comptes entreprise (D-052). */
public interface CompanyRepository extends JpaRepository<Company, Long> {

    /**
     * La recherche porte sur l'adresse en minuscules : c'est le service qui
     * normalise avant d'appeler, et la contrainte {@code email_en_minuscules} de
     * {@code V8} garantit que rien d'autre n'a pu entrer en base.
     */
    Optional<Company> findByEmail(String email);

    boolean existsByEmail(String email);
}

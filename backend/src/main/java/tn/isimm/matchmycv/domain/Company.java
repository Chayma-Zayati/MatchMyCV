package tn.isimm.matchmycv.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.OffsetDateTime;

/**
 * Un compte entreprise (D-052, migration {@code V8}).
 *
 * <p>LA TABLE NE S'APPELLE PAS {@code users}, et ce n'est pas un contournement
 * de la phrase de {@code V2} (« PAS DE TABLE {@code users}, et ce n'est pas un
 * oubli »). Il n'y a pas d'utilisateur au sens du produit : une candidate depose
 * son CV <strong>sans compte</strong> et rien ne change pour elle (section 18,
 * D-014). Le compte ne concerne que le parcours 4 de la section 17.1, la
 * publication d'une offre.
 *
 * <p>CE QU'UN COMPTE PROUVE : la <strong>propriete</strong>. Une offre
 * appartient a l'entreprise qui l'a publiee, et aucune autre ne peut l'ecraser
 * -- l'upsert etant idempotent, c'etait le trou que D-050 avait bouche en
 * refusant un identifiant dans la requete.
 *
 * <p>CE QU'IL NE PROUVE PAS : l'<strong>identite</strong>. L'inscription est
 * libre et l'adresse n'est jamais verifiee, parce que la section 15 interdit
 * toute requete sortante : aucun courriel de confirmation ne peut partir. La
 * limite de la section 31, « publication sans verification de l'entreprise »,
 * reste donc vraie mot pour mot.
 *
 * <p>Le mot de passe n'existe ici que HACHE. Il n'y a aucun accesseur qui rende
 * un mot de passe en clair, et la contrainte {@code mot_de_passe_hache} de
 * {@code V8} rend impossible d'en ecrire un dans la colonne, y compris par un
 * script.
 */
@Entity
@Table(name = "companies")
public class Company {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /**
     * Sert d'identifiant de connexion. Toujours stockee en minuscules -- la
     * contrainte {@code email_en_minuscules} le rend verifiable, sans quoi
     * « Contact@X.tn » et « contact@x.tn » seraient deux comptes distincts.
     */
    @Column(nullable = false, unique = true)
    private String email;

    @Column(name = "password_hash", nullable = false)
    private String passwordHash;

    @Column(nullable = false)
    private String name;

    @Column(name = "created_at", nullable = false, insertable = false, updatable = false)
    private OffsetDateTime createdAt;

    protected Company() {
    }

    public Company(String email, String passwordHash, String name) {
        this.email = email;
        this.passwordHash = passwordHash;
        this.name = name;
    }

    public Long getId() {
        return id;
    }

    public String getEmail() {
        return email;
    }

    public String getPasswordHash() {
        return passwordHash;
    }

    public String getName() {
        return name;
    }

    public OffsetDateTime getCreatedAt() {
        return createdAt;
    }
}

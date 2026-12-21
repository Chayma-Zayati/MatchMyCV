package tn.isimm.matchmycv.company;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;

import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;
import tn.isimm.matchmycv.domain.Company;
import tn.isimm.matchmycv.repository.CompanyRepository;

/**
 * Les quatre points de securite de D-052, verifies un par un.
 *
 * <p>NI BASE NI CONTEXTE SPRING : le depot est simule. Un test de hachage qui
 * exigerait PostgreSQL finirait par ne plus tourner sur l'hote, et c'est
 * precisement celui qu'on veut pouvoir lancer a tout moment.
 */
class CompanyServiceTest {

    private CompanyRepository comptes;
    private CompanyService service;

    @BeforeEach
    void preparer() {
        comptes = Mockito.mock(CompanyRepository.class);
        when(comptes.save(any(Company.class))).thenAnswer(appel -> appel.getArgument(0));
        service = new CompanyService(comptes);
    }

    /**
     * LE MOT DE PASSE N'EST JAMAIS STOCKE EN CLAIR.
     *
     * <p>Le test ne se contente pas de « ce n'est pas egal au mot de passe » :
     * il verifie la FORME BCrypt -- prefixe {@code $2} et 60 caracteres -- parce
     * que c'est exactement ce que la contrainte {@code mot_de_passe_hache} de
     * {@code V8} exige. Un hachage maison passerait le premier controle et
     * ferait echouer l'insertion en base.
     */
    @Test
    void le_mot_de_passe_est_hache_en_bcrypt_et_jamais_stocke_en_clair() {
        Company compte = service.inscrire("Contact@Entreprise.TN", "motdepasse123", "Entreprise");

        assertThat(compte.getPasswordHash())
                .isNotEqualTo("motdepasse123")
                .doesNotContain("motdepasse")
                .startsWith("$2")
                .hasSize(60);
    }

    /**
     * Deux comptes qui choisissent LE MEME mot de passe ont des empreintes
     * DIFFERENTES.
     *
     * <p>C'est le sel, et c'est ce qui distingue BCrypt d'un SHA-256 nu : sans
     * lui, deux empreintes identiques en base reveleraient que deux comptes
     * partagent un mot de passe, et une seule table precalculee les casserait
     * tous les deux.
     */
    @Test
    void deux_comptes_au_meme_mot_de_passe_ont_des_empreintes_differentes() {
        when(comptes.existsByEmail(any())).thenReturn(false);

        String premiere = service.inscrire("a@x.tn", "motdepasse123", "A").getPasswordHash();
        String seconde = service.inscrire("b@x.tn", "motdepasse123", "B").getPasswordHash();

        assertThat(premiere).isNotEqualTo(seconde);
    }

    /**
     * HUIT CARACTERES AU MINIMUM, ET LE CONTROLE EST COTE SERVEUR.
     *
     * <p>Ce test passe par le service, pas par l'annotation du record : une
     * verification faite seulement a la frontiere HTTP se contourne, et c'est
     * tout l'interet de la doubler ici.
     */
    @Test
    void un_mot_de_passe_de_moins_de_huit_caracteres_est_refuse_par_le_service() {
        assertThatThrownBy(() -> service.inscrire("a@x.tn", "1234567", "A"))
                .isInstanceOf(CompanyService.MotDePasseTropCourt.class)
                .hasMessageContaining("8");

        // Huit exactement passe : la borne est inclusive, et un test qui ne
        // verifierait que le refus laisserait passer un seuil a neuf.
        assertThat(service.inscrire("a@x.tn", "12345678", "A")).isNotNull();
    }

    /**
     * L'adresse est normalisee en minuscules AVANT le controle d'unicite.
     *
     * <p>Sans cela, « Contact@X.tn » creerait un second compte pour la meme
     * entreprise -- et la contrainte {@code email_en_minuscules} de {@code V8}
     * ferait echouer l'insertion par un 500, la ou on attend un refus lisible.
     */
    @Test
    void l_adresse_est_normalisee_en_minuscules_et_sans_espaces() {
        Company compte = service.inscrire("  Contact@Entreprise.TN  ", "motdepasse123", " X ");

        assertThat(compte.getEmail()).isEqualTo("contact@entreprise.tn");
        assertThat(compte.getName()).isEqualTo("X");
    }

    /**
     * LE MEME ECHEC POUR UNE ADRESSE INCONNUE ET POUR UN MOT DE PASSE FAUX.
     *
     * <p>C'est le point qui empeche d'ENUMERER les entreprises inscrites : si
     * les deux cas se repondaient differemment, il suffirait d'essayer une
     * adresse pour savoir si elle a un compte. Le test compare le type ET le
     * message, parce que changer l'un sans l'autre suffirait a rouvrir la fuite.
     */
    @Test
    void une_adresse_inconnue_et_un_mot_de_passe_faux_se_repondent_exactement_pareil() {
        Company existant = service.inscrire("connu@x.tn", "motdepasse123", "X");
        when(comptes.findByEmail("connu@x.tn")).thenReturn(Optional.of(existant));
        when(comptes.findByEmail("inconnu@x.tn")).thenReturn(Optional.empty());

        Throwable inconnue =
                org.assertj.core.api.Assertions.catchThrowable(
                        () -> service.verifier("inconnu@x.tn", "motdepasse123"));
        Throwable mauvais =
                org.assertj.core.api.Assertions.catchThrowable(
                        () -> service.verifier("connu@x.tn", "pasLeBonDuTout"));

        assertThat(inconnue).isInstanceOf(CompanyService.IdentifiantsRefuses.class);
        assertThat(mauvais).isInstanceOf(CompanyService.IdentifiantsRefuses.class);
        assertThat(inconnue.getMessage()).isEqualTo(mauvais.getMessage());
        // Et le message ne nomme NI l'un NI l'autre des deux champs fautifs.
        assertThat(inconnue.getMessage()).isEqualTo(CompanyService.IDENTIFIANTS_REFUSES);
    }

    /** Le bon couple rend le compte -- sans quoi tout le reste serait inutile. */
    @Test
    void le_bon_couple_rend_le_compte() {
        Company existant = service.inscrire("connu@x.tn", "motdepasse123", "X");
        when(comptes.findByEmail("connu@x.tn")).thenReturn(Optional.of(existant));

        assertThat(service.verifier("CONNU@x.tn", "motdepasse123").getEmail())
                .isEqualTo("connu@x.tn");
    }

    /** Une adresse deja prise est un refus lisible, pas une erreur d'integrite. */
    @Test
    void une_adresse_deja_prise_est_refusee_avant_l_insertion() {
        when(comptes.existsByEmail("connu@x.tn")).thenReturn(true);

        assertThatThrownBy(() -> service.inscrire("CONNU@x.tn", "motdepasse123", "X"))
                .isInstanceOf(CompanyService.AdresseDejaPrise.class);
    }
}

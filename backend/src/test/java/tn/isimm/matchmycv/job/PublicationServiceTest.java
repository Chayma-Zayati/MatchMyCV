package tn.isimm.matchmycv.job;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import tn.isimm.matchmycv.ai.AiClient;
import tn.isimm.matchmycv.ai.AiContracts;
import tn.isimm.matchmycv.ai.AiRefus;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.domain.Skill;
import tn.isimm.matchmycv.repository.JobRepository;
import tn.isimm.matchmycv.repository.SkillRepository;

/**
 * La publication sans compte (D-050), et surtout ce qu'elle N'ACCEPTE PAS.
 *
 * <p>Deux proprietes comptent plus que l'enregistrement lui-meme, et toutes deux
 * decoulent de l'absence d'authentification (section 27, MVP local) :
 *
 * <ol>
 *   <li><strong>L'identifiant est genere, jamais recu.</strong> S'il etait recu,
 *       publier sous {@code JOB-103} ECRASERAIT l'offre existante -- l'upsert est
 *       idempotent par construction -- et sans comptes, n'importe qui pourrait
 *       remplacer le contenu d'une autre entreprise. Le record
 *       {@link PublicationService.DonneesOffre} ne porte donc aucun champ
 *       d'identifiant, et ce test le verifie par sa FORME, pas seulement par son
 *       comportement : un champ ajoute un jour ferait echouer le test.
 *   <li><strong>L'origine est forcee a {@code PUBLISHED}.</strong> R12 devient
 *       structurel : aucune requete HTTP ne peut poser une offre {@code CORPUS}
 *       en base, et le cloisonnement ne depend pas d'une validation qu'on
 *       pourrait oublier.
 * </ol>
 *
 * <p>Tests a depot simule, donc rapides et sans Docker. Ce qu'un depot simule ne
 * peut PAS voir -- une collision de cle a l'insertion -- est couvert par
 * {@code ChargeurIdempotentTest}, qui exige PostgreSQL. La lecon est de
 * 2026-12-06 : les tests a depot simule du jour 2 etaient justes et
 * insuffisants, parce qu'un depot simule n'insere jamais.
 */
class PublicationServiceTest {

    private AiClient ia;
    private JobRepository offres;
    private SkillRepository competences;
    private PublicationService publication;

    @BeforeEach
    void preparer() {
        ia = mock(AiClient.class);
        offres = mock(JobRepository.class);
        competences = mock(SkillRepository.class);
        publication = new PublicationService(ia, offres, competences);

        when(offres.findByExternalId(anyString())).thenReturn(Optional.empty());
        when(offres.save(any(Job.class))).thenAnswer(appel -> appel.getArgument(0));
        when(offres.findAll()).thenReturn(List.of());
        extractionReussie();
    }

    private void extractionReussie() {
        when(ia.extraireOffre(anyString(), anyString())).thenReturn(
                new AiContracts.ExtractJobResponse(List.of(
                        new AiContracts.JobSkill("java", "Java", "REQUIRED", List.of()),
                        new AiContracts.JobSkill("spring-boot", "Spring Boot", "REQUIRED", List.of()),
                        new AiContracts.JobSkill("postgresql", "PostgreSQL", "PREFERRED", List.of())),
                        List.of()));
        when(competences.findBySkillIdIn(any())).thenReturn(List.of(
                enBase("java"), enBase("spring-boot"), enBase("postgresql")));
    }

    private static Skill enBase(String id) {
        Skill s = new Skill();
        s.setSkillId(id);
        s.setLabel(id);
        s.setCategory("langage");
        return s;
    }

    private static PublicationService.DonneesOffre donnees() {
        return new PublicationService.DonneesOffre(
                "Stage developpeur backend",
                "Entreprise",
                "Java, Spring Boot et PostgreSQL requis.",
                "internship",
                "backend",
                "Sousse");
    }

    private static Job existante(String identifiant) {
        Job offre = new Job();
        offre.setExternalId(identifiant);
        return offre;
    }

    // -------------------------------------------------------------------------

    @Test
    void le_formulaire_ne_peut_pas_fournir_d_identifiant() {
        // Controle de FORME, et c'est voulu : le jour ou quelqu'un ajouterait un
        // champ d'identifiant « pour la commodite », ce test tomberait avant que
        // le trou ne soit exploitable.
        assertThat(PublicationService.DonneesOffre.class.getRecordComponents())
                .extracting(java.lang.reflect.RecordComponent::getName)
                .containsExactly("titre", "entreprise", "description", "type",
                        "domaine", "localisation")
                .as("ni identifiant, ni origine, ni URL")
                .doesNotContain("identifiant", "externalId", "id", "origine", "origin", "url");
    }

    @Test
    void la_premiere_offre_publiee_porte_JOB_101() {
        // Le corpus garde JOB-01 a JOB-30 (section 5.1) : commencer a 101 met les
        // deux plages hors de portee l'une de l'autre.
        Job publiee = publication.publier(donnees());

        assertThat(publiee.getExternalId()).isEqualTo("JOB-101");
    }

    @Test
    void l_identifiant_continue_apres_le_plus_grand_deja_pris() {
        when(offres.findAll()).thenReturn(List.of(
                existante("JOB-101"), existante("JOB-107"), existante("JOB-103")));

        assertThat(publication.publier(donnees()).getExternalId()).isEqualTo("JOB-108");
    }

    @Test
    void le_balayage_porte_sur_toute_la_table_pas_sur_une_origine() {
        // La contrainte d'unicite de `external_id` porte sur toute la table :
        // ne regarder que les PUBLISHED pourrait proposer un identifiant deja
        // pris et faire echouer l'insertion. Une offre du corpus arrivee la par
        // accident doit donc etre comptee, meme si l'application ne la lit pas.
        Job duCorpus = existante("JOB-30");
        duCorpus.setOrigin("CORPUS");
        when(offres.findAll()).thenReturn(List.of(duCorpus));

        // 30 < 101 : l'identifiant reste JOB-101, mais la lecture a bien eu lieu.
        assertThat(publication.publier(donnees()).getExternalId()).isEqualTo("JOB-101");
        verify(offres).findAll();
    }

    @Test
    void l_origine_est_forcee_a_publiee() {
        assertThat(publication.publier(donnees()).getOrigin()).isEqualTo("PUBLISHED");
    }

    @Test
    void les_champs_du_formulaire_sont_enregistres_tels_quels() {
        Job publiee = publication.publier(donnees());

        assertThat(publiee.getTitle()).isEqualTo("Stage developpeur backend");
        assertThat(publiee.getCompany()).isEqualTo("Entreprise");
        assertThat(publiee.getOfferType()).isEqualTo("internship");
        assertThat(publiee.getDomain()).isEqualTo("backend");
        assertThat(publiee.getLocation()).isEqualTo("Sousse");
        assertThat(publiee.getSkills())
                .extracting(l -> l.getSkill().getSkillId() + ":" + l.getRequirement())
                .containsExactlyInAnyOrder("java:REQUIRED", "spring-boot:REQUIRED",
                        "postgresql:PREFERRED");
    }

    @Test
    void le_moteur_ne_recoit_que_le_titre_et_la_description() {
        // Section 6.3. Le domaine et la localisation ne lui sont pas passes ici :
        // l'extraction des competences ne lit que le texte de l'offre.
        publication.publier(donnees());

        verify(ia).extraireOffre("Stage developpeur backend",
                "Java, Spring Boot et PostgreSQL requis.");
    }

    @Test
    void un_type_inconnu_est_refuse_AVANT_d_appeler_le_moteur() {
        PublicationService.DonneesOffre fautive = new PublicationService.DonneesOffre(
                "Titre", "Entreprise", "Description", "stage", "backend", null);

        assertThatThrownBy(() -> publication.publier(fautive))
                .isInstanceOf(PublicationService.ChampInvalide.class)
                .hasMessageContaining("type")
                .hasMessageContaining("stage")
                .hasMessageContaining("internship");

        // Pas d'appel inutile au moteur, et surtout rien en base.
        verify(ia, never()).extraireOffre(anyString(), anyString());
        verify(offres, never()).save(any());
    }

    @Test
    void un_domaine_inconnu_est_refuse_en_nommant_les_valeurs_admises() {
        PublicationService.DonneesOffre fautive = new PublicationService.DonneesOffre(
                "Titre", "Entreprise", "Description", "job", "fullstak", null);

        assertThatThrownBy(() -> publication.publier(fautive))
                .isInstanceOf(PublicationService.ChampInvalide.class)
                .hasMessageContaining("fullstak")
                .hasMessageContaining("fullstack");

        verify(offres, never()).save(any());
    }

    @Test
    void moins_de_trois_competences_fait_echouer_la_publication() {
        // Section 7.6. Le refus du moteur remonte TEL QUEL -- contrairement au
        // chargeur, qui l'enveloppe pour nommer le fichier en faute. Ici, c'est
        // l'entreprise qui lit le message, et elle n'a pas d'identifiant a se
        // voir reprocher.
        when(ia.extraireOffre(anyString(), anyString()))
                .thenThrow(new AiRefus("2 competences extraites, minimum 3"));

        assertThatThrownBy(() -> publication.publier(donnees()))
                .isInstanceOf(AiRefus.class)
                .hasMessageContaining("minimum 3");

        verify(offres, never()).save(any());
    }

    @Test
    void une_competence_hors_dictionnaire_fait_echouer_l_ecriture() {
        // Exigence explicite de la section 15 : Spring verifie ce que FastAPI
        // rend avant de l'enregistrer. La table `skills` et `skills.yaml` ne
        // peuvent pas diverger en silence.
        when(competences.findBySkillIdIn(any())).thenReturn(List.of(enBase("java")));

        assertThatThrownBy(() -> publication.publier(donnees()))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("dictionnaire versionne")
                .hasMessageContaining("spring-boot");

        verify(offres, never()).save(any());
    }
}

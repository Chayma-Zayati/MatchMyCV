package tn.isimm.matchmycv.job;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import tn.isimm.matchmycv.ai.AiClient;
import tn.isimm.matchmycv.ai.AiContracts;
import tn.isimm.matchmycv.ai.AiRefus;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.domain.Skill;
import tn.isimm.matchmycv.repository.JobRepository;
import tn.isimm.matchmycv.repository.SkillRepository;

/**
 * Le cloisonnement corpus / catalogue (R12), teste et non seulement ecrit.
 *
 * <p>Les offres du corpus sont fabriquees ici, dans un dossier temporaire :
 * aucune offre reelle du corpus n'est lue, ce qui serait inutile et ferait
 * dependre un test de donnees d'evaluation.
 */
class ChargeurCatalogueTest {

    private AiClient ia;
    private JobRepository offres;
    private SkillRepository competences;
    private ChargeurCatalogue chargeur;

    @TempDir
    Path dossier;

    @BeforeEach
    void preparer() {
        ia = mock(AiClient.class);
        offres = mock(JobRepository.class);
        competences = mock(SkillRepository.class);
        // Un VRAI service de publication branche sur les memes simulacres, et
        // non un simulacre de plus : ce qui est teste ici est le trajet complet
        // d'ecriture d'une offre -- extraction, verification du dictionnaire,
        // upsert. Simuler PublicationService ne verifierait que la delegation,
        // et les sept assertions ci-dessous deviendraient creuses.
        chargeur = new ChargeurCatalogue(new PublicationService(ia, offres, competences));

        when(offres.findByExternalId(anyString())).thenReturn(Optional.empty());
        when(offres.save(any(Job.class))).thenAnswer(appel -> appel.getArgument(0));
    }

    private Path offre(String identifiant, String origine) throws IOException {
        String contenu = """
                {
                  "id": "%s",
                  "title": "Stage developpeur",
                  "company": "Entreprise",
                  "description": "Java, Spring Boot et PostgreSQL requis.",
                  "origin": "%s",
                  "offer_type": "internship",
                  "language": "fr",
                  "domain": "backend",
                  "location": "Sousse",
                  "collected_at": "2026-11-30",
                  "source_url": "https://exemple.invalid/offre",
                  "gold_skills": {"required": ["java"], "preferred": []},
                  "gold_conditions": ["Master 1"],
                  "notes": null
                }
                """.formatted(identifiant, origine);
        Path fichier = dossier.resolve(identifiant + ".json");
        Files.writeString(fichier, contenu, StandardCharsets.UTF_8);
        return fichier;
    }

    private void extractionReussie() {
        when(ia.extraireOffre(anyString(), anyString())).thenReturn(
                new AiContracts.ExtractJobResponse(List.of(
                        new AiContracts.JobSkill("java", "Java", "REQUIRED", List.of()),
                        new AiContracts.JobSkill("spring-boot", "Spring Boot", "REQUIRED",
                                List.of()),
                        new AiContracts.JobSkill("postgresql", "PostgreSQL", "PREFERRED",
                                List.of())),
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

    @Test
    void une_offre_du_corpus_est_refusee_en_etant_nommee() throws IOException {
        // R12. Un filtre silencieux laisserait croire que tout va bien alors
        // qu'une offre du corpus aurait ete posee dans l'application.
        Path fichier = offre("JOB-07", "CORPUS");

        assertThatThrownBy(() -> chargeur.chargerUne(fichier))
                .isInstanceOf(ChargeurCatalogue.OffreDuCorpusRefusee.class)
                .hasMessageContaining("JOB-07")
                .hasMessageContaining("CORPUS");

        // Et le moteur n'est meme pas appele : une offre du corpus ne doit pas
        // non plus etre extraite par le trajet de l'application.
        verify(ia, never()).extraireOffre(anyString(), anyString());
        verify(offres, never()).save(any());
    }

    @Test
    void le_chargeur_n_ouvre_jamais_les_champs_de_verite_terrain() throws IOException {
        // Section 6.3 : « Il est strictement interdit de les transmettre au
        // moteur. Le moteur ne lit que title + description. »
        extractionReussie();
        chargeur.chargerUne(offre("JOB-101", "PUBLISHED"));

        var titre = org.mockito.ArgumentCaptor.forClass(String.class);
        var description = org.mockito.ArgumentCaptor.forClass(String.class);
        verify(ia).extraireOffre(titre.capture(), description.capture());

        for (String envoye : List.of(titre.getValue(), description.getValue())) {
            assertThat(envoye).doesNotContain("gold");
            assertThat(envoye).doesNotContain("exemple.invalid");
            assertThat(envoye).doesNotContain("Master 1");
        }
    }

    @Test
    void aucune_url_n_entre_dans_l_offre_enregistree() throws IOException {
        // Section 17 : aucun champ URL, nulle part. Le fichier en contient une,
        // et elle doit rester dehors.
        extractionReussie();
        Job enregistree = chargeur.chargerUne(offre("JOB-102", "PUBLISHED"));

        assertThat(enregistree.getTitle()).doesNotContain("http");
        assertThat(enregistree.getDescription()).doesNotContain("http");
        assertThat(enregistree.getCompany()).doesNotContain("http");
    }

    @Test
    void les_champs_ignores_sont_nommes_pour_pouvoir_etre_verifies() {
        assertThat(ChargeurCatalogue.CHAMPS_IGNORES)
                .contains("gold_skills", "gold_conditions", "source_url");
    }

    @Test
    void une_offre_de_moins_de_trois_competences_n_entre_pas_au_catalogue() throws IOException {
        // Section 7.6 : refus a la publication. Le message du moteur est
        // conserve, parce que c'est lui qui dit pourquoi.
        when(ia.extraireOffre(anyString(), anyString()))
                .thenThrow(new AiRefus("2 competences extraites, minimum 3"));

        assertThatThrownBy(() -> chargeur.chargerUne(offre("JOB-103", "PUBLISHED")))
                .isInstanceOf(ChargeurCatalogue.OffreTropPauvre.class)
                .hasMessageContaining("JOB-103")
                .hasMessageContaining("minimum 3");

        verify(offres, never()).save(any());
    }

    @Test
    void les_marqueurs_requis_et_souhaite_sont_conserves_tels_quels() throws IOException {
        // Le POIDS (2 ou 1) n'est pas stocke : le moteur l'applique d'apres sa
        // configuration gelee, et Spring ne recalcule jamais un score.
        extractionReussie();
        Job enregistree = chargeur.chargerUne(offre("JOB-104", "PUBLISHED"));

        assertThat(enregistree.getSkills()).hasSize(3);
        assertThat(enregistree.getSkills())
                .extracting(s -> s.getSkill().getSkillId() + ":" + s.getRequirement())
                .containsExactlyInAnyOrder("java:REQUIRED", "spring-boot:REQUIRED",
                        "postgresql:PREFERRED");
    }

    @Test
    void rejouer_le_chargement_met_a_jour_au_lieu_de_dupliquer() throws IOException {
        extractionReussie();
        Job existante = new Job();
        existante.setExternalId("JOB-105");
        existante.setTitle("ancien intitule");
        when(offres.findByExternalId("JOB-105")).thenReturn(Optional.of(existante));

        Job apres = chargeur.chargerUne(offre("JOB-105", "PUBLISHED"));

        assertThat(apres).isSameAs(existante);
        assertThat(apres.getTitle()).isEqualTo("Stage developpeur");
        // Les competences sont REMPLACEES : garder les anciennes lignes
        // melangerait deux extractions.
        assertThat(apres.getSkills()).hasSize(3);
    }

    @Test
    void un_dossier_sans_offre_fait_echouer_le_chargement() {
        // Un catalogue vide ne rend pas le critere de la section 29 faux, il le
        // rend vide de sens : « le catalogue entier est classe » serait trivial.
        assertThatThrownBy(() -> chargeur.charger(dossier))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("aucune offre");
    }

    @Test
    void seuls_les_identifiants_du_catalogue_sont_lus() throws IOException {
        // JOB-07 est un identifiant du corpus : meme pose dans le dossier des
        // seeds, le motif JOB-1* ne le ramasse pas. C'est une deuxieme barriere
        // apres le refus sur `origin`, et elle ne remplace pas la premiere.
        extractionReussie();
        offre("JOB-07", "CORPUS");
        offre("JOB-101", "PUBLISHED");

        assertThat(chargeur.charger(dossier)).isEqualTo(1);
    }
}

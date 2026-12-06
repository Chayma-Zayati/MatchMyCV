package tn.isimm.matchmycv.cv;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import tn.isimm.matchmycv.ai.AiClient;
import tn.isimm.matchmycv.ai.AiContracts;
import tn.isimm.matchmycv.ai.AiRefus;
import tn.isimm.matchmycv.domain.Cv;
import tn.isimm.matchmycv.domain.Skill;
import tn.isimm.matchmycv.repository.CvRepository;
import tn.isimm.matchmycv.repository.SkillRepository;

/**
 * Le service de CV, FastAPI simule (section 26 : JUnit 5 et Mockito).
 *
 * <p>Ces tests tournent sans base et sans conteneur. Ce qu'ils verifient n'a
 * pas besoin de PostgreSQL : ce sont des regles de la specification -- la
 * verification contre le dictionnaire (section 15), l'ordre extraction puis
 * ecriture, le statut synthetique declare (section 5.2).
 */
class CvServiceTest {

    private AiClient ia;
    private CvRepository cvs;
    private SkillRepository competences;
    private StockagePdf stockage;
    private CvService service;

    private static final byte[] PDF = "%PDF-1.4 contenu".getBytes();

    @BeforeEach
    void preparer() {
        ia = mock(AiClient.class);
        cvs = mock(CvRepository.class);
        competences = mock(SkillRepository.class);
        stockage = mock(StockagePdf.class);
        service = new CvService(ia, cvs, competences, stockage);

        when(cvs.existsByLabel(anyString())).thenReturn(false);
        when(cvs.save(any(Cv.class))).thenAnswer(appel -> appel.getArgument(0));
        when(stockage.ranger(any())).thenReturn(Path.of("/var/lib/matchmycv/cvs/x.pdf"));
    }

    private static AiContracts.ExtractCvResponse extraction(
            List<AiContracts.CvSkill> competences, List<String> domaines, String formation) {
        return new AiContracts.ExtractCvResponse(
                "x".repeat(300), competences, List.of("Projet A", "Projet B"),
                domaines, formation, List.of("decoupage incertain"));
    }

    private static AiContracts.CvSkill competence(String id, String terme) {
        return new AiContracts.CvSkill(id, List.of(terme), List.of(
                new AiContracts.Evidence(terme, "competences", "Competences",
                        "extrait", 42, true)));
    }

    private static Skill enBase(String id, String libelle) {
        Skill s = new Skill();
        s.setSkillId(id);
        s.setLabel(libelle);
        s.setCategory("langage");
        return s;
    }

    @Test
    void une_competence_absente_du_dictionnaire_fait_echouer_l_enregistrement() {
        // Section 15 : « Spring Boot verifie qu'une competence renvoyee par
        // FastAPI appartient au dictionnaire versionne avant de l'enregistrer ».
        when(ia.extraireCv(any(), anyString())).thenReturn(extraction(
                List.of(competence("java", "Java"), competence("cobol-invente", "COBOL")),
                List.of("informatique"), "Master informatique"));
        when(competences.findBySkillIdIn(any())).thenReturn(List.of(enBase("java", "Java")));

        assertThatThrownBy(() -> service.enregistrer(PDF, "CV-01", true))
                .isInstanceOf(CvService.CompetenceHorsDictionnaire.class)
                .hasMessageContaining("cobol-invente");

        verify(cvs, never()).save(any());
        verify(stockage, never()).ranger(any());
    }

    @Test
    void un_pdf_refuse_par_le_moteur_ne_laisse_ni_fichier_ni_ligne() {
        // L'ordre compte : extraire d'abord, ecrire ensuite. Sinon un PDF
        // scanne laisserait un fichier orphelin sur le disque a chaque essai.
        when(ia.extraireCv(any(), anyString()))
                .thenThrow(new AiRefus("document probablement scanne ou inexploitable"));

        assertThatThrownBy(() -> service.enregistrer(PDF, "CV-02", true))
                .isInstanceOf(AiRefus.class);

        verify(stockage, never()).ranger(any());
        verify(cvs, never()).save(any());
    }

    @Test
    void un_libelle_deja_pris_est_refuse_sans_appeler_le_moteur() {
        when(cvs.existsByLabel("CV-03")).thenReturn(true);

        assertThatThrownBy(() -> service.enregistrer(PDF, "CV-03", true))
                .isInstanceOf(CvService.LibelleDejaPris.class);

        verify(ia, never()).extraireCv(any(), anyString());
    }

    @Test
    void un_enregistrement_de_formation_par_domaine_reconnu() {
        // Le moteur reconnait des domaines sur l'ensemble de la section
        // Formation, sans les attribuer a une ligne de diplome. Le texte est
        // donc le meme sur chaque ligne : fidele, plutot qu'invente.
        when(ia.extraireCv(any(), anyString())).thenReturn(extraction(
                List.of(competence("java", "Java")),
                List.of("informatique", "informatique-data"),
                "Master informatique\nLicence data"));
        when(competences.findBySkillIdIn(any())).thenReturn(List.of(enBase("java", "Java")));

        CvDtos.CvVue vue = service.enregistrer(PDF, "CV-04", true);

        assertThat(vue.education()).hasSize(2);
        assertThat(vue.education()).extracting(CvDtos.FormationVue::fieldDomain)
                .containsExactlyInAnyOrder("informatique", "informatique-data");
        assertThat(vue.education()).allSatisfy(f ->
                assertThat(f.degree()).contains("Master informatique"));
    }

    @Test
    void un_cv_sans_section_formation_le_dit_au_lieu_d_inventer_un_diplome() {
        when(ia.extraireCv(any(), anyString())).thenReturn(extraction(
                List.of(competence("java", "Java")), List.of("autre"), ""));
        when(competences.findBySkillIdIn(any())).thenReturn(List.of(enBase("java", "Java")));

        CvDtos.CvVue vue = service.enregistrer(PDF, "CV-05", true);

        assertThat(vue.education()).singleElement()
                .extracting(CvDtos.FormationVue::degree)
                .asString()
                .contains("non precise");
    }

    @Test
    void les_avertissements_du_moteur_sont_conserves_et_rendus() {
        // Au test, 6 CV sur 12 sont signales non fiables. Les taire donnerait
        // une fausse impression de surete (limite de la section 31).
        when(ia.extraireCv(any(), anyString())).thenReturn(extraction(
                List.of(competence("java", "Java")), List.of("informatique"), "Master"));
        when(competences.findBySkillIdIn(any())).thenReturn(List.of(enBase("java", "Java")));

        CvDtos.CvVue vue = service.enregistrer(PDF, "CV-06", true);

        assertThat(vue.warnings()).containsExactly("decoupage incertain");
        ArgumentCaptor<Cv> capture = ArgumentCaptor.forClass(Cv.class);
        verify(cvs).save(capture.capture());
        assertThat(capture.getValue().getWarnings()).contains("decoupage incertain");
    }

    @Test
    void le_statut_synthetique_est_conserve_tel_quel() {
        // Section 5.2 : le statut synthetique doit etre declare partout. Un
        // defaut qui ecraserait le choix de l'appelante le cacherait.
        when(ia.extraireCv(any(), anyString())).thenReturn(extraction(
                List.of(competence("java", "Java")), List.of("informatique"), "Master"));
        when(competences.findBySkillIdIn(any())).thenReturn(List.of(enBase("java", "Java")));

        assertThat(service.enregistrer(PDF, "CV-07", false).synthetic()).isFalse();
        assertThat(service.enregistrer(PDF, "CV-08", true).synthetic()).isTrue();
    }

    @Test
    void les_preuves_sont_rendues_structurees_et_non_mises_en_forme() {
        // D-041 : les preuves voyagent champ par champ. `sectionReliable` doit
        // survivre jusqu'a l'interface, qui presente alors la section avec
        // reserve (section 13).
        AiContracts.CvSkill douteuse = new AiContracts.CvSkill("java", List.of("Java"),
                List.of(new AiContracts.Evidence("Java", "?", "", "ligne", 7, false)));
        when(ia.extraireCv(any(), anyString())).thenReturn(extraction(
                List.of(douteuse), List.of("informatique"), "Master"));
        when(competences.findBySkillIdIn(any())).thenReturn(List.of(enBase("java", "Java")));

        CvDtos.CvVue vue = service.enregistrer(PDF, "CV-09", true);

        assertThat(vue.skills()).singleElement()
                .extracting(CvDtos.CompetenceVue::evidence).asList()
                .singleElement()
                .extracting("sectionReliable", "position")
                .containsExactly(false, 7);
    }
}

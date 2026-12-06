package tn.isimm.matchmycv.match;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;
import tn.isimm.matchmycv.ai.AiClient;
import tn.isimm.matchmycv.ai.AiContracts;
import tn.isimm.matchmycv.ai.AiRefus;
import tn.isimm.matchmycv.cv.CvService;
import tn.isimm.matchmycv.domain.Cv;
import tn.isimm.matchmycv.domain.CvSkill;
import tn.isimm.matchmycv.domain.Skill;
import tn.isimm.matchmycv.repository.CvRepository;
import tn.isimm.matchmycv.repository.MatchResultRepository;

/** L'analyse ponctuelle : ce qu'elle calcule, et surtout ce qu'elle n'ecrit pas. */
class AnalyseServiceTest {

    private AiClient ia;
    private CvRepository cvs;
    private AnalyseService service;

    @BeforeEach
    void preparer() {
        ia = Mockito.mock(AiClient.class);
        cvs = Mockito.mock(CvRepository.class);
        service = new AnalyseService(ia, cvs);
    }

    // =========================================================================
    // Rien n'est enregistre
    // =========================================================================

    /**
     * Le service ne peut pas ecrire : il n'a aucun depot d'ecriture.
     *
     * <p>C'est une garantie STRUCTURELLE et non une discipline. La section 17.1
     * dit « rien n'est enregistre » et la section 16 « les textes colles ne creent
     * aucune ligne » ; un service qui ne recoit pas {@code MatchResultRepository}
     * ne peut pas y deroger, meme par erreur de programmation future. Le test
     * d'integration complete en comptant les lignes des neuf tables.
     */
    @Test
    void le_service_n_a_aucun_depot_d_ecriture_dans_ses_dependances() {
        List<Class<?>> dependances = List.of(
                AnalyseService.class.getDeclaredConstructors()[0].getParameterTypes());
        assertThat(dependances)
                .as("un depot d'ecriture ici permettrait de conserver un texte colle")
                .doesNotContain(MatchResultRepository.class);
        assertThat(dependances).containsExactly(AiClient.class, CvRepository.class);
    }

    @Test
    void la_reponse_ne_porte_aucun_identifiant_puisqu_il_n_y_a_rien_a_relire() {
        when(cvs.findById(1L)).thenReturn(Optional.of(unCv()));
        when(ia.extraireOffre(anyString(), anyString())).thenReturn(uneExtraction());
        when(ia.apparier(any(), any())).thenReturn(uneReponse());

        MatchDtos.MatchVue vue = service.analyser(1L, "Titre\n\nCorps de l'offre.", null);

        assertThat(vue.id()).isNull();
        assertThat(vue.calculeLe()).isNull();
    }

    // =========================================================================
    // Le decoupage titre / corps
    // =========================================================================

    @Test
    void la_premiere_ligne_non_vide_devient_l_intitule() {
        AnalyseService.Decoupe decoupe =
                AnalyseService.decouper("\n\n  Ingenieur QA  \nAVIDEA\nSuite.\n");
        assertThat(decoupe.titre()).isEqualTo("Ingenieur QA");
        assertThat(decoupe.description()).isEqualTo("AVIDEA\nSuite.");
    }

    @Test
    void un_texte_d_une_seule_ligne_donne_une_description_vide() {
        AnalyseService.Decoupe decoupe = AnalyseService.decouper("Developpeur Java");
        assertThat(decoupe.titre()).isEqualTo("Developpeur Java");
        assertThat(decoupe.description()).isEmpty();
    }

    @Test
    void un_texte_entierement_blanc_est_refuse() {
        assertThatThrownBy(() -> AnalyseService.decouper("   \n\n  \n"))
                .isInstanceOf(AnalyseService.TexteVide.class);
    }

    /** Les fins de ligne Windows ne creent pas un titre a rallonge. */
    @Test
    void les_fins_de_ligne_windows_sont_traitees_comme_les_autres() {
        AnalyseService.Decoupe decoupe =
                AnalyseService.decouper("Titre\r\nPremiere ligne\r\nSeconde ligne");
        assertThat(decoupe.titre()).isEqualTo("Titre");
        assertThat(decoupe.description()).isEqualTo("Premiere ligne\nSeconde ligne");
    }

    // =========================================================================
    // Ce qui part au moteur
    // =========================================================================

    /**
     * Le seuil de trois competences de la section 7.6 s'applique.
     *
     * <p>{@code require_minimum} est vrai : une offre collee trop pauvre doit
     * expliquer pourquoi elle est refusee, et pas rendre un score de 12 % qui
     * passerait pour une mesure. Les cas reels sont dans les fixtures -- chef de
     * projet senior, « informaticien » qui est un poste de relation client.
     */
    @Test
    void le_seuil_de_trois_competences_s_applique_au_texte_colle() {
        when(cvs.findById(1L)).thenReturn(Optional.of(unCv()));
        when(ia.extraireOffre(anyString(), anyString()))
                .thenThrow(new AiRefus("offre trop pauvre : 1 competence extraite"));

        assertThatThrownBy(() -> service.analyser(1L, "Chef de projet\nSenior.", null))
                .isInstanceOf(AiRefus.class)
                .hasMessageContaining("trop pauvre");
    }

    /**
     * Un texte colle n'a PAS de domaine, donc {@code S_education = 0}.
     *
     * <p>Comportement prevu par la section 9.3 et non erreur : la section 17.2
     * fixe le corps a {@code {cvId, jobText}}, il n'y a donc aucun domaine a
     * transmettre. Consequence a connaitre : la section 26 demande qu'un texte
     * colle et la meme offre enregistree donnent « exactement le meme score », ce
     * qui n'est pas atteignable des que le domaine de l'offre compte. Le test
     * d'identite mesure l'ecart au lieu de le taire.
     */
    @Test
    void aucun_domaine_n_est_transmis_pour_un_texte_colle() {
        when(cvs.findById(1L)).thenReturn(Optional.of(unCv()));
        when(ia.extraireOffre(anyString(), anyString())).thenReturn(uneExtraction());
        when(ia.apparier(any(), any())).thenReturn(uneReponse());

        service.analyser(1L, "Titre\nCorps.", null);

        @SuppressWarnings("unchecked")
        org.mockito.ArgumentCaptor<List<AiContracts.JobPayload>> capture =
                org.mockito.ArgumentCaptor.forClass(List.class);
        Mockito.verify(ia).apparier(any(), capture.capture());
        assertThat(capture.getValue()).hasSize(1);
        assertThat(capture.getValue().get(0).domain()).isNull();
    }

    @Test
    void un_cv_inconnu_est_refuse_avant_d_extraire_l_offre() {
        when(cvs.findById(9L)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> service.analyser(9L, "Titre\nCorps.", null))
                .isInstanceOf(CvService.CvIntrouvable.class);
        verifyNoInteractions(ia);
    }

    @Test
    void le_texte_colle_est_transmis_decoupe_et_non_en_un_bloc() {
        when(cvs.findById(1L)).thenReturn(Optional.of(unCv()));
        when(ia.extraireOffre(anyString(), anyString())).thenReturn(uneExtraction());
        when(ia.apparier(any(), any())).thenReturn(uneReponse());

        service.analyser(1L, "Ingenieur QA\nCorps de l'offre.", null);

        Mockito.verify(ia).extraireOffre(eq("Ingenieur QA"), eq("Corps de l'offre."));
    }

    // =========================================================================

    private static Cv unCv() {
        Cv cv = new Cv();
        cv.setLabel("SYN-01");
        cv.setRawText("Texte du CV.");
        cv.setWarnings("[]");
        Skill competence = new Skill();
        competence.setSkillId("java");
        competence.setLabel("Java");
        CvSkill ligne = new CvSkill();
        ligne.setSkill(competence);
        ligne.setRawTerm("Java");
        ligne.setEvidence("[]");
        cv.addSkill(ligne);
        return cv;
    }

    private static AiContracts.ExtractJobResponse uneExtraction() {
        return new AiContracts.ExtractJobResponse(
                List.of(new AiContracts.JobSkill("java", "Java", "REQUIRED", List.of()),
                        new AiContracts.JobSkill("selenium", "Selenium", "REQUIRED", List.of()),
                        new AiContracts.JobSkill("junit", "JUnit", "PREFERRED", List.of())),
                List.of());
    }

    private static AiContracts.MatchResponse uneReponse() {
        return new AiContracts.MatchResponse(
                List.of(new AiContracts.MatchResult(
                        "COLLEE", 0.4211, 42,
                        new AiContracts.Subscores(0.4, 0.5, 0.0, 0.6),
                        List.of(new AiContracts.SkillResult(
                                "java", 2, "EXACT", "java", "Java", null, List.of(),
                                true)),
                        List.of(), "frozen-v1", List.of())),
                "frozen-v1");
    }
}

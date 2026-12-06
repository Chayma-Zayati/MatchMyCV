package tn.isimm.matchmycv.match;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import tn.isimm.matchmycv.ai.AiRefus;
import tn.isimm.matchmycv.web.GestionnaireErreurs;

/** Les trois endpoints de la section 17.2, au niveau HTTP. */
@WebMvcTest(MatchController.class)
@org.springframework.context.annotation.Import(GestionnaireErreurs.class)
class MatchControllerTest {

    @Autowired
    private MockMvc mvc;

    @MockitoBean
    private MatchService matchs;

    @MockitoBean
    private AnalyseService analyses;

    // =========================================================================
    // POST /api/matches
    // =========================================================================

    /** Sans {@code jobId}, c'est tout le catalogue : D-040 exige l'exhaustivite. */
    @Test
    void sans_jobId_le_catalogue_entier_est_demande() throws Exception {
        when(matchs.classer(eq(1L), isNull())).thenReturn(unClassement());

        mvc.perform(post("/api/matches")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.resultats.length()").value(2))
                .andExpect(jsonPath("$.versionConfiguration").value("frozen-v1"));

        verify(matchs).classer(1L, null);
    }

    @Test
    void avec_jobId_une_seule_offre_est_demandee() throws Exception {
        when(matchs.classer(1L, 7L)).thenReturn(unClassement());

        mvc.perform(post("/api/matches")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1,\"jobId\":7}"))
                .andExpect(status().isOk());

        verify(matchs).classer(1L, 7L);
    }

    /** Un corps sans {@code cvId} est une entree fautive : 400, pas 500. */
    @Test
    void un_corps_sans_cvId_rend_400_sans_appeler_le_service() throws Exception {
        mvc.perform(post("/api/matches")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"jobId\":7}"))
                .andExpect(status().isBadRequest());

        verify(matchs, never()).classer(any(), any());
    }

    @Test
    void une_offre_du_corpus_ou_inconnue_rend_404() throws Exception {
        when(matchs.classer(1L, 42L))
                .thenThrow(new MatchService.OffreIntrouvable(42L));

        mvc.perform(post("/api/matches")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1,\"jobId\":42}"))
                .andExpect(status().isNotFound());
    }

    /** Catalogue non charge : 409 et un message qui dit quoi faire. */
    @Test
    void un_catalogue_vide_rend_409_et_explique() throws Exception {
        when(matchs.classer(eq(1L), isNull()))
                .thenThrow(new MatchService.CatalogueVide());

        mvc.perform(post("/api/matches")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1}"))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.message")
                        .value(org.hamcrest.Matchers.containsString("chargez les offres")));
    }

    // =========================================================================
    // GET /api/matches/{id}
    // =========================================================================

    @Test
    void un_resultat_inconnu_rend_404() throws Exception {
        when(matchs.consulter(99L)).thenThrow(new MatchService.MatchIntrouvable(99L));

        mvc.perform(get("/api/matches/99")).andExpect(status().isNotFound());
    }

    /**
     * La relecture n'appelle pas le moteur.
     *
     * <p>Un resultat relu doit etre CELUI qui a ete enregistre. Recalculer
     * donnerait un score qui pourrait differer -- autre configuration, autre
     * dictionnaire -- sans que personne ne le sache, et la section 13 exige qu'un
     * score soit lisible avec la configuration qui l'a produit.
     */
    @Test
    void relire_un_resultat_rend_les_quatre_sous_scores_enregistres() throws Exception {
        when(matchs.consulter(5L)).thenReturn(unResultat(0.7642));

        mvc.perform(get("/api/matches/5"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.score").value(0.7642))
                .andExpect(jsonPath("$.pourcentage").value(76))
                .andExpect(jsonPath("$.sousScores.skills").value(0.79))
                .andExpect(jsonPath("$.sousScores.projects").value(0.66))
                .andExpect(jsonPath("$.sousScores.education").value(1.0))
                .andExpect(jsonPath("$.sousScores.global").value(0.58));
    }

    // =========================================================================
    // POST /api/analyses
    // =========================================================================

    @Test
    void un_texte_colle_est_analyse_et_ne_rend_aucun_identifiant() throws Exception {
        when(analyses.analyser(anyLong(), anyString(), org.mockito.ArgumentMatchers.any())).thenReturn(unResultat(0.4211));

        mvc.perform(post("/api/analyses")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1,\"jobText\":\"Titre\\nCorps.\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.id").doesNotExist())
                .andExpect(jsonPath("$.score").value(0.4211));
    }

    /**
     * Au-dela de 20 000 caracteres : 400, et le service n'est pas appele.
     *
     * <p>La section 17.2 fixe la limite. Le refus est explicite plutot qu'une
     * troncature : tronquer changerait le score sans le dire, et la regle
     * d'identite de la section 17.1 deviendrait fausse en silence.
     */
    @Test
    void un_texte_de_plus_de_20000_caracteres_est_refuse_avant_le_moteur()
            throws Exception {
        String trop = "a".repeat(AnalyseService.LONGUEUR_MAX + 1);

        mvc.perform(post("/api/analyses")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1,\"jobText\":\"" + trop + "\"}"))
                .andExpect(status().isBadRequest());

        verify(analyses, never()).analyser(anyLong(), anyString(), org.mockito.ArgumentMatchers.any());
    }

    @Test
    void exactement_20000_caracteres_passent() throws Exception {
        when(analyses.analyser(anyLong(), anyString(), org.mockito.ArgumentMatchers.any())).thenReturn(unResultat(0.1));
        String limite = "a".repeat(AnalyseService.LONGUEUR_MAX);

        mvc.perform(post("/api/analyses")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1,\"jobText\":\"" + limite + "\"}"))
                .andExpect(status().isOk());
    }

    @Test
    void un_texte_vide_est_refuse() throws Exception {
        mvc.perform(post("/api/analyses")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1,\"jobText\":\"\"}"))
                .andExpect(status().isBadRequest());

        verify(analyses, never()).analyser(anyLong(), anyString(), org.mockito.ArgumentMatchers.any());
    }

    /** Une offre trop pauvre : 422 avec le message du moteur, tel quel. */
    @Test
    void une_offre_collee_trop_pauvre_rend_422_avec_le_message_du_moteur()
            throws Exception {
        when(analyses.analyser(anyLong(), anyString(), org.mockito.ArgumentMatchers.any()))
                .thenThrow(new AiRefus("offre trop pauvre : 1 competence extraite"));

        mvc.perform(post("/api/analyses")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1,\"jobText\":\"Chef de projet\\nSenior.\"}"))
                .andExpect(status().isUnprocessableEntity())
                .andExpect(jsonPath("$.message")
                        .value("offre trop pauvre : 1 competence extraite"));
    }

    /** Le domaine facultatif arrive au service tel quel (D-043). */
    @Test
    void le_domaine_facultatif_est_transmis_au_service() throws Exception {
        when(analyses.analyser(anyLong(), anyString(), org.mockito.ArgumentMatchers.any()))
                .thenReturn(unResultat(0.5));

        mvc.perform(post("/api/analyses")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1,\"jobText\":\"T\\nC.\",\"domain\":\"genie-logiciel\"}"))
                .andExpect(status().isOk());

        verify(analyses).analyser(1L, "T\nC.", "genie-logiciel");
    }

    /**
     * Omettre le domaine est permis, et la reponse le DECLARE non evaluable.
     *
     * <p>C'est l'objet de D-043 : l'interface doit afficher « non evaluable :
     * domaine non precise » et non un zero, parce qu'un vrai zero existe par
     * ailleurs -- celui du domaine {@code autre} (D-042).
     */
    @Test
    void sans_domaine_la_reponse_marque_la_formation_non_evaluable() throws Exception {
        when(analyses.analyser(anyLong(), anyString(), org.mockito.ArgumentMatchers.isNull()))
                .thenReturn(new MatchDtos.MatchVue(
                        null, "COLLEE", null, null, null, null, 0.4211, 42,
                        new MatchDtos.SousScoresVue(0.4, 0.5, 0.0, 0.6),
                        List.of(), List.of(), "frozen-v1", false, null));

        mvc.perform(post("/api/analyses")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1,\"jobText\":\"T\\nC.\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.educationEvaluable").value(false))
                .andExpect(jsonPath("$.sousScores.education").value(0.0));
    }

    /** Un domaine hors des douze valeurs du schema : 400, et la liste est donnee. */
    @Test
    void un_domaine_inconnu_rend_400_et_enumere_les_valeurs_admises() throws Exception {
        when(analyses.analyser(anyLong(), anyString(), org.mockito.ArgumentMatchers.any()))
                .thenThrow(new AnalyseService.DomaineInconnu("fullstak"));

        mvc.perform(post("/api/analyses")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cvId\":1,\"jobText\":\"T\\nC.\",\"domain\":\"fullstak\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message")
                        .value(org.hamcrest.Matchers.containsString("genie-logiciel")));
    }

    // =========================================================================
    // Section 14 : le vocabulaire
    // =========================================================================

    /**
     * Aucun message d'erreur n'emploie le vocabulaire interdit.
     *
     * <p>La section 14 interdit « non eligible », « candidature impossible »,
     * « vous ne pouvez pas postuler », « rejete ». Un refus porte toujours sur un
     * DOCUMENT ou sur une entree, jamais sur une candidate.
     */
    @Test
    void aucun_message_d_erreur_n_emploie_le_vocabulaire_interdit() throws Exception {
        when(matchs.classer(eq(1L), isNull())).thenThrow(new MatchService.CatalogueVide());
        when(matchs.consulter(99L)).thenThrow(new MatchService.MatchIntrouvable(99L));
        when(analyses.analyser(anyLong(), anyString(), org.mockito.ArgumentMatchers.any()))
                .thenThrow(new AiRefus("document probablement scanne ou inexploitable"));

        List<String> corps = List.of(
                mvc.perform(post("/api/matches").contentType(MediaType.APPLICATION_JSON)
                                .content("{\"cvId\":1}"))
                        .andReturn().getResponse().getContentAsString(),
                mvc.perform(get("/api/matches/99"))
                        .andReturn().getResponse().getContentAsString(),
                mvc.perform(post("/api/analyses").contentType(MediaType.APPLICATION_JSON)
                                .content("{\"cvId\":1,\"jobText\":\"T\\nC.\"}"))
                        .andReturn().getResponse().getContentAsString(),
                mvc.perform(post("/api/analyses").contentType(MediaType.APPLICATION_JSON)
                                .content("{\"cvId\":1,\"jobText\":\"\"}"))
                        .andReturn().getResponse().getContentAsString());

        for (String reponse : corps) {
            String minuscules = reponse.toLowerCase(java.util.Locale.ROOT);
            assertThat(minuscules).doesNotContain("non eligible", "non éligible",
                    "candidature impossible", "vous ne pouvez pas postuler", "rejet");
        }
    }

    // =========================================================================

    private static MatchDtos.MatchVue unResultat(double score) {
        return new MatchDtos.MatchVue(
                null, "JOB-103", "Ingenieur QA", "AVIDEA", "job", "genie-logiciel",
                score, (int) Math.round(100 * score),
                new MatchDtos.SousScoresVue(0.79, 0.66, 1.0, 0.58),
                List.of(new MatchDtos.CompetenceResultatVue(
                        "selenium", 2, "EXACT", "selenium", "Selenium", null,
                        List.of("Competences"), true)),
                List.of(), "frozen-v1", true, null);
    }

    private static MatchDtos.ClassementVue unClassement() {
        return new MatchDtos.ClassementVue(1L, "SYN-01", "frozen-v1",
                List.of(unResultat(0.76), unResultat(0.42)));
    }
}

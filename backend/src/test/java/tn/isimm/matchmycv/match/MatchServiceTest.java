package tn.isimm.matchmycv.match;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.mockito.Mockito;
import tn.isimm.matchmycv.ai.AiClient;
import tn.isimm.matchmycv.ai.AiContracts;
import tn.isimm.matchmycv.cv.CvService;
import tn.isimm.matchmycv.domain.Cv;
import tn.isimm.matchmycv.domain.CvSkill;
import tn.isimm.matchmycv.domain.Education;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.domain.JobSkill;
import tn.isimm.matchmycv.domain.MatchResult;
import tn.isimm.matchmycv.domain.MatchSkillResult;
import tn.isimm.matchmycv.domain.Project;
import tn.isimm.matchmycv.domain.Skill;
import tn.isimm.matchmycv.repository.CvRepository;
import tn.isimm.matchmycv.repository.JobRepository;
import tn.isimm.matchmycv.repository.MatchResultRepository;

/**
 * Ce que MatchService garantit SANS base de donnees ni moteur.
 *
 * <p>Ces tests ne verifient aucun score : ils verifient ce que Spring Boot fait
 * autour du score -- quelles offres il soumet, ce qu'il transmet, ce qu'il
 * enregistre, et ce qu'il refuse. Les scores, eux, sont la propriete du moteur
 * gele, et c'est le test d'identite qui les compare.
 */
class MatchServiceTest {

    private AiClient ia;
    private CvRepository cvs;
    private JobRepository offres;
    private MatchResultRepository resultats;
    private MatchService service;

    @BeforeEach
    void preparer() {
        ia = Mockito.mock(AiClient.class);
        cvs = Mockito.mock(CvRepository.class);
        offres = Mockito.mock(JobRepository.class);
        resultats = Mockito.mock(MatchResultRepository.class);
        service = new MatchService(ia, cvs, offres, resultats);
        when(resultats.save(any())).thenAnswer(appel -> appel.getArgument(0));
    }

    // =========================================================================
    // Cloisonnement corpus / catalogue (R12)
    // =========================================================================

    /**
     * Demander une offre du corpus par sa cle primaire echoue, et le moteur n'est
     * meme pas appele.
     *
     * <p>C'est le trou qu'un filtre sur le catalogue ne bouche pas : la liste
     * n'aurait pas montre l'offre, mais {@code jobId} la designe directement. R12
     * exige que l'evaluation et l'application ne se melangent jamais, et une
     * offre du corpus notee dans l'application serait exactement ce melange.
     */
    @Test
    void une_offre_du_corpus_demandee_par_son_identifiant_est_introuvable() {
        Cv cv = unCv();
        Job duCorpus = uneOffre("JOB-01", "genie-logiciel");
        duCorpus.setOrigin("CORPUS");
        when(cvs.findById(1L)).thenReturn(Optional.of(cv));
        when(offres.findById(42L)).thenReturn(Optional.of(duCorpus));

        assertThatThrownBy(() -> service.classer(1L, 42L))
                .isInstanceOf(MatchService.OffreIntrouvable.class);

        verifyNoInteractions(ia);
        verify(resultats, never()).save(any());
    }

    @Test
    void le_catalogue_se_lit_par_origine_publiee() {
        Cv cv = unCv();
        when(cvs.findById(1L)).thenReturn(Optional.of(cv));
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED"))
                .thenReturn(List.of(uneOffre("JOB-101", "autre")));
        when(ia.apparier(any(), any())).thenReturn(uneReponse("JOB-101", 0.5));

        service.classer(1L, null);

        verify(offres).findByOriginOrderByExternalIdAsc("PUBLISHED");
        verify(offres, never()).findAll();
    }

    @Test
    void un_catalogue_vide_le_dit_au_lieu_de_rendre_une_liste_vide() {
        when(cvs.findById(1L)).thenReturn(Optional.of(unCv()));
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED")).thenReturn(List.of());

        assertThatThrownBy(() -> service.classer(1L, null))
                .isInstanceOf(MatchService.CatalogueVide.class);
        verifyNoInteractions(ia);
    }

    @Test
    void un_cv_inconnu_est_refuse_avant_tout_appel_au_moteur() {
        when(cvs.findById(7L)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> service.classer(7L, null))
                .isInstanceOf(CvService.CvIntrouvable.class);
        verifyNoInteractions(ia, offres);
    }

    // =========================================================================
    // Un seul appel pour tout le catalogue (D-035)
    // =========================================================================

    /**
     * Trois offres, UN appel.
     *
     * <p>Ce n'est pas une economie de requetes. L'encodeur met ses vecteurs en
     * cache par texte, et la composition des lots passes a {@code encode} deplace
     * les scores de 2 a 5e-9 (D-035). Un appel par offre rendrait donc le
     * classement dependant du decoupage des appels, et la section 7 exige
     * l'inverse : meme entree, meme resultat.
     */
    @Test
    void tout_le_catalogue_part_en_un_seul_appel_au_moteur() {
        when(cvs.findById(1L)).thenReturn(Optional.of(unCv()));
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED")).thenReturn(List.of(
                uneOffre("JOB-101", "autre"),
                uneOffre("JOB-102", "ia"),
                uneOffre("JOB-103", "genie-logiciel")));
        when(ia.apparier(any(), any())).thenReturn(uneReponse(
                List.of("JOB-102", "JOB-103", "JOB-101"), List.of(0.8, 0.6, 0.2)));

        service.classer(1L, null);

        ArgumentCaptor<List<AiContracts.JobPayload>> capture = captureOffres();
        verify(ia, times(1)).apparier(any(), capture.capture());
        assertThat(capture.getValue()).hasSize(3);
    }

    /**
     * L'ordre rendu est celui du moteur, pas celui du catalogue.
     *
     * <p>Retrier ici serait une seconde implementation du classement. Le moteur
     * trie sur les valeurs NON arrondies et departage les egalites par
     * identifiant d'offre (D-041) ; l'API rend des scores arrondis a quatre
     * decimales, donc un tri refait sur ce qui est affiche pourrait permuter deux
     * offres separees de moins de 5e-5. Le cas est reel : l'ecart consecutif le
     * plus serre mesure au test vaut 1,38e-5.
     */
    @Test
    void l_ordre_du_classement_est_celui_du_moteur_et_n_est_pas_retrie() {
        when(cvs.findById(1L)).thenReturn(Optional.of(unCv()));
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED")).thenReturn(List.of(
                uneOffre("JOB-101", "autre"),
                uneOffre("JOB-102", "ia"),
                uneOffre("JOB-103", "genie-logiciel")));
        when(ia.apparier(any(), any())).thenReturn(uneReponse(
                List.of("JOB-102", "JOB-101", "JOB-103"),
                List.of(0.7137, 0.7137, 0.7136)));

        MatchDtos.ClassementVue vue = service.classer(1L, null);

        assertThat(vue.resultats()).extracting(MatchDtos.MatchVue::offreId)
                .containsExactly("JOB-102", "JOB-101", "JOB-103");
    }

    // =========================================================================
    // Ce qui est transmis au moteur, et ce qui ne l'est pas
    // =========================================================================

    /**
     * La charge utile ne contient ni verite terrain ni URL.
     *
     * <p>La section 6.3 interdit de transmettre {@code gold_skills} et
     * {@code gold_conditions} au moteur ; la section 28 met l'URL d'offre hors
     * perimetre. Le controle porte sur le JSON reellement envoye, et non sur les
     * champs du record : c'est le JSON qui part.
     */
    @Test
    void la_charge_utile_ne_porte_ni_gold_ni_url() throws Exception {
        when(cvs.findById(1L)).thenReturn(Optional.of(unCv()));
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED"))
                .thenReturn(List.of(uneOffre("JOB-101", "autre")));
        when(ia.apparier(any(), any())).thenReturn(uneReponse("JOB-101", 0.5));

        service.classer(1L, null);

        ArgumentCaptor<List<AiContracts.JobPayload>> capture = captureOffres();
        verify(ia).apparier(any(), capture.capture());
        String envoye = new ObjectMapper().writeValueAsString(capture.getValue())
                .toLowerCase(java.util.Locale.ROOT);
        assertThat(envoye).doesNotContain("gold");
        assertThat(envoye).doesNotContain("url");
        assertThat(envoye).doesNotContain("source_url");
    }

    /**
     * Les ECRITURES d'une competence sont reconstruites depuis les preuves.
     *
     * <p>La cascade de la section 8 distingue {@code EXACT} (meme ecriture) de
     * {@code ALIAS} (ecriture differente). La colonne {@code cv_skills.raw_term}
     * n'en garde qu'une ; les preuves gardent chaque occurrence. Sans cette
     * reconstruction, un CV ecrivant « Postgres » puis « PostgreSQL » perdrait une
     * ecriture au passage par la base, et l'etiquette affichee dependrait du
     * chemin suivi.
     */
    @Test
    void les_ecritures_d_une_competence_viennent_des_preuves_et_pas_de_la_colonne() {
        Cv cv = unCv();
        cv.getSkills().clear();
        cv.addSkill(uneCompetenceCv("postgresql", "Postgres",
                "[{\"term\":\"Postgres\",\"section\":\"competences\",\"section_title\":\"\","
                        + "\"excerpt\":\"\",\"position\":3,\"section_reliable\":true},"
                        + "{\"term\":\"PostgreSQL\",\"section\":\"projets\",\"section_title\":\"\","
                        + "\"excerpt\":\"\",\"position\":9,\"section_reliable\":true}]"));
        when(cvs.findById(1L)).thenReturn(Optional.of(cv));
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED"))
                .thenReturn(List.of(uneOffre("JOB-101", "autre")));
        when(ia.apparier(any(), any())).thenReturn(uneReponse("JOB-101", 0.5));

        service.classer(1L, null);

        ArgumentCaptor<AiContracts.CvPayload> capture =
                ArgumentCaptor.forClass(AiContracts.CvPayload.class);
        verify(ia).apparier(capture.capture(), any());
        assertThat(capture.getValue().skills()).hasSize(1);
        assertThat(capture.getValue().skills().get(0).terms())
                .containsExactly("Postgres", "PostgreSQL");
    }

    // =========================================================================
    // Persistance
    // =========================================================================

    /** Les quatre sous-scores sont enregistres tels quels, aucun n'est recompose. */
    @Test
    void les_quatre_sous_scores_sont_enregistres_sans_etre_recalcules() {
        when(cvs.findById(1L)).thenReturn(Optional.of(unCv()));
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED"))
                .thenReturn(List.of(uneOffre("JOB-101", "autre")));
        AiContracts.MatchResponse reponse = uneReponse("JOB-101", 0.7642);
        when(ia.apparier(any(), any())).thenReturn(reponse);

        service.classer(1L, null);

        ArgumentCaptor<MatchResult> capture = ArgumentCaptor.forClass(MatchResult.class);
        verify(resultats).save(capture.capture());
        MatchResult ligne = capture.getValue();
        AiContracts.Subscores attendus = reponse.results().get(0).subscores();
        assertThat(ligne.getScore()).isEqualTo(0.7642);
        assertThat(ligne.getScoreSkills()).isEqualTo(attendus.skills());
        assertThat(ligne.getScoreProjects()).isEqualTo(attendus.projects());
        assertThat(ligne.getScoreEducation()).isEqualTo(attendus.education());
        assertThat(ligne.getScoreGlobal()).isEqualTo(attendus.globalScore());
        assertThat(ligne.getConfigVersion()).isEqualTo("frozen-v1");
    }

    /**
     * Reclasser deux fois met a jour la ligne, il n'en ajoute pas une.
     *
     * <p>La section 16 impose l'unicite {@code (cv, job, config)}. Sans relecture
     * prealable, un second classement violerait la contrainte -- la base
     * refuserait, mais au milieu d'une transaction et avec un message de base de
     * donnees. Et les lignes de detail sont REMPLACEES : une competence passee de
     * {@code MISSING} a {@code ALIAS} ne doit pas figurer deux fois.
     */
    @Test
    void reclasser_met_a_jour_la_ligne_existante_et_remplace_ses_details() {
        Cv cv = unCv();
        Job offre = uneOffre("JOB-101", "autre");
        MatchResult deja = new MatchResult();
        deja.setCv(cv);
        deja.setJob(offre);
        MatchSkillResult ancien = new MatchSkillResult();
        ancien.setJobSkill("kafka");
        ancien.setWeight(2);
        ancien.setLabel("MISSING");
        deja.addSkill(ancien);

        when(cvs.findById(1L)).thenReturn(Optional.of(cv));
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED")).thenReturn(List.of(offre));
        when(resultats.findByCvIdAndJobIdAndConfigVersion(any(), any(), any()))
                .thenReturn(Optional.of(deja));
        when(ia.apparier(any(), any())).thenReturn(uneReponse("JOB-101", 0.5));

        service.classer(1L, null);

        ArgumentCaptor<MatchResult> capture = ArgumentCaptor.forClass(MatchResult.class);
        verify(resultats).save(capture.capture());
        assertThat(capture.getValue()).isSameAs(deja);
        assertThat(capture.getValue().getSkills())
                .as("les details de l'execution precedente sont remplaces")
                .extracting(MatchSkillResult::getJobSkill)
                .containsExactly("spring-boot");
    }

    /**
     * Une competence {@code MISSING} n'emporte ni similarite ni competence du CV.
     *
     * <p>Les contraintes de la base le refusent (controlees a la migration), mais
     * ce test attrape l'erreur plus tot et la nomme. La section 8 est explicite :
     * sous tau, aucun credit partiel, donc rien a montrer en face.
     */
    @Test
    void une_competence_manquante_est_enregistree_sans_similarite() {
        when(cvs.findById(1L)).thenReturn(Optional.of(unCv()));
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED"))
                .thenReturn(List.of(uneOffre("JOB-101", "autre")));
        when(ia.apparier(any(), any())).thenReturn(new AiContracts.MatchResponse(
                List.of(new AiContracts.MatchResult(
                        "JOB-101", 0.3, 30,
                        new AiContracts.Subscores(0.3, 0.0, 0.0, 0.4),
                        List.of(new AiContracts.SkillResult(
                                // MISSING : aucune competence du CV en face, donc
                                // aucun decoupage a qualifier -- `null`, pas `true`.
                                "kafka", 2, "MISSING", null, null, null, List.of(),
                                null)),
                        List.of(), "frozen-v1", List.of())),
                "frozen-v1"));

        service.classer(1L, null);

        ArgumentCaptor<MatchResult> capture = ArgumentCaptor.forClass(MatchResult.class);
        verify(resultats).save(capture.capture());
        MatchSkillResult detail = capture.getValue().getSkills().get(0);
        assertThat(detail.getLabel()).isEqualTo("MISSING");
        assertThat(detail.getSimilarity()).isNull();
        assertThat(detail.getCvSkill()).isNull();
        assertThat(detail.getEvidence()).isEqualTo("[]");
        // `null` et non `false` : la reserve de decoupage n'est pas « douteuse »,
        // elle est INCONNUE, puisqu'il n'y a aucune preuve a qualifier (V7).
        assertThat(detail.getCvSectionReliable()).isNull();
    }

    // =========================================================================
    // Fabriques
    // =========================================================================

    private static Cv unCv() {
        Cv cv = new Cv();
        cv.setLabel("SYN-01");
        cv.setRawText("Texte du CV.");
        cv.setWarnings("[]");
        cv.addSkill(uneCompetenceCv("spring-boot", "Spring Boot", "[]"));
        Project projet = new Project();
        projet.setTitle("Gestion de stock");
        cv.addProject(projet);
        Education formation = new Education();
        formation.setDegree("Licence en informatique");
        formation.setFieldDomain("informatique");
        cv.addEducation(formation);
        return cv;
    }

    private static CvSkill uneCompetenceCv(String id, String terme, String preuves) {
        Skill competence = new Skill();
        competence.setSkillId(id);
        competence.setLabel(id);
        CvSkill ligne = new CvSkill();
        ligne.setSkill(competence);
        ligne.setRawTerm(terme);
        ligne.setEvidence(preuves);
        return ligne;
    }

    private static Job uneOffre(String identifiant, String domaine) {
        Job offre = new Job();
        offre.setExternalId(identifiant);
        offre.setTitle("Titre de " + identifiant);
        offre.setCompany("Entreprise");
        offre.setDescription("Description de " + identifiant);
        offre.setOfferType("junior_job");
        offre.setDomain(domaine);
        offre.setOrigin("PUBLISHED");
        Skill competence = new Skill();
        competence.setSkillId("spring-boot");
        competence.setLabel("Spring Boot");
        JobSkill ligne = new JobSkill();
        ligne.setSkill(competence);
        ligne.setRawTerm("Spring Boot");
        ligne.setRequirement("REQUIRED");
        offre.addSkill(ligne);
        return offre;
    }

    private static AiContracts.MatchResponse uneReponse(String identifiant, double score) {
        return uneReponse(List.of(identifiant), List.of(score));
    }

    private static AiContracts.MatchResponse uneReponse(
            List<String> identifiants, List<Double> scores) {
        List<AiContracts.MatchResult> resultats = new java.util.ArrayList<>();
        for (int i = 0; i < identifiants.size(); i++) {
            double score = scores.get(i);
            resultats.add(new AiContracts.MatchResult(
                    identifiants.get(i), score, (int) Math.round(100 * score),
                    new AiContracts.Subscores(0.79, 0.66, 1.0, 0.58),
                    List.of(new AiContracts.SkillResult(
                            "spring-boot", 2, "EXACT", "spring-boot", "Spring Boot",
                            null, List.of("Competences"), true)),
                    List.of(), "frozen-v1", List.of()));
        }
        return new AiContracts.MatchResponse(resultats, "frozen-v1");
    }

    @SuppressWarnings("unchecked")
    private static ArgumentCaptor<List<AiContracts.JobPayload>> captureOffres() {
        return ArgumentCaptor.forClass(List.class);
    }
}

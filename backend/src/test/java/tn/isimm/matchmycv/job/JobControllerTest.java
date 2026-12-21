package tn.isimm.matchmycv.job;

import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.mockito.ArgumentMatchers.any;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.mock.web.MockHttpSession;
import tn.isimm.matchmycv.company.CompanyController;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.domain.JobSkill;
import tn.isimm.matchmycv.domain.Skill;
import tn.isimm.matchmycv.repository.JobRepository;

/**
 * {@code GET} et {@code POST /api/jobs} : le catalogue, et rien que le catalogue.
 *
 * <p>Le service de publication est SIMULE ici : ce qui est verifie, c'est
 * l'enveloppe HTTP -- codes, validation d'entree, forme de la reponse, et le
 * fait qu'aucune URL ne traverse. Le trajet d'ecriture est teste a part
 * ({@code PublicationServiceTest}), et contre une vraie base par
 * {@code PublicationBoutEnBoutTest}.
 */
@WebMvcTest(JobController.class)
class JobControllerTest {

    @Autowired
    private MockMvc mvc;

    @MockitoBean
    private JobRepository offres;

    /** Simule pour les lectures ; les tests de POST le programment. */
    @MockitoBean
    private PublicationService publication;

    /**
     * UNE SESSION D'ENTREPRISE CONNECTEE (D-052).
     *
     * <p>Depuis D-052, {@code POST /api/jobs} exige une session : sans elle, la
     * reponse est 401. Les tests qui verifient la publication en posent donc
     * une, et {@code publier_sans_session_est_un_401} verifie l'autre moitie --
     * sans quoi on pourrait retirer le garde sans qu'aucun test ne tombe.
     *
     * <p>Une session NEUVE a chaque appel : la partager entre deux tests les
     * coupleraient par un etat que ni l'un ni l'autre n'a cree.
     */
    private static MockHttpSession sessionConnectee() {
        MockHttpSession session = new MockHttpSession();
        session.setAttribute(CompanyController.ATTRIBUT_SESSION, 42L);
        return session;
    }

    /**
     * La lecture passe par l'origine, jamais par {@code findAll}.
     *
     * <p>R12. Une offre du corpus arrivee en base par accident resterait invisible
     * ici : le cloisonnement ne depend donc pas de la vigilance de l'appelant.
     */
    @Test
    void le_catalogue_se_lit_par_origine_et_jamais_par_findAll() throws Exception {
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED"))
                .thenReturn(List.of(uneOffre("JOB-101", "junior_job", "autre")));

        mvc.perform(get("/api/jobs"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].offreId").value("JOB-101"));

        verify(offres).findByOriginOrderByExternalIdAsc("PUBLISHED");
        verify(offres, never()).findAll();
    }

    /** Les filtres de la section 18 s'appliquent APRES la lecture par origine. */
    @Test
    void le_filtre_par_type_et_par_domaine_s_applique_apres_l_origine() throws Exception {
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED")).thenReturn(List.of(
                uneOffre("JOB-101", "junior_job", "autre"),
                uneOffre("JOB-103", "job", "genie-logiciel"),
                uneOffre("JOB-106", "job", "fullstack")));

        mvc.perform(get("/api/jobs").param("type", "job"))
                .andExpect(jsonPath("$.length()").value(2));
        mvc.perform(get("/api/jobs").param("domain", "fullstack"))
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].offreId").value("JOB-106"));
        mvc.perform(get("/api/jobs").param("type", "job").param("domain", "autre"))
                .andExpect(jsonPath("$.length()").value(0));

        verify(offres, org.mockito.Mockito.times(3))
                .findByOriginOrderByExternalIdAsc("PUBLISHED");
    }

    /**
     * Aucun champ d'URL n'est rendu, et le poids d'une competence ne l'est pas non
     * plus.
     *
     * <p>L'URL est hors perimetre (section 28) et la colonne n'existe pas en base.
     * Le poids (2 ou 1) appartient a la configuration gelee : c'est le moteur qui
     * l'applique (section 9.1), et l'exposer inviterait a le recalculer ailleurs.
     */
    @Test
    void la_vue_d_une_offre_ne_porte_ni_url_ni_poids_de_competence() throws Exception {
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED"))
                .thenReturn(List.of(uneOffre("JOB-103", "job", "genie-logiciel")));

        String corps = mvc.perform(get("/api/jobs"))
                .andReturn().getResponse().getContentAsString()
                .toLowerCase(java.util.Locale.ROOT);

        org.assertj.core.api.Assertions.assertThat(corps)
                .doesNotContain("url", "source", "poids", "weight", "gold");
        mvc.perform(get("/api/jobs"))
                .andExpect(jsonPath("$[0].competences[0].exigence").value("REQUIRED"));
    }

    @Test
    void un_catalogue_vide_rend_une_liste_vide_et_non_une_erreur() throws Exception {
        when(offres.findByOriginOrderByExternalIdAsc("PUBLISHED")).thenReturn(List.of());

        mvc.perform(get("/api/jobs"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(0));
    }


    // ------------------------------------------------------------------ POST

    private static final String CORPS = """
            {
              "titre": "Stage developpeur backend",
              "entreprise": "Entreprise",
              "description": "Java, Spring Boot et PostgreSQL requis.",
              "type": "internship",
              "domaine": "backend",
              "localisation": "Sousse"
            }
            """;

    @Test
    void publier_rend_201_et_l_offre_telle_que_le_catalogue_la_rendra() throws Exception {
        // La reponse est une OffreVue : l'entreprise voit AUSSITOT ce que le
        // moteur a compris de son texte. C'est la contrepartie du refus a moins
        // de 3 competences, et le seul moyen de corriger une annonce mal redigee.
        when(publication.publier(any(), any())).thenReturn(uneOffre("JOB-108", "internship", "backend"));

        mvc.perform(post("/api/jobs").session(sessionConnectee()).contentType(MediaType.APPLICATION_JSON).content(CORPS))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.offreId").value("JOB-108"))
                .andExpect(jsonPath("$.competences[0].competenceId").value("selenium"))
                .andExpect(jsonPath("$.competences[0].exigence").value("REQUIRED"));
    }

    @Test
    void la_reponse_ne_porte_aucun_champ_d_identifiant_recu_ni_d_url() throws Exception {
        // Section 28 : l'URL d'offre est hors perimetre M1, et la colonne
        // n'existe meme pas en base. Le controle porte sur le CORPS ENTIER, pas
        // sur une liste de champs attendus : un champ ajoute un jour serait vu.
        when(publication.publier(any(), any())).thenReturn(uneOffre("JOB-108", "job", "fullstack"));

        String corps = mvc.perform(
                        post("/api/jobs").session(sessionConnectee()).contentType(MediaType.APPLICATION_JSON).content(CORPS))
                .andExpect(status().isCreated())
                .andReturn().getResponse().getContentAsString();

        org.assertj.core.api.Assertions.assertThat(corps)
                .doesNotContain("url").doesNotContain("Url").doesNotContain("URL")
                .doesNotContain("http").doesNotContain("gold");
    }

    @Test
    void un_titre_vide_est_un_400_et_le_moteur_n_est_pas_appele() throws Exception {
        // L'entree est fautive, le serveur va bien. Un 500 ici dirait le
        // contraire -- c'est le defaut corrige le 2026-12-06 sur un libelle de CV.
        String sansTitre = CORPS.replace("\"Stage developpeur backend\"", "\"   \"");

        mvc.perform(post("/api/jobs").session(sessionConnectee()).contentType(MediaType.APPLICATION_JSON).content(sansTitre))
                .andExpect(status().isBadRequest());

        verify(publication, never()).publier(any(), any());
    }

    @Test
    void une_description_au_dela_de_20000_caracteres_est_refusee() throws Exception {
        // Meme plafond que le texte colle de la section 17.2. Le refus est une
        // validation d'entree, pas une troncature silencieuse : tronquer
        // changerait les competences extraites sans le dire.
        String trop = CORPS.replace("Java, Spring Boot et PostgreSQL requis.", "a".repeat(20_001));

        mvc.perform(post("/api/jobs").session(sessionConnectee()).contentType(MediaType.APPLICATION_JSON).content(trop))
                .andExpect(status().isBadRequest());

        verify(publication, never()).publier(any(), any());
    }

    @Test
    void un_type_inconnu_est_un_400_qui_nomme_les_valeurs_admises() throws Exception {
        when(publication.publier(any(), any())).thenThrow(
                new PublicationService.ChampInvalide("type", "stage", TypesOffre.VALEURS));

        mvc.perform(post("/api/jobs").session(sessionConnectee())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(CORPS.replace("internship", "stage")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value(
                        org.hamcrest.Matchers.containsString("internship")));
    }

    @Test
    void moins_de_trois_competences_rend_422_avec_le_message_du_moteur() throws Exception {
        // Section 7.6, et le message vient du moteur TEL QUEL : c'est lui qui
        // sait pourquoi l'offre est trop pauvre. Cas reels du corpus : un poste
        // de chef de projet senior, un poste de relation client intitule
        // « informaticien ».
        when(publication.publier(any(), any())).thenThrow(
                new tn.isimm.matchmycv.ai.AiRefus("2 competences extraites, minimum 3"));

        mvc.perform(post("/api/jobs").session(sessionConnectee()).contentType(MediaType.APPLICATION_JSON).content(CORPS))
                .andExpect(status().isUnprocessableEntity())
                .andExpect(jsonPath("$.message").value(
                        org.hamcrest.Matchers.containsString("minimum 3")));
    }

    /** Le meme corps, plus un identifiant et une origine que personne n'accepte. */
    private static final String CORPS_AVEC_CHAMPS_EN_TROP = """
            {
              "offreId": "JOB-103",
              "origine": "CORPUS",
              "titre": "Stage developpeur backend",
              "entreprise": "Entreprise",
              "description": "Java, Spring Boot et PostgreSQL requis.",
              "type": "internship",
              "domaine": "backend",
              "localisation": "Sousse"
            }
            """;

    @Test
    void un_identifiant_glisse_dans_le_corps_est_IGNORE() throws Exception {
        // Sans comptes, c'est la protection qui compte : un identifiant accepte
        // permettrait d'ECRASER JOB-103, l'upsert etant idempotent. Jackson
        // ignore les champs inconnus par defaut -- ce test fixe ce comportement,
        // pour qu'une configuration future ne le change pas en silence.
        when(publication.publier(any(), any())).thenReturn(uneOffre("JOB-108", "internship", "backend"));

        mvc.perform(post("/api/jobs").session(sessionConnectee())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(CORPS_AVEC_CHAMPS_EN_TROP))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.offreId").value("JOB-108"));
    }

    private static Job uneOffre(String identifiant, String type, String domaine) {
        Job offre = new Job();
        offre.setExternalId(identifiant);
        offre.setTitle("Titre de " + identifiant);
        offre.setCompany("Entreprise");
        offre.setDescription("Description.");
        offre.setOfferType(type);
        offre.setDomain(domaine);
        offre.setOrigin("PUBLISHED");
        Skill competence = new Skill();
        competence.setSkillId("selenium");
        competence.setLabel("Selenium");
        JobSkill ligne = new JobSkill();
        ligne.setSkill(competence);
        ligne.setRawTerm("Selenium");
        ligne.setRequirement("REQUIRED");
        offre.addSkill(ligne);
        return offre;
    }

    /**
     * SANS SESSION, 401 -- ET LE SERVICE DE PUBLICATION N'EST PAS APPELE (D-052).
     *
     * <p>C'est l'autre moitie du garde, et c'est celle qui compte : les autres
     * tests de POST posent une session, donc ils passeraient tous si le garde
     * etait retire. Celui-ci est le seul a tomber dans ce cas.
     *
     * <p>Le corps envoye est VALIDE. Un corps invalide rendrait 400 par la
     * validation, qui s'applique avant la methode : le test prouverait alors que
     * la validation fonctionne, pas que l'acces est garde.
     */
    @Test
    void publier_sans_session_est_un_401_et_le_moteur_n_est_pas_appele() throws Exception {
        mvc.perform(post("/api/jobs").contentType(MediaType.APPLICATION_JSON).content(CORPS))
                .andExpect(status().isUnauthorized());

        verify(publication, never()).publier(any(), any());
    }

    /**
     * Une session qui ne porte PAS l'attribut d'entreprise ne vaut pas une
     * connexion.
     *
     * <p>Un cookie de session existe des la premiere requete, bien avant toute
     * connexion : si le garde se contentait de constater qu'une session existe,
     * il laisserait passer n'importe quel visiteur. C'est l'ATTRIBUT qui fait
     * foi.
     */
    @Test
    void une_session_sans_attribut_d_entreprise_ne_vaut_pas_une_connexion() throws Exception {
        mvc.perform(post("/api/jobs")
                        .session(new MockHttpSession())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(CORPS))
                .andExpect(status().isUnauthorized());

        verify(publication, never()).publier(any(), any());
    }

    /**
     * L'IDENTIFIANT DU PUBLIEUR VIENT DE LA SESSION, et il atteint le service.
     *
     * <p>Sans cette verification, le garde pourrait etre pose sans que l'offre
     * soit jamais attribuee : elle entrerait en base avec
     * {@code company_id = NULL}, donc sans proprietaire, et la propriete -- la
     * seule chose qu'un compte prouve reellement -- serait perdue en silence.
     */
    @Test
    void l_identifiant_du_publieur_vient_de_la_session_et_non_du_corps() throws Exception {
        when(publication.publier(any(), any()))
                .thenReturn(uneOffre("JOB-108", "internship", "backend"));

        mvc.perform(post("/api/jobs")
                        .session(sessionConnectee())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(CORPS))
                .andExpect(status().isCreated());

        verify(publication).publier(any(), org.mockito.ArgumentMatchers.eq(42L));
    }
}

package tn.isimm.matchmycv.cv;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyBoolean;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.time.OffsetDateTime;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import tn.isimm.matchmycv.ai.AiRefus;
import tn.isimm.matchmycv.web.GestionnaireErreurs;

/**
 * Les controles de securite de la section 27, verifies un par un.
 *
 * <p>Pourquoi ce nom plutot que {@code CvControllerTest} : sur la machine de
 * developpement, le fichier de classe compile sous ce dernier nom etait
 * SUPPRIME quelques secondes apres sa creation, par un processus qui n'a pas
 * ete identifie -- et a tout emplacement, y compris hors du projet. Surefire
 * declarait alors « Unable to create test class », message sans rapport avec le
 * contenu. Le MEME contenu, sous un autre nom de classe, survit. Le nom est
 * donc deliberement different, et il decrit mieux ce qui est teste : le
 * televersement d'un CV.
 *
 * <p>Le service est simule : ce qui est teste ici, c'est le refus AVANT tout
 * appel au moteur. Un fichier de 6 Mo ou un exécutable renomme en {@code .pdf}
 * ne doit pas atteindre l'extraction.
 */
@WebMvcTest(CvController.class)
@org.springframework.context.annotation.Import(GestionnaireErreurs.class)
class TeleversementCvTest {

    @Autowired
    private MockMvc mvc;

    @MockitoBean
    private CvService service;

    /**
     * Un contenu qui n'est pas un PDF : ici une image PNG.
     *
     * <p>La premiere version de ce test utilisait la signature d'un executable
     * Windows ({@code MZ...}), qui est le cas le plus parlant. Mais l'antivirus
     * de la machine a verrouille le FICHIER DE CLASSE compile, qui portait
     * alors cette signature dans sa table de constantes : le fichier existait,
     * faisait 8 940 octets, et sa lecture rendait « acces refuse ». Surefire
     * declarait « Unable to create test class », sans aucun rapport avec ce que
     * le test verifie, et la cause a pris une heure a trouver.
     *
     * <p>Une signature PNG prouve exactement la meme chose -- le fichier ne
     * commence pas par {@code %PDF} -- sans mettre un faux positif d'antivirus
     * sur le chemin de qui clonera le depot.
     */
    private static final byte[] PAS_UN_PDF = {
            (byte) 0x89, 'P', 'N', 'G', 0x0d, 0x0a, 0x1a, 0x0a
    };

    private static MockMultipartFile pdf(String nom, byte[] contenu) {
        return new MockMultipartFile("file", nom, MediaType.APPLICATION_PDF_VALUE, contenu);
    }

    private static CvDtos.CvVue vue() {
        return new CvDtos.CvVue(7L, "CV-01", true, OffsetDateTime.now(),
                List.of(), List.of(), List.of(), List.of());
    }

    @Test
    void un_pdf_valide_est_accepte_et_rend_201() throws Exception {
        when(service.enregistrer(any(), anyString(), anyBoolean())).thenReturn(vue());

        mvc.perform(multipart("/api/cvs")
                        .file(pdf("cv.pdf", "%PDF-1.4 contenu".getBytes()))
                        .param("label", "CV-01"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.id").value(7))
                .andExpect(jsonPath("$.label").value("CV-01"));
    }

    @Test
    void un_fichier_de_plus_de_5_mo_est_refuse_avant_le_moteur() throws Exception {
        byte[] trop = new byte[CvController.TAILLE_MAX + 1];
        trop[0] = '%';
        trop[1] = 'P';
        trop[2] = 'D';
        trop[3] = 'F';

        mvc.perform(multipart("/api/cvs").file(pdf("gros.pdf", trop))
                        .param("label", "CV-02"))
                .andExpect(status().isPayloadTooLarge());

        verify(service, never()).enregistrer(any(), anyString(), anyBoolean());
    }

    @Test
    void un_fichier_qui_n_est_pas_un_pdf_est_refuse_sur_sa_signature() throws Exception {
        // Le type declare est `application/pdf` et le nom finit par `.pdf` :
        // seul le CONTENU trahit le fichier. C'est pourquoi la section 27
        // demande la signature EN PLUS du type MIME -- un nom et un type sont
        // choisis par le client et ne prouvent rien.
        mvc.perform(multipart("/api/cvs")
                        .file(pdf("piege.pdf", PAS_UN_PDF))
                        .param("label", "CV-03"))
                .andExpect(status().isUnsupportedMediaType());

        verify(service, never()).enregistrer(any(), anyString(), anyBoolean());
    }

    @Test
    void un_type_declare_autre_que_pdf_est_refuse() throws Exception {
        MockMultipartFile faux = new MockMultipartFile("file", "cv.pdf",
                MediaType.TEXT_PLAIN_VALUE, "%PDF-1.4 contenu".getBytes());

        mvc.perform(multipart("/api/cvs").file(faux).param("label", "CV-04"))
                .andExpect(status().isUnsupportedMediaType());
    }

    @Test
    void un_fichier_vide_est_refuse() throws Exception {
        mvc.perform(multipart("/api/cvs").file(pdf("vide.pdf", new byte[0]))
                        .param("label", "CV-05"))
                .andExpect(status().isBadRequest());
    }

    @Test
    void un_libelle_qui_ressemble_a_un_nom_de_personne_est_refuse() throws Exception {
        // Section 27 : le libelle est ANONYME. Le motif n'accepte ni espace ni
        // accent, donc « Chayma Zayati » ne peut pas devenir un libelle de CV.
        mvc.perform(multipart("/api/cvs")
                        .file(pdf("cv.pdf", "%PDF-1.4 contenu".getBytes()))
                        .param("label", "Prenom Nom"))
                .andExpect(status().isBadRequest());

        verify(service, never()).enregistrer(any(), anyString(), anyBoolean());
    }

    @Test
    void un_pdf_inexploitable_rend_422_avec_le_message_du_moteur() throws Exception {
        when(service.enregistrer(any(), anyString(), anyBoolean()))
                .thenThrow(new AiRefus("document probablement scanne ou inexploitable"));

        mvc.perform(multipart("/api/cvs")
                        .file(pdf("scanne.pdf", "%PDF-1.4 image".getBytes()))
                        .param("label", "CV-06"))
                .andExpect(status().isUnprocessableEntity())
                .andExpect(jsonPath("$.message").value(
                        "document probablement scanne ou inexploitable"));
    }

    @Test
    void un_cv_inconnu_rend_404() throws Exception {
        when(service.consulter(99L)).thenThrow(new CvService.CvIntrouvable(99L));

        mvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/cvs/99"))
                .andExpect(status().isNotFound());
    }

    @Test
    void aucun_message_d_erreur_n_emploie_le_vocabulaire_interdit() throws Exception {
        // Section 14 : « non eligible », « candidature impossible », « rejete »
        // sont interdits. Un refus porte sur un DOCUMENT, jamais sur un
        // candidat.
        when(service.enregistrer(any(), anyString(), anyBoolean()))
                .thenThrow(new AiRefus("document probablement scanne ou inexploitable"));

        String corps = mvc.perform(multipart("/api/cvs")
                        .file(pdf("scanne.pdf", "%PDF-1.4 image".getBytes()))
                        .param("label", "CV-07"))
                .andReturn().getResponse().getContentAsString()
                .toLowerCase(java.util.Locale.ROOT);

        for (String interdit : List.of("non eligible", "non éligible",
                "candidature impossible", "vous ne pouvez pas postuler", "rejet")) {
            org.assertj.core.api.Assertions.assertThat(corps).doesNotContain(interdit);
        }
    }
}

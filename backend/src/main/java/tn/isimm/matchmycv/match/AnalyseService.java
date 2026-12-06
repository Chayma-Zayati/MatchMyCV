package tn.isimm.matchmycv.match;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tn.isimm.matchmycv.ai.AiClient;
import tn.isimm.matchmycv.ai.AiContracts;
import tn.isimm.matchmycv.cv.CvService;
import tn.isimm.matchmycv.domain.Cv;
import tn.isimm.matchmycv.repository.CvRepository;

/**
 * Troisieme parcours de la section 17.1 : « j'ai trouve une offre ailleurs ».
 *
 * <p>RIEN N'EST ENREGISTRE. La section 17.1 l'ecrit (« rien n'est enregistre »),
 * la section 16 le redit (« les textes colles ne creent aucune ligne ») et la
 * section 27 en donne la raison : le texte colle n'est pas conserve. Le service
 * est donc {@code readOnly} -- ce n'est pas une optimisation, c'est la garantie
 * que meme une erreur de programmation future ne pourra pas ecrire depuis ici.
 * Un test compte les lignes des neuf tables avant et apres.
 *
 * <p>AUCUNE URL. La section 28 met « URL d'offre, scraping, crawler » hors
 * perimetre : le texte est colle par la candidate, jamais recupere depuis une
 * adresse. Il n'existe aucun champ pour en recevoir une.
 *
 * <p>ECART DE SPECIFICATION A CONNAITRE, non resolu ici. La section 26 demande
 * qu'« un texte colle et la meme offre enregistree donnent exactement le meme
 * score ». Ce n'est pas atteignable pour une offre dont le DOMAINE compte : la
 * section 17.2 fixe le corps a {@code {cvId, jobText}}, un texte colle ne porte
 * donc pas de domaine, et la section 9.3 fait alors {@code S_education = 0} --
 * comportement prevu et non erreur. Les trois autres sous-scores, eux, ne
 * dependent que du texte et sont identiques. Les tests mesurent les deux cas
 * plutot que de choisir celui qui arrange.
 */
@Service
public class AnalyseService {

    /** Section 17.2 : le texte colle est limite a 20 000 caracteres. */
    public static final int LONGUEUR_MAX = 20_000;

    /**
     * L'identifiant donne a une offre collee.
     *
     * <p>Ce n'est pas un identifiant du catalogue, et il ne peut pas en devenir
     * un : aucune ligne n'est ecrite. Il sert uniquement a apparier la reponse du
     * moteur, qui classe par identifiant.
     */
    static final String ID_OFFRE_COLLEE = "COLLEE";

    private final AiClient ia;
    private final CvRepository cvs;
    private final ObjectMapper json = new ObjectMapper();

    public AnalyseService(AiClient ia, CvRepository cvs) {
        this.ia = ia;
        this.cvs = cvs;
    }

    @Transactional(readOnly = true)
    public MatchDtos.MatchVue analyser(Long cvId, String texteOffre) {
        Cv cv = cvs.findById(cvId).orElseThrow(() -> new CvService.CvIntrouvable(cvId));

        Decoupe decoupe = decouper(texteOffre);
        AiContracts.ExtractJobResponse extrait =
                ia.extraireOffre(decoupe.titre(), decoupe.description());

        AiContracts.JobPayload offre = new AiContracts.JobPayload(
                ID_OFFRE_COLLEE,
                decoupe.titre(),
                decoupe.description(),
                null,
                extrait.skills());

        AiContracts.MatchResponse reponse =
                ia.apparier(Payloads.cv(cv, json), List.of(offre));
        AiContracts.MatchResult resultat = reponse.results().get(0);
        return MatchService.vue(null, null, resultat, null);
    }

    /**
     * Separe l'intitule du corps : premiere ligne non vide, puis le reste.
     *
     * <p>Pourquoi une regle aussi simple, et pourquoi elle est ECRITE ici : le
     * moteur attend {@code title} et {@code description} separes, parce que la
     * section 7.6 extrait les competences des deux. Un texte colle arrive d'un
     * seul bloc. Toute regle plus savante -- reconnaitre un intitule par sa
     * casse, sa longueur, sa position -- serait une seconde segmentation, non
     * testee, et la section 15 n'en veut pas.
     *
     * <p>Consequence assumee : si la candidate colle une ligne de bandeau avant
     * l'intitule, c'est elle qui devient le titre. Le moteur extrait quand meme
     * les competences du corps, et la section 7.6 refuse l'offre si elle en
     * trouve moins de trois.
     */
    static Decoupe decouper(String texte) {
        String[] lignes = texte.split("\\R", -1);
        int debut = 0;
        while (debut < lignes.length && lignes[debut].isBlank()) {
            debut++;
        }
        if (debut == lignes.length) {
            throw new TexteVide();
        }
        String titre = lignes[debut].strip();
        StringBuilder corps = new StringBuilder();
        for (int i = debut + 1; i < lignes.length; i++) {
            if (corps.length() > 0) {
                corps.append('\n');
            }
            corps.append(lignes[i]);
        }
        return new Decoupe(titre, corps.toString().strip());
    }

    record Decoupe(String titre, String description) {
    }

    public static class TexteVide extends RuntimeException {
        public TexteVide() {
            super("Le texte de l'offre est vide.");
        }
    }
}

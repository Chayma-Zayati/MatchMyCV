package tn.isimm.matchmycv.cv;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tn.isimm.matchmycv.ai.AiClient;
import tn.isimm.matchmycv.ai.AiContracts;
import tn.isimm.matchmycv.domain.Cv;
import tn.isimm.matchmycv.domain.CvSkill;
import tn.isimm.matchmycv.domain.Education;
import tn.isimm.matchmycv.domain.Project;
import tn.isimm.matchmycv.domain.Skill;
import tn.isimm.matchmycv.repository.CvRepository;
import tn.isimm.matchmycv.repository.SkillRepository;

/**
 * Televerse un CV, le fait extraire par le moteur, et conserve le resultat.
 *
 * <p>Ce service n'extrait rien et ne calcule rien : il appelle FastAPI,
 * <strong>verifie</strong> ce qui revient, puis enregistre. La verification est
 * une exigence explicite de la section 15 : « Spring Boot verifie qu'une
 * competence renvoyee par FastAPI appartient au dictionnaire versionne avant de
 * l'enregistrer ».
 *
 * <p>Pourquoi cette verification compte alors que les deux services lisent le
 * meme {@code skills.yaml} : la base, elle, tient sa table {@code skills} d'une
 * migration. Si l'une des trois sources derivait un jour, l'insertion
 * echouerait de toute facon sur la cle etrangere -- mais avec un message de
 * base de donnees, au milieu d'une transaction, et sans dire laquelle des
 * competences est en cause. Le controle explicite nomme le coupable.
 */
@Service
public class CvService {

    private final AiClient ia;
    private final CvRepository cvs;
    private final SkillRepository competences;
    private final StockagePdf stockage;
    private final ObjectMapper json = new ObjectMapper();

    public CvService(AiClient ia, CvRepository cvs, SkillRepository competences,
                     StockagePdf stockage) {
        this.ia = ia;
        this.cvs = cvs;
        this.competences = competences;
        this.stockage = stockage;
    }

    /**
     * Analyse un PDF et enregistre tout ce qui en a ete extrait.
     *
     * @param pdf contenu du fichier televerse
     * @param libelle libelle anonyme du CV ({@code CV-07}, {@code SYN-01}...)
     * @param synthetique vrai pour un CV genere ; la section 5.2 impose que ce
     *     statut soit declare partout, donc il est stocke et affiche
     */
    @Transactional
    public CvDtos.CvVue enregistrer(byte[] pdf, String libelle, boolean synthetique) {
        if (cvs.existsByLabel(libelle)) {
            throw new LibelleDejaPris(libelle);
        }

        // L'extraction d'abord, l'ecriture ensuite : un PDF refuse par le
        // moteur ne doit laisser ni fichier sur le disque ni ligne en base.
        AiContracts.ExtractCvResponse extrait = ia.extraireCv(pdf, libelle + ".pdf");
        Map<String, Skill> dictionnaire = verifierContreLeDictionnaire(extrait.skills());

        Path chemin = stockage.ranger(pdf);

        Cv cv = new Cv();
        cv.setLabel(libelle);
        cv.setSynthetic(synthetique);
        cv.setRawText(extrait.rawText());
        cv.setPdfPath(chemin.toString());
        cv.setWarnings(enJson(extrait.warnings()));

        for (AiContracts.CvSkill trouvee : extrait.skills()) {
            CvSkill ligne = new CvSkill();
            ligne.setSkill(dictionnaire.get(trouvee.skillId()));
            ligne.setRawTerm(premierTerme(trouvee));
            ligne.setEvidence(enJson(trouvee.evidence()));
            cv.addSkill(ligne);
        }

        for (String titre : extrait.projects()) {
            Project projet = new Project();
            projet.setTitle(titre);
            cv.addProject(projet);
        }

        // Un enregistrement par domaine de formation reconnu. Le moteur
        // n'attribue PAS un domaine a une ligne de diplome precise : il
        // reconnait des domaines sur l'ensemble de la section Formation
        // (education.domaines_de_formation). Le texte de la section est donc le
        // meme sur chaque ligne, et c'est fidele a ce que le moteur sait --
        // inventer une attribution ligne par ligne serait inventer une
        // information.
        for (String domaine : extrait.educationDomains()) {
            Education formation = new Education();
            formation.setDegree(texteOuDefaut(extrait.educationText()));
            formation.setFieldDomain(domaine);
            cv.addEducation(formation);
        }

        return vue(cvs.save(cv));
    }

    /** Le CV et ce qui en a ete extrait. */
    @Transactional(readOnly = true)
    public CvDtos.CvVue consulter(Long id) {
        Cv cv = cvs.findById(id).orElseThrow(() -> new CvIntrouvable(id));
        return vue(cv);
    }

    // -------------------------------------------------------------------------

    /**
     * Toutes les competences rendues par FastAPI existent-elles dans le
     * dictionnaire versionne ?
     *
     * @return les competences de la base, par identifiant canonique
     */
    private Map<String, Skill> verifierContreLeDictionnaire(
            List<AiContracts.CvSkill> trouvees) {
        List<String> identifiants = trouvees.stream()
                .map(AiContracts.CvSkill::skillId)
                .toList();
        Map<String, Skill> connues = competences.findBySkillIdIn(identifiants).stream()
                .collect(Collectors.toMap(Skill::getSkillId, Function.identity()));
        List<String> inconnues = identifiants.stream()
                .filter(id -> !connues.containsKey(id))
                .distinct()
                .toList();
        if (!inconnues.isEmpty()) {
            throw new CompetenceHorsDictionnaire(inconnues);
        }
        return connues;
    }

    /**
     * La vue d'un CV.
     *
     * <p>Le libelle et la categorie viennent de {@code ligne.getSkill()}, et
     * non de la cle composite : celle-ci n'est renseignee par Hibernate qu'au
     * moment du flush, donc elle est nulle sur une entite qui vient d'etre
     * construite. S'appuyer dessus marcherait par accident dans la
     * transaction d'ecriture et nulle part ailleurs.
     */
    private CvDtos.CvVue vue(Cv cv) {
        List<CvDtos.CompetenceVue> vues = new ArrayList<>();
        for (CvSkill ligne : cv.getSkills()) {
            Skill competence = ligne.getSkill();
            vues.add(new CvDtos.CompetenceVue(
                    competence.getSkillId(),
                    competence.getLabel(),
                    competence.getCategory(),
                    ligne.getRawTerm() == null ? List.of() : List.of(ligne.getRawTerm()),
                    preuves(ligne.getEvidence())));
        }
        return new CvDtos.CvVue(
                cv.getId(),
                cv.getLabel(),
                cv.isSynthetic(),
                cv.getCreatedAt(),
                vues,
                cv.getProjects().stream().map(Project::getTitle).toList(),
                cv.getEducation().stream()
                        .map(f -> new CvDtos.FormationVue(f.getDegree(), f.getFieldDomain()))
                        .toList(),
                chaines(cv.getWarnings()));
    }

    private List<CvDtos.PreuveVue> preuves(String jsonb) {
        try {
            List<AiContracts.Evidence> brutes = json.readerForListOf(
                    AiContracts.Evidence.class).readValue(jsonb);
            return brutes.stream()
                    .map(p -> new CvDtos.PreuveVue(p.term(), p.section(),
                            p.sectionTitle(), p.excerpt(), p.position(),
                            p.sectionReliable()))
                    .toList();
        } catch (JsonProcessingException erreur) {
            throw new IllegalStateException("preuves illisibles en base", erreur);
        }
    }

    private List<String> chaines(String jsonb) {
        try {
            return json.readerForListOf(String.class).readValue(jsonb);
        } catch (JsonProcessingException erreur) {
            throw new IllegalStateException("avertissements illisibles en base", erreur);
        }
    }

    private String enJson(Object valeur) {
        try {
            return json.writeValueAsString(valeur);
        } catch (JsonProcessingException erreur) {
            throw new IllegalStateException("serialisation impossible", erreur);
        }
    }

    private static String premierTerme(AiContracts.CvSkill trouvee) {
        List<String> termes = trouvee.terms();
        return termes == null || termes.isEmpty() ? null : termes.get(0);
    }

    private static String texteOuDefaut(String texte) {
        // `degree` est NOT NULL. Un CV dont la section Formation est vide mais
        // dont un domaine est reconnu reste possible : on le dit, plutot que
        // d'ecrire une chaine vide qui passerait pour un diplome sans nom.
        return texte == null || texte.isBlank() ? "(non precise dans le CV)" : texte;
    }

    // --- Refus metier --------------------------------------------------------

    /** Le libelle demande existe deja : la section 16 impose son unicite. */
    public static class LibelleDejaPris extends RuntimeException {
        public LibelleDejaPris(String libelle) {
            super("Un CV porte deja le libelle " + libelle + ".");
        }
    }

    public static class CvIntrouvable extends RuntimeException {
        public CvIntrouvable(Long id) {
            super("Aucun CV d'identifiant " + id + ".");
        }
    }

    /**
     * FastAPI a rendu une competence absente du dictionnaire de la base.
     *
     * <p>Ce n'est pas une erreur de l'utilisatrice : c'est le signe que les
     * trois sources -- {@code skills.yaml}, la migration V4 et le moteur
     * charge -- ont divergé. L'enregistrement est refuse, parce qu'accepter
     * une competence inconnue remplirait la base de donnees que le moteur
     * evalue ne sait pas interpreter.
     */
    public static class CompetenceHorsDictionnaire extends RuntimeException {
        public CompetenceHorsDictionnaire(List<String> inconnues) {
            super("Competences absentes du dictionnaire versionne : "
                    + String.join(", ", inconnues)
                    + ". Le dictionnaire de la base et celui du moteur ont diverge.");
        }
    }
}

package tn.isimm.matchmycv.match;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import tn.isimm.matchmycv.ai.AiContracts;
import tn.isimm.matchmycv.domain.Cv;
import tn.isimm.matchmycv.domain.CvSkill;
import tn.isimm.matchmycv.domain.Education;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.domain.JobSkill;
import tn.isimm.matchmycv.domain.Project;

/**
 * Reconstitue les charges utiles de {@code /ai/match} depuis la base.
 *
 * <p>POURQUOI CETTE CLASSE EXISTE, ET POURQUOI ELLE EST PARTAGEE
 *
 * <p>Les trois parcours de la section 17.1 -- classer le catalogue, verifier une
 * offre seule, analyser un texte colle -- doivent rendre le MEME score pour le
 * meme CV et le meme texte d'offre. La regle n'est tenable que si un seul code
 * fabrique la charge utile du CV. Deux constructions, meme tres proches,
 * suffiraient a la rompre : il manquerait un terme ici, un projet la, et l'ecart
 * ne se verrait qu'a la quatrieme decimale.
 *
 * <p>Rien n'est calcule ici. Aucune formule, aucun poids, aucun seuil : la
 * section 15 reserve cela au moteur, et le poids d'une competence n'est meme pas
 * transporte (voir {@code schemas.py}, {@code JobSkill}).
 *
 * <p>CE QUI N'EST JAMAIS TRANSMIS : ni {@code gold_skills}, ni
 * {@code gold_conditions}, ni {@code source_url}. La section 6.3 l'interdit, et
 * la base ne porte meme pas la derniere colonne.
 */
final class Payloads {

    private Payloads() {
    }

    /**
     * Le CV tel que {@code /ai/extract-cv} l'avait rendu, relu depuis la base.
     *
     * <p>Les ECRITURES de chaque competence sont reconstruites depuis les
     * preuves, et non depuis la seule colonne {@code raw_term}. Ce detail n'est
     * pas cosmetique : la cascade de la section 8 distingue {@code EXACT} (meme
     * ecriture) de {@code ALIAS} (ecriture differente). Un CV qui ecrit
     * « Postgres » puis « PostgreSQL » porte deux ecritures, la colonne n'en
     * garde qu'une, et l'etiquette affichee changerait selon qu'on vient de la
     * base ou du moteur. Les preuves, elles, gardent chaque occurrence.
     */
    static AiContracts.CvPayload cv(Cv cv, ObjectMapper json) {
        List<AiContracts.CvSkill> competences = new ArrayList<>();
        for (CvSkill ligne : cv.getSkills()) {
            List<AiContracts.Evidence> preuves = preuves(ligne.getEvidence(), json);
            competences.add(new AiContracts.CvSkill(
                    ligne.getSkill().getSkillId(),
                    ecritures(ligne, preuves),
                    preuves));
        }
        return new AiContracts.CvPayload(
                cv.getRawText(),
                competences,
                cv.getProjects().stream().map(Project::getTitle).toList(),
                cv.getEducation().stream().map(Education::getFieldDomain).toList(),
                chaines(cv.getWarnings(), json));
    }

    /**
     * Une offre enregistree, telle que le moteur l'attend.
     *
     * <p>{@code title} et {@code description} sont transmis parce que
     * {@code S_global} et {@code S_projects} comparent des TEXTES et non des
     * listes de competences (sections 9.2 et 9.4).
     *
     * <p>L'identifiant transmis est l'identifiant d'offre ({@code JOB-103}) et
     * non la cle primaire : c'est lui que le moteur rend dans son classement, et
     * c'est lui qui a un sens pour une lectrice.
     *
     * <p>Les preuves cote offre sont vides, et c'est une consequence du schema :
     * la section 16 ne stocke pour {@code job_skills} que l'identifiant, le terme
     * brut et {@code REQUIRED}/{@code PREFERRED}. Un test verifie que cette
     * absence ne change aucun score -- si elle en changeait un, le schema serait
     * insuffisant et il faudrait le dire.
     */
    static AiContracts.JobPayload offre(Job job) {
        List<AiContracts.JobSkill> competences = job.getSkills().stream()
                .map(ligne -> new AiContracts.JobSkill(
                        ligne.getSkill().getSkillId(),
                        ligne.getRawTerm() == null ? "" : ligne.getRawTerm(),
                        ligne.getRequirement(),
                        List.of()))
                .toList();
        return new AiContracts.JobPayload(
                job.getExternalId(),
                job.getTitle(),
                job.getDescription(),
                job.getDomain(),
                competences);
    }

    private static List<String> ecritures(CvSkill ligne, List<AiContracts.Evidence> preuves) {
        Set<String> vues = new LinkedHashSet<>();
        for (AiContracts.Evidence preuve : preuves) {
            if (preuve.term() != null && !preuve.term().isBlank()) {
                vues.add(preuve.term());
            }
        }
        if (vues.isEmpty() && ligne.getRawTerm() != null) {
            vues.add(ligne.getRawTerm());
        }
        return List.copyOf(vues);
    }

    private static List<AiContracts.Evidence> preuves(String jsonb, ObjectMapper json) {
        try {
            return json.readerForListOf(AiContracts.Evidence.class).readValue(jsonb);
        } catch (JsonProcessingException erreur) {
            throw new IllegalStateException("preuves illisibles en base", erreur);
        }
    }

    private static List<String> chaines(String jsonb, ObjectMapper json) {
        try {
            return json.readerForListOf(String.class).readValue(jsonb);
        } catch (JsonProcessingException erreur) {
            throw new IllegalStateException("avertissements illisibles en base", erreur);
        }
    }
}

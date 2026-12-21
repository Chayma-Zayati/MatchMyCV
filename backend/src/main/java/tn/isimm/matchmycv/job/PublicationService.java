package tn.isimm.matchmycv.job;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tn.isimm.matchmycv.ai.AiClient;
import tn.isimm.matchmycv.ai.AiContracts;
import tn.isimm.matchmycv.domain.Job;
import tn.isimm.matchmycv.domain.JobSkill;
import tn.isimm.matchmycv.domain.Skill;
import tn.isimm.matchmycv.repository.JobRepository;
import tn.isimm.matchmycv.repository.SkillRepository;

/**
 * L'ECRITURE d'une offre dans le catalogue -- en UN SEUL endroit.
 *
 * <p>POURQUOI CE SERVICE EXISTE. Il y a desormais deux facons de faire entrer une
 * offre : le script de chargement ({@link ChargeurCatalogue}, qui lit un fichier
 * JSON) et le formulaire de publication ({@code POST /api/jobs}, D-050). Si
 * chacune ecrivait sa propre version de l'upsert, la meme offre pourrait entrer
 * avec des competences differentes selon la porte employee -- c'est exactement le
 * « deux implementations, deux resultats » que la section 15 interdit, et la
 * meme raison qui a fait regrouper les charges utiles du moteur dans
 * {@code match/Payloads.java}. Le chargeur delegue donc ici ; il ne garde que ce
 * qui lui est propre : lire le fichier et refuser une offre du corpus.
 *
 * <p>CE QUE CE SERVICE NE FAIT PAS. Il n'extrait rien et ne calcule rien : il
 * appelle le moteur par {@link AiClient}, VERIFIE que chaque competence rendue
 * appartient au dictionnaire versionne (exigence explicite de la section 15),
 * puis enregistre. Une competence inconnue fait echouer l'ecriture au lieu
 * d'entrer en base : la table {@code skills} et {@code skills.yaml} ne peuvent
 * pas diverger en silence.
 *
 * <p>L'ORIGINE EST FORCEE A {@code PUBLISHED}, ET CE N'EST PAS UNE COMMODITE.
 * Elle n'est jamais lue dans une entree d'utilisateur. Pour le formulaire, c'est
 * la parade R12 rendue <strong>structurelle</strong> : il n'existe aucun chemin
 * par lequel une requete HTTP pourrait poser une offre {@code CORPUS} en base,
 * donc le cloisonnement ne depend pas d'une validation qu'on pourrait oublier.
 * Le chargeur, lui, lit {@code origin} dans le fichier et <em>refuse</em> tout ce
 * qui n'est pas {@code PUBLISHED} avant d'arriver ici.
 *
 * <p>L'IDENTIFIANT D'UNE OFFRE PUBLIEE EST GENERE PAR LE SERVEUR, JAMAIS RECU.
 * C'est la seule protection possible sans comptes (section 27 : le MVP est local
 * et sans authentification). Si le formulaire acceptait un identifiant,
 * republier sous {@code JOB-103} ECRASERAIT l'offre existante -- l'upsert est
 * idempotent par construction -- et n'importe qui pourrait remplacer le contenu
 * d'une autre entreprise. Accessoirement, un identifiant recu pourrait tomber
 * dans la plage du corpus ({@code JOB-01} a {@code JOB-30}), que la section 5.1
 * reserve a l'evaluation.
 */
@Service
public class PublicationService {

    /** La seule origine qu'une offre de l'application puisse porter (R12). */
    static final String ORIGINE = ChargeurCatalogue.ORIGINE_ADMISE;

    /**
     * Le premier identifiant du catalogue de demonstration (section 5.1).
     *
     * <p>Le corpus garde {@code JOB-01} a {@code JOB-30} ; commencer a 101 met
     * les deux plages hors de portee l'une de l'autre.
     */
    static final int PREMIER = 101;

    private static final Pattern NUMERO = Pattern.compile("^JOB-(\\d+)$");

    private final AiClient ia;
    private final JobRepository offres;
    private final SkillRepository competences;

    public PublicationService(AiClient ia, JobRepository offres, SkillRepository competences) {
        this.ia = ia;
        this.offres = offres;
        this.competences = competences;
    }

    /**
     * Publie une offre saisie au formulaire. L'identifiant est genere.
     *
     * @throws ChampInvalide type ou domaine hors des valeurs du schema
     * @throws tn.isimm.matchmycv.ai.AiRefus moins de 3 competences extraites
     *     (section 7.6) : l'offre n'entre pas, et le message du moteur est rendu
     *     tel quel en 422
     */
    @Transactional
    public Job publier(DonneesOffre donnees) {
        return publier(donnees, null);
    }

    /**
     * Publie en attribuant l'offre a une entreprise (D-052).
     *
     * <p>L'identifiant du proprietaire vient de LA SESSION, jamais du corps de
     * la requete : {@code JobController.DemandePublication} n'a aucun champ pour
     * le porter, et un test verifie la forme de ce record pour qu'un champ
     * ajoute un jour fasse echouer la suite avant que le trou n'existe.
     *
     * @param entrepriseId {@code null} pour le chargeur du catalogue, qui n'a
     *     pas de compte : les sept offres de demonstration n'ont donc aucun
     *     proprietaire, et leur en inventer un serait faux.
     */
    @Transactional
    public Job publier(DonneesOffre donnees, Long entrepriseId) {
        valider(donnees);
        Job offre = enregistrer(prochainIdentifiant(), donnees);
        offre.setCompanyId(entrepriseId);
        return offre;
    }

    /**
     * Enregistre une offre sous un identifiant donne, en upsert.
     *
     * <p>Reserve au chargeur du catalogue, qui tient son identifiant du fichier
     * et doit pouvoir rejouer sans dupliquer. L'upsert est ce qui rend le
     * chargement idempotent -- et ce qui interdit d'exposer l'identifiant au
     * formulaire, voir le javadoc de la classe.
     */
    @Transactional
    public Job enregistrer(String identifiant, DonneesOffre donnees) {
        AiContracts.ExtractJobResponse extrait =
                ia.extraireOffre(donnees.titre(), donnees.description());
        Map<String, Skill> dictionnaire = verifier(identifiant, extrait.skills());

        Job offre = offres.findByExternalId(identifiant).orElseGet(Job::new);
        offre.setExternalId(identifiant);
        offre.setTitle(donnees.titre());
        offre.setCompany(donnees.entreprise());
        offre.setDescription(donnees.description());
        offre.setOfferType(donnees.type());
        offre.setDomain(donnees.domaine());
        offre.setLocation(donnees.localisation());
        offre.setOrigin(ORIGINE);

        majCompetences(offre, extrait.skills(), dictionnaire);
        return offres.save(offre);
    }

    // -------------------------------------------------------------------------

    /**
     * Valide ce que la base ne dirait qu'au {@code flush}, et trop tard.
     *
     * <p>Les contraintes {@code jobs_offer_type_connu} et {@code jobs_domain_connu}
     * de {@code V2} refusent bien une valeur inconnue, mais apres l'appel au
     * moteur et par une erreur d'integrite qui ne nomme pas le champ. Valider ici
     * evite de faire travailler le moteur pour rien ET rend le message lisible.
     */
    private static void valider(DonneesOffre donnees) {
        if (!TypesOffre.connu(donnees.type())) {
            throw new ChampInvalide("type", donnees.type(), TypesOffre.VALEURS);
        }
        if (!DomainesOffre.connu(donnees.domaine())) {
            throw new ChampInvalide("domaine", donnees.domaine(), DomainesOffre.VALEURS);
        }
    }

    /**
     * Le prochain {@code JOB-1xx} libre.
     *
     * <p>Le balayage porte sur TOUTES les offres, pas seulement les
     * {@code PUBLISHED} : la contrainte d'unicite de {@code external_id} porte
     * elle aussi sur toute la table, donc ne regarder qu'une origine pourrait
     * proposer un identifiant deja pris et faire echouer l'insertion.
     *
     * <p>Course possible entre deux publications simultanees -- le MVP est local
     * et mono-utilisateur (section 27), et l'unicite en base refuserait de toute
     * facon le doublon plutot que d'ecraser quoi que ce soit.
     */
    private String prochainIdentifiant() {
        int maximum = PREMIER - 1;
        for (Job offre : offres.findAll()) {
            Matcher trouve = NUMERO.matcher(offre.getExternalId());
            if (trouve.matches()) {
                maximum = Math.max(maximum, Integer.parseInt(trouve.group(1)));
            }
        }
        return "JOB-" + (maximum + 1);
    }

    /**
     * Aligne les lignes {@code job_skills} sur l'extraction, SANS vider d'abord.
     *
     * <p>Methode deplacee telle quelle depuis {@link ChargeurCatalogue}, dont le
     * javadoc explique le defaut qu'elle corrige : {@code getSkills().clear()}
     * suivi d'une recreation echoue par {@code NonUniqueObjectException} sur une
     * base deja chargee, la suppression et l'insertion tombant dans le meme
     * flush avec la meme cle composite. On ne retire donc que ce qui n'est plus
     * demande, on met a jour en place ce qui reste, et seules les competences
     * nouvelles donnent une ligne neuve.
     */
    private void majCompetences(Job offre,
                                List<AiContracts.JobSkill> trouvees,
                                Map<String, Skill> dictionnaire) {
        List<String> voulues = trouvees.stream().map(AiContracts.JobSkill::skillId).toList();

        offre.getSkills().removeIf(ligne -> !voulues.contains(ligne.getSkill().getSkillId()));

        Map<String, JobSkill> existantes = offre.getSkills().stream()
                .collect(Collectors.toMap(l -> l.getSkill().getSkillId(), Function.identity()));

        for (AiContracts.JobSkill trouvee : trouvees) {
            JobSkill ligne = existantes.get(trouvee.skillId());
            if (ligne == null) {
                ligne = new JobSkill();
                ligne.setSkill(dictionnaire.get(trouvee.skillId()));
                offre.addSkill(ligne);
            }
            ligne.setRawTerm(trouvee.term());
            ligne.setRequirement(trouvee.requirement());
        }
    }

    private Map<String, Skill> verifier(String identifiant, List<AiContracts.JobSkill> trouvees) {
        List<String> identifiants = trouvees.stream()
                .map(AiContracts.JobSkill::skillId)
                .toList();
        Map<String, Skill> connues = competences.findBySkillIdIn(identifiants).stream()
                .collect(Collectors.toMap(Skill::getSkillId, Function.identity()));
        List<String> inconnues = new ArrayList<>();
        for (String id : identifiants) {
            if (!connues.containsKey(id) && !inconnues.contains(id)) {
                inconnues.add(id);
            }
        }
        if (!inconnues.isEmpty()) {
            throw new IllegalStateException(
                    identifiant + " : competences absentes du dictionnaire versionne "
                            + inconnues + ". La base et le moteur ont diverge.");
        }
        return connues;
    }

    // -------------------------------------------------------------------------

    /**
     * Les champs d'une offre, sans identifiant ni origine.
     *
     * <p>Ni l'un ni l'autre ne vient de l'appelant : l'identifiant est genere et
     * l'origine est forcee. Il n'y a donc AUCUN champ d'URL non plus -- la
     * section 28 met l'URL d'offre hors perimetre et la colonne n'existe meme pas
     * en base.
     *
     * @param entreprise facultative, comme la colonne {@code company}
     * @param localisation facultative, et jamais une condition : la section 14 en
     *     fait un filtre de catalogue (P2), pas un critere de score
     */
    public record DonneesOffre(
            String titre,
            String entreprise,
            String description,
            String type,
            String domaine,
            String localisation) {
    }

    /** Un champ ferme a recu une valeur hors de sa liste : 400. */
    public static class ChampInvalide extends RuntimeException {
        public ChampInvalide(String champ, String valeur, List<String> admises) {
            super(champ + " : « " + valeur + " » n'est pas une valeur connue. "
                    + "Valeurs admises : " + String.join(", ", admises) + ".");
        }
    }
}

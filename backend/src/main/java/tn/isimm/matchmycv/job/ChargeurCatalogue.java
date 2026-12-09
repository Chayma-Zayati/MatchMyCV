package tn.isimm.matchmycv.job;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Stream;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tn.isimm.matchmycv.ai.AiRefus;
import tn.isimm.matchmycv.domain.Job;

/**
 * Charge le catalogue de demonstration depuis {@code database/seeds/jobs/}.
 *
 * <p>Le catalogue se charge par ce service, appele par un
 * {@code CommandLineRunner} active par profil. Depuis D-050, ce n'est plus la
 * SEULE porte d'entree : {@code POST /api/jobs} publie une offre saisie au
 * formulaire. Les deux passent par {@link PublicationService}, qui est le seul
 * endroit ou une offre s'ecrit -- deux upserts concurrents feraient entrer la
 * meme offre differemment selon la porte employee.
 *
 * <p>CE QUI RESTE PROPRE A CE SERVICE : lire un fichier JSON, et refuser une
 * offre du corpus. Le formulaire n'a besoin ni de l'un ni de l'autre -- il ne
 * lit aucun fichier, et l'origine y est forcee, donc le refus n'a pas d'objet.
 *
 * <p><strong>Le cloisonnement corpus / catalogue est applique ici, et c'est un
 * refus, pas un filtre.</strong> Une offre dont {@code origin} n'est pas
 * {@code PUBLISHED} fait echouer le chargement en la nommant. La difference
 * compte : un filtre silencieux laisserait croire que tout s'est bien passe
 * alors qu'une offre du corpus aurait ete posee la, et R12 serait contourne
 * sans bruit. Les 30 offres du corpus ne doivent JAMAIS entrer dans
 * l'application -- elles sont la matiere de l'evaluation, qui importe le
 * moteur directement.
 *
 * <p>IDEMPOTENT, et prouve par un double chargement depuis le 2026-12-07
 * ({@code ChargeurIdempotentTest}) : rejouer met a jour les offres existantes au
 * lieu de les dupliquer, l'identifiant d'offre faisant foi. La propriete etait
 * ANNONCEE ici avant d'etre vraie -- le premier vrai redemarrage sur une base
 * remplie echouait par {@code NonUniqueObjectException}. Voir
 * {@code majCompetences}.
 */
@Service
public class ChargeurCatalogue {

    private static final Logger log = LoggerFactory.getLogger(ChargeurCatalogue.class);

    /** La seule origine admise dans l'application (R12). */
    static final String ORIGINE_ADMISE = "PUBLISHED";

    /**
     * Champs du fichier que le chargeur n'ouvre jamais.
     *
     * <p>{@code gold_skills} et {@code gold_conditions} sont des verites
     * terrain : la section 6.3 interdit de les transmettre au moteur. {@code
     * source_url} ne sert qu'a la tracabilite du corpus et la section 17
     * interdit tout champ URL. Ils sont nommes ici pour qu'un test puisse
     * verifier qu'aucun ne devient une colonne ni un appel.
     */
    static final List<String> CHAMPS_IGNORES =
            List.of("gold_skills", "gold_conditions", "source_url", "notes");

    private final PublicationService publication;
    private final ObjectMapper json = new ObjectMapper();

    public ChargeurCatalogue(PublicationService publication) {
        this.publication = publication;
    }

    /**
     * Charge tous les {@code JOB-1*.json} d'un dossier.
     *
     * <p>TRANSACTIONNELLE, et il a fallu une base reelle pour s'en apercevoir.
     * Cette methode appelle {@link #chargerUne} directement, donc sans passer par
     * le proxy de Spring : l'annotation portee par {@code chargerUne} etait
     * <strong>inerte</strong>. Chaque appel au depot ouvrait alors sa propre
     * transaction, les competences relues etaient DETACHEES a l'appel suivant, et
     * Hibernate tentait de les reinserer -- « duplicate key value violates unique
     * constraint skills_pkey ». Aucun test a depot simule ne pouvait le voir.
     *
     * <p>Une seule transaction pour tout le catalogue est aussi le bon decoupage :
     * une offre du corpus glissee dans le dossier fait echouer le chargement
     * ENTIER, au lieu d'en laisser quelques-unes a demi chargees. R12 veut un
     * refus, pas un etat intermediaire.
     *
     * @return le nombre d'offres chargees ou mises a jour
     */
    @Transactional
    public int charger(Path dossier) {
        List<Path> fichiers;
        try (Stream<Path> flux = Files.list(dossier)) {
            fichiers = flux
                    .filter(p -> p.getFileName().toString().matches("JOB-1\\d+\\.json"))
                    .sorted(Comparator.comparing(p -> p.getFileName().toString()))
                    .toList();
        } catch (IOException erreur) {
            throw new IllegalStateException("catalogue illisible : " + dossier, erreur);
        }
        if (fichiers.isEmpty()) {
            throw new IllegalStateException(
                    "aucune offre JOB-1*.json dans " + dossier
                            + " : le catalogue serait vide, et le critere de la section 29 "
                            + "(« le catalogue entier est classe pour un CV ») serait vide de sens.");
        }
        int chargees = 0;
        for (Path fichier : fichiers) {
            chargerUne(fichier);
            chargees++;
        }
        log.info("catalogue charge : {} offres depuis {}", chargees, dossier);
        return chargees;
    }

    @Transactional
    public Job chargerUne(Path fichier) {
        JsonNode doc = lire(fichier);
        String identifiant = texte(doc, "id");
        String origine = texte(doc, "origin");

        if (!ORIGINE_ADMISE.equals(origine)) {
            throw new OffreDuCorpusRefusee(identifiant, origine);
        }

        PublicationService.DonneesOffre donnees = new PublicationService.DonneesOffre(
                texte(doc, "title"),
                texte(doc, "company"),
                texte(doc, "description"),
                texte(doc, "offer_type"),
                texte(doc, "domain"),
                texte(doc, "location"));
        try {
            // Upsert sur l'identifiant d'offre : rejouer ne duplique pas.
            return publication.enregistrer(identifiant, donnees);
        } catch (AiRefus refus) {
            // Moins de 3 competences extraites (section 7.6). C'est le
            // comportement voulu pour une publication : l'offre n'entre pas.
            // Le chargeur NOMME le fichier en faute -- le formulaire, lui,
            // laisse le refus remonter tel quel en 422, parce que l'entreprise
            // qui publie n'a pas d'identifiant a se voir reprocher.
            throw new OffreTropPauvre(identifiant, refus.getMessage());
        }
    }

    private JsonNode lire(Path fichier) {
        try {
            return json.readTree(Files.readString(fichier, java.nio.charset.StandardCharsets.UTF_8));
        } catch (IOException erreur) {
            throw new IllegalStateException("offre illisible : " + fichier, erreur);
        }
    }

    /** Le texte d'un champ, ou {@code null} s'il est absent ou nul. */
    private static String texte(JsonNode doc, String champ) {
        JsonNode noeud = doc.get(champ);
        if (noeud == null || noeud.isNull()) {
            return null;
        }
        return noeud.asText();
    }

    /** Une offre du corpus a ete presentee au chargeur du catalogue (R12). */
    public static class OffreDuCorpusRefusee extends RuntimeException {
        public OffreDuCorpusRefusee(String identifiant, String origine) {
            super(identifiant + " porte origin=" + origine
                    + " : seules les offres " + ORIGINE_ADMISE + " entrent dans "
                    + "l'application. Les 30 offres du corpus sont la matiere de "
                    + "l'evaluation et ne doivent jamais etre chargees (R12).");
        }
    }

    /** Moins de 3 competences extraites : l'offre n'est pas publiable. */
    public static class OffreTropPauvre extends RuntimeException {
        public OffreTropPauvre(String identifiant, String raison) {
            super(identifiant + " : " + raison);
        }
    }
}

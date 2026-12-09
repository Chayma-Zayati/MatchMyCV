package tn.isimm.matchmycv.job;

import java.util.List;
import java.util.Set;

/**
 * Les quatre types d'opportunite de {@code dataset/schema/job.schema.json}.
 *
 * <p>POURQUOI CETTE LISTE EXISTE, ALORS QUE LA BASE LA VERIFIE DEJA
 *
 * <p>La contrainte {@code jobs_offer_type_connu} de {@code V2} refuse bien une
 * valeur inconnue, mais elle le fait au moment du {@code flush} -- apres que
 * {@code POST /api/jobs} a fait travailler le moteur d'extraction, et par une
 * {@code DataIntegrityViolationException} qui ne nomme pas le champ en faute.
 * L'entreprise qui publie lirait donc une erreur de base de donnees pour une
 * faute de frappe dans un menu deroulant. La validation est faite ICI, avant
 * l'appel au moteur, et le message nomme les quatre valeurs admises.
 *
 * <p>La recopie est le meme choix que pour {@link DomainesOffre}, pour la meme
 * raison : lire le schema a l'execution ajouterait une dependance sur
 * l'arborescence du depot, et le service refuserait de valider si le fichier
 * manquait dans l'image. Un TEST compare la liste au schema -- une divergence
 * fait echouer un test, elle ne dort pas.
 *
 * <p>SECTION 5.1. Le type ne change JAMAIS le score : l'experience demandee est
 * signalee par le module de conditions, pas ponderee. Cette liste sert donc
 * seulement a decrire une offre, jamais a la noter.
 */
public final class TypesOffre {

    /** Dans l'ordre du schema, pour qu'une comparaison soit lisible. */
    public static final List<String> VALEURS =
            List.of("internship", "apprenticeship", "junior_job", "job");

    private static final Set<String> CONNUS = Set.copyOf(VALEURS);

    private TypesOffre() {
    }

    public static boolean connu(String type) {
        return CONNUS.contains(type);
    }
}

package tn.isimm.matchmycv.job;

import java.util.List;
import java.util.Set;

/**
 * Les douze domaines d'offre de {@code dataset/schema/job.schema.json}.
 *
 * <p>POURQUOI CETTE LISTE EST ECRITE ICI, ALORS QU'ELLE EXISTE AILLEURS
 *
 * <p>Elle sert a valider le domaine FACULTATIF d'une offre collee (D-043). Ce
 * domaine n'est jamais enregistre -- une analyse ponctuelle n'ecrit rien --, donc
 * aucune contrainte de base ne le verifie, et la validation doit se faire ici.
 *
 * <p>Pourquoi ne pas lire le fichier a l'execution : l'application tournerait
 * alors avec une dependance de plus sur l'arborescence du depot, et le service
 * refuserait de valider une entree si le fichier manquait dans l'image. La liste
 * est donc recopiee, et un TEST la compare au schema -- meme discipline que pour
 * la table {@code skills} face a {@code skills.yaml}, ou pour le SQL face a
 * {@code job.schema.json}. Une divergence fait echouer un test, elle ne dort pas.
 *
 * <p>VALIDER PLUTOT QU'ACCEPTER : le moteur rend {@code S_education = 0} pour un
 * domaine qu'il ne connait pas, exactement comme pour un domaine absent. Sans
 * validation, une faute de frappe (« fullstak ») passerait donc pour un vrai zero
 * et l'interface l'afficherait comme une mesure. C'est la raison d'etre de ce
 * fichier, bien plus que la politesse d'un code d'erreur.
 */
public final class DomainesOffre {

    /** Dans l'ordre du schema, pour qu'une comparaison soit lisible. */
    public static final List<String> VALEURS = List.of(
            "backend", "frontend", "fullstack", "data", "ia", "cybersecurite",
            "mobile", "devops", "genie-logiciel", "reseaux", "embarque", "autre");

    private static final Set<String> CONNUS = Set.copyOf(VALEURS);

    private DomainesOffre() {
    }

    public static boolean connu(String domaine) {
        return CONNUS.contains(domaine);
    }
}

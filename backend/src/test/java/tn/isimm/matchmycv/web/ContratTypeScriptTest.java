package tn.isimm.matchmycv.web;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.io.IOException;
import java.lang.reflect.RecordComponent;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;
import tn.isimm.matchmycv.company.CompanyController;
import tn.isimm.matchmycv.config.ConfigurationGelee;
import tn.isimm.matchmycv.cv.CvDtos;
import tn.isimm.matchmycv.job.JobController;
import tn.isimm.matchmycv.match.MatchDtos;

/**
 * LES TYPES DU FRONT CORRESPONDENT AUX DTO JAVA, CHAMP PAR CHAMP.
 *
 * <p>POURQUOI CE TEST EXISTE. D-044 a tranche que {@code frontend/src/api/types.ts}
 * serait ecrit A LA MAIN plutot que genere depuis springdoc : pour sept appels,
 * une etape de build supplementaire coute plus qu'elle ne rapporte. Mais la
 * decision portait une contrepartie explicite -- « types TypeScript ecrits a la
 * main AVEC TEST DE CONTRAT COTE JAVA » -- et cette contrepartie n'avait pas ete
 * ecrite. Sans elle, D-044 laissait une copie manuelle sans garde-fou, c'est-a-dire
 * precisement ce que R9 cherche a empecher sur les trois autres couches
 * ({@code schemas.py}, {@code AiContracts.java}, {@code MatchDtos.java}).
 *
 * <p>Le risque n'est pas theorique : l'ajout de {@code sectionFiable} le
 * 2026-12-06 a traverse quatre couches, et la quatrieme n'etait verifiee par
 * rien. Un champ renomme cote Java se serait vu a l'ecran comme une valeur
 * {@code undefined}, donc comme une absence de reserve -- la pire des erreurs
 * possibles pour ce champ-la.
 *
 * <p>CE QUI EST COMPARE : les NOMS que Jackson serialise, pas les types. Le nom
 * est ce qui casse en silence ; un type faux casse a la compilation TypeScript
 * des qu'on lit le champ. Comparer les types exigerait un modele de
 * correspondance Java -> TypeScript, donc une troisieme description du contrat,
 * et ce test deviendrait le probleme qu'il doit empecher.
 *
 * <p>Il ne demarre AUCUN contexte Spring et n'a besoin de rien : il lit un
 * fichier et interroge des {@code record}. Un test de contrat qui exigerait une
 * base ou un conteneur finirait par ne plus tourner.
 */
class ContratTypeScriptTest {

    private static final Path TYPES = Path.of("..", "frontend", "src", "api", "types.ts");

    /** Interface TypeScript -> {@code record} Java correspondant. */
    private static final Map<String, Class<?>> MIROIR = Map.ofEntries(
            Map.entry("Preuve", CvDtos.PreuveVue.class),
            Map.entry("CompetenceCv", CvDtos.CompetenceVue.class),
            Map.entry("Formation", CvDtos.FormationVue.class),
            Map.entry("Cv", CvDtos.CvVue.class),
            Map.entry("SousScores", MatchDtos.SousScoresVue.class),
            Map.entry("CompetenceResultat", MatchDtos.CompetenceResultatVue.class),
            Map.entry("Match", MatchDtos.MatchVue.class),
            Map.entry("Classement", MatchDtos.ClassementVue.class),
            Map.entry("Probleme", GestionnaireErreurs.Probleme.class),
            Map.entry("PoidsConfiguration", ConfigurationGelee.Poids.class),
            Map.entry("ModeleConfiguration", ConfigurationGelee.Modele.class),
            Map.entry("ConfigurationGelee", ConfigurationGelee.Vue.class),
            // L'ecran Catalogue (D-048), ajoute le 2026-12-09.
            Map.entry("CompetenceOffre", JobController.CompetenceOffreVue.class),
            Map.entry("Offre", JobController.OffreVue.class),
            Map.entry("DemandePublication", JobController.DemandePublication.class),
            // L'espace entreprise (D-052), ajoute le 2026-12-21.
            Map.entry("Entreprise", CompanyController.EntrepriseVue.class),
            Map.entry("DemandeInscription", CompanyController.DemandeInscription.class),
            Map.entry("DemandeConnexion", CompanyController.DemandeConnexion.class));

    @Test
    void chaque_interface_du_front_porte_exactement_les_champs_de_son_dto() throws IOException {
        String source = Files.readString(TYPES, StandardCharsets.UTF_8);
        List<String> ecarts = new ArrayList<>();

        for (Map.Entry<String, Class<?>> paire : MIROIR.entrySet()) {
            Set<String> front = champsDeLInterface(source, paire.getKey());
            Set<String> java = champsSerialises(paire.getValue());

            if (front.isEmpty()) {
                ecarts.add("interface " + paire.getKey() + " introuvable dans types.ts");
                continue;
            }
            if (!front.equals(java)) {
                Set<String> enTrop = new LinkedHashSet<>(front);
                enTrop.removeAll(java);
                Set<String> manquants = new LinkedHashSet<>(java);
                manquants.removeAll(front);
                ecarts.add(paire.getKey() + " / " + paire.getValue().getSimpleName()
                        + " : en trop cote front " + enTrop + ", absents du front " + manquants);
            }
        }

        assertThat(ecarts)
                .as("""
                        types.ts a derive des DTO Java (D-044 : miroir ecrit a la main).
                        Un champ renomme cote Java devient `undefined` a l'ecran, donc une
                        absence silencieuse -- et pour `sectionFiable`, une absence de reserve.
                        Reporter la modification dans frontend/src/api/types.ts.
                        """)
                .isEmpty();
    }

    /**
     * LE TROU QUE CE TEST FERME. Le test precedent ne parcourt que {@code MIROIR} :
     * une interface ajoutee a {@code types.ts} et oubliee ici serait donc la seule
     * couche du contrat que RIEN ne verifie -- exactement ce que D-044 voulait
     * empecher. Constate le 2026-12-09 en ajoutant {@code Offre} et
     * {@code CompetenceOffre} pour l'ecran Catalogue (D-048).
     *
     * <p>Meme famille que le garde-fou d'image perimee : un controle qui ne voit
     * que ce qu'on lui declare ne peut pas detecter ce qu'on a oublie de lui
     * declarer.
     */
    @Test
    void aucune_interface_du_front_n_echappe_a_la_comparaison() throws IOException {
        String source = Files.readString(TYPES, StandardCharsets.UTF_8);
        Matcher declarations = Pattern.compile("export interface (\\w+)").matcher(source);

        Set<String> nonCouvertes = new LinkedHashSet<>();
        while (declarations.find()) {
            if (!MIROIR.containsKey(declarations.group(1))) {
                nonCouvertes.add(declarations.group(1));
            }
        }

        assertThat(nonCouvertes)
                .as("""
                        Une interface de types.ts n'est comparee a aucun record Java.
                        L'ajouter a MIROIR, ou expliquer ici pourquoi elle n'a pas de
                        contrepartie cote serveur.
                        """)
                .isEmpty();
    }

    @Test
    void aucun_champ_d_URL_n_arrive_jusqu_au_front() throws IOException {
        // Section 28, hors perimetre M1, et verifie a la DERNIERE couche : un
        // champ d'URL qui atteindrait le front serait un champ qu'on finirait par
        // afficher, puis par suivre.
        String source = Files.readString(TYPES, StandardCharsets.UTF_8).toLowerCase();
        for (String interdit : List.of("sourceurl", "source_url", "url:", "lien:")) {
            assertThat(source).doesNotContain(interdit);
        }
    }

    @Test
    void aucune_verite_terrain_n_arrive_jusqu_au_front() throws IOException {
        // Section 6.3 : `gold_skills` et `gold_conditions` ne sortent jamais de
        // l'evaluation. Le moteur ne lit que `title` + `description`.
        String source = Files.readString(TYPES, StandardCharsets.UTF_8).toLowerCase();
        assertThat(source).doesNotContain("gold");
    }

    // -------------------------------------------------------------------------

    /** Les noms de champs declares au premier niveau d'une interface TypeScript. */
    private static Set<String> champsDeLInterface(String source, String nom) {
        Matcher debut = Pattern.compile("export interface " + nom + "\\s*\\{").matcher(source);
        if (!debut.find()) {
            return Set.of();
        }
        // Lecture jusqu'a l'accolade fermante de meme niveau : une interface de
        // ce fichier ne contient pas d'objet imbrique, mais compter les accolades
        // evite de dependre de cette propriete.
        int profondeur = 1;
        int position = debut.end();
        StringBuilder corps = new StringBuilder();
        while (position < source.length() && profondeur > 0) {
            char c = source.charAt(position++);
            if (c == '{') profondeur++;
            if (c == '}') profondeur--;
            if (profondeur > 0) corps.append(c);
        }

        String sansCommentaires = corps.toString()
                .replaceAll("(?s)/\\*.*?\\*/", "")
                .replaceAll("//[^\n]*", "");

        Set<String> champs = new LinkedHashSet<>();
        Matcher champ = Pattern.compile("(?m)^\\s*([A-Za-z_][A-Za-z0-9_]*)\\??\\s*:")
                .matcher(sansCommentaires);
        while (champ.find()) {
            champs.add(champ.group(1));
        }
        return champs;
    }

    /** Les noms que Jackson met dans le JSON, {@code @JsonProperty} compris. */
    private static Set<String> champsSerialises(Class<?> dto) {
        Set<String> noms = new LinkedHashSet<>();
        for (RecordComponent composant : dto.getRecordComponents()) {
            JsonProperty renomme = composant.getAnnotation(JsonProperty.class);
            noms.add(renomme != null && !renomme.value().isBlank()
                    ? renomme.value()
                    : composant.getName());
        }
        return noms;
    }
}

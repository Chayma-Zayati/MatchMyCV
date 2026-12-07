package tn.isimm.matchmycv.job;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.nio.file.Files;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;

/**
 * LE PROFIL {@code seed} DEMARRE SANS QU'ON LUI DONNE DE CHEMIN.
 *
 * <p>POURQUOI CE TEST EXISTE. Le chemin par defaut du profil n'avait JAMAIS ete
 * exerce : le catalogue etait toujours charge par des tests qui passent un chemin
 * explicite. Au premier vrai demarrage, le 2026-12-06, la creation du bean a
 * echoue -- « The resource path [/../database/seeds/jobs] has been normalized to
 * [null] which is not valid » -- et l'application a refuse de demarrer.
 *
 * <p>La cause n'etait pas le defaut, qui etait juste, mais la CONVERSION : Spring
 * convertissait la chaine en {@link java.nio.file.Path} en la traitant comme un
 * chemin de ressource, et un chemin de ressource qui remonte au-dessus de la
 * racine se normalise en {@code null}. {@link SeedRunner} fait desormais la
 * conversion lui-meme.
 *
 * <p>CE QUI COMPTE ICI : aucune propriete {@code matchmycv.seeds} n'est posee.
 * Un test qui en passerait une reproduirait l'angle mort au lieu de le couvrir --
 * c'est precisement ce qui a laisse passer le defaut.
 *
 * <p>Le contexte demarre avec le profil {@code seed} actif, donc le bean est
 * construit ; l'{@code ApplicationRunner} n'est pas execute dans un test, donc
 * aucune offre n'est chargee et le service d'IA n'est pas appele. C'est bien la
 * CONSTRUCTION qui echouait.
 */
@SpringBootTest
@ActiveProfiles("seed")
@EnabledIfEnvironmentVariable(named = "MATCHMYCV_DB_URL", matches = ".+")
class SeedRunnerTest {

    @Autowired
    private SeedRunner runner;

    @Test
    void le_bean_se_construit_et_resout_le_catalogue_sans_chemin_explicite() {
        assertThat(runner.dossier()).isAbsolute();
        assertThat(Files.isDirectory(runner.dossier())).isTrue();
        // Le dossier resolu est bien le catalogue de demonstration, et non un
        // dossier quelconque qui existerait par hasard.
        assertThat(runner.dossier().endsWith("database/seeds/jobs")).isTrue();
        assertThat(Files.exists(runner.dossier().resolve("JOB-101.json"))).isTrue();
    }

    @Test
    void un_chemin_introuvable_echoue_en_le_nommant() {
        // Echouer au demarrage, et le dire : le profil `seed` n'a pas d'autre
        // raison d'exister que ce chargement.
        assertThatThrownBy(() -> SeedRunner.resoudre("chemin/qui/n/existe/pas"))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("catalogue introuvable")
                .hasMessageContaining("dossier de travail");
    }

    @Test
    void le_defaut_remonte_d_un_niveau_depuis_backend() {
        // Il est relatif, donc il depend du dossier de travail : le nommer dans
        // un test evite qu'on le change sans voir qu'il engage ce point.
        assertThat(SeedRunner.DEFAUT).isEqualTo("../database/seeds/jobs");
    }
}

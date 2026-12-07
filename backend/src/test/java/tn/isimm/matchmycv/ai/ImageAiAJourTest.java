package tn.isimm.matchmycv.ai;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.fail;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

/**
 * LE SERVICE {@code ai} N'EST PAS PERIME.
 *
 * <p>POURQUOI CE TEST EXISTE. Le 2026-12-06, {@code IdentiteParcoursTest} a
 * echoue en nommant une competence precise -- {@code JOB-102 / docker}. La cause
 * a d'abord ete cherchee dans la jointure, puis dans les preuves stockees :
 * elles etaient justes. Le conteneur {@code ai} tournait depuis neuf heures,
 * donc sur l'image d'avant la modification, et Jackson rendait le champ nul
 * partout. Le test avait raison, c'est l'ENVIRONNEMENT qui mentait.
 *
 * <p>Un test qui echoue en nommant la mauvaise cause coute plus cher qu'un test
 * absent, parce qu'il envoie chercher le defaut au mauvais endroit. Celui-ci
 * s'execute AVANT les autres (ordre alphabetique du paquet {@code ai}, et de
 * toute facon il est independant) et dit la vraie cause en une ligne.
 *
 * <p>CE QU'IL COMPARE. {@code GET /health} rend l'empreinte du contenu de
 * {@code ai-engine/} sur lequel l'image a ete construite, gravee par le
 * Dockerfile. {@code MATCHMYCV_EMPREINTE_ATTENDUE} porte celle du depot, calculee
 * sur l'hote au lancement par {@code ai-engine/scripts/empreinte.py}. Les deux
 * doivent coincider.
 *
 * <p>IL ECHOUE AUSSI SI LA VERIFICATION N'EST PAS FOURNIE, et ce n'est pas du
 * zele : conditionner le test a la presence de la variable le rendrait muet
 * exactement quand on oublie de la passer, c'est-a-dire reproduirait le silence
 * qu'il doit supprimer. La recette de {@code docs/architecture/plan-backend.md}
 * la passe.
 */
@SpringBootTest
@EnabledIfEnvironmentVariable(named = "MATCHMYCV_AI_URL", matches = ".+")
class ImageAiAJourTest {

    private static final String ATTENDUE = "MATCHMYCV_EMPREINTE_ATTENDUE";

    @Autowired
    private AiClient ai;

    @Test
    void l_image_du_service_ai_correspond_au_depot() {
        String attendue = System.getenv(ATTENDUE);
        if (attendue == null || attendue.isBlank()) {
            fail("""
                    %s n'est pas fournie.
                    Sans elle, cette suite peut parler a une image `ai` PERIMEE sans le
                    savoir -- fausse piste du 2026-12-06, neuf heures d'ecart entre le code
                    et le conteneur. Calculer l'empreinte et la passer :
                      py -3 ai-engine/scripts/empreinte.py
                    Recette complete : docs/architecture/plan-backend.md
                    """
                    .formatted(ATTENDUE));
        }

        AiContracts.HealthResponse sante = ai.sante();

        // Vide = image construite sans l'argument, ou service lance hors
        // conteneur. Dans les deux cas on ne sait pas sur quoi il tourne, et ne
        // pas savoir doit echouer, non passer.
        assertThat(sante.imageEmpreinte())
                .as("""
                        Le service `ai` ne declare aucune empreinte d'image.
                        Image construite sans EMPREINTE_AI_ENGINE, ou service lance hors
                        conteneur. Reconstruire via :
                          py -3 ai-engine/scripts/tests_image.py
                        """)
                .isNotBlank();

        assertThat(sante.imageEmpreinte())
                .as("""
                        IMAGE `ai` PERIMEE -- ce n'est PAS un defaut du code Java.
                        Le service tourne sur une autre version de `ai-engine/` que le depot.
                        Reconstruire les DEUX cibles (`ai` ET `ai-tests` : les tests de la
                        seconde sont integres a l'image, pas montes), puis redemarrer `ai` :
                          py -3 ai-engine/scripts/tests_image.py
                        """)
                .isEqualTo(attendue.strip());
    }
}

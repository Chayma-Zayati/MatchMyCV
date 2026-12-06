-- =============================================================================
-- V6 — une compétence MISSING peut porter sa similarité mesurée
-- =============================================================================
-- POURQUOI CETTE MIGRATION EXISTE
--
-- `V2` posait :
--
--     (label = 'SEMANTIC' AND similarity IS NOT NULL)
--  OR (label <> 'SEMANTIC' AND similarity IS NULL)
--
-- avec ce commentaire : « une similarité n'a de sens que pour SEMANTIC :
-- l'afficher ailleurs laisserait croire à une mesure là où mᵢ vaut 1 par
-- construction. » Le raisonnement est juste pour EXACT et ALIAS, où mᵢ vaut 1
-- sans qu'aucun cosinus n'ait été mesuré. Il est FAUX pour MISSING, et c'est là
-- l'erreur : sous τ, la similarité est une mesure réelle, simplement trop basse
-- pour accorder du crédit.
--
-- Constaté le 2026-12-06, en faisant tourner le moteur gelé contre PostgreSQL
-- pour la première fois : `JOB-105 × SYN-01` rend `ci-cd` en MISSING avec
-- `similarity = 0.2973`. La contrainte refusait la ligne, donc l'application ne
-- pouvait pas enregistrer un classement complet.
--
-- QUI A TORT, ET POURQUOI CE N'EST PAS LE MOTEUR
--
-- Le moteur est figé au tag `eval-test-v2` (D-039) et il applique la section 8 :
-- `simᵢ < τ` ⇒ étiquette MISSING, `mᵢ = 0`. Il rend AUSSI la valeur mesurée, ce
-- que la section 8 n'interdit nulle part — elle interdit le CRÉDIT PARTIEL, pas
-- la traçabilité. La section 13 omet le champ dans son exemple JSON, ce qui n'est
-- pas une interdiction : son exemple de ligne MISSING est `{"job_skill": "kafka",
-- "weight": 2, "label": "MISSING"}`, sans dire que d'autres champs sont proscrits.
--
-- C'est donc la contrainte qui était trop stricte, écrite d'après une lecture du
-- texte et non d'après une exécution. Même nature d'erreur que la liste de
-- colonnes de la section 16 face aux avertissements de segmentation (`V5`).
--
-- CE QUI RESTE INTERDIT, ET C'EST L'ESSENTIEL
--
--   * EXACT et ALIAS ne peuvent PAS porter de similarité. C'est le cas où un
--     nombre tromperait : mᵢ vaut 1 par identité d'identifiant canonique, aucun
--     cosinus n'entre en jeu, et afficher « 0,94 » à côté de « EXACT »
--     laisserait croire à une mesure de proximité là où il y a égalité.
--   * SEMANTIC doit en porter une : sans elle, la section 13 ne pourrait pas
--     expliquer pourquoi un rapprochement a été accepté.
--   * MISSING peut en porter une ou non. Les deux sont légitimes : la cascade
--     peut conclure MISSING sans avoir mesuré quoi que ce soit (CV sans aucune
--     compétence encodable), ou après avoir mesuré une valeur sous τ.
--
-- L'INTERDIT D'AFFICHAGE N'EST PAS DÉPLACÉ. La section 13 proscrit un niveau de
-- maîtrise (« Java : 95 % ») ; une similarité sous seuil n'en est pas un, et la
-- règle « proche n'est pas présent » (19.2) s'adresse aux annotatrices. Reste que
-- l'interface ne doit pas présenter une compétence MISSING comme « proche » :
-- τ = 0,85 et D-031 sont clairs, sous le seuil il n'y a rien. La valeur est
-- conservée pour l'analyse d'erreurs, pas pour nuancer un refus.
-- =============================================================================

ALTER TABLE match_skill_results
    DROP CONSTRAINT match_skill_results_similarite_si_semantique;

ALTER TABLE match_skill_results
    ADD CONSTRAINT match_skill_results_similarite_si_semantique CHECK (
        (label = 'SEMANTIC' AND similarity IS NOT NULL)
     OR (label = 'MISSING')
     OR (label IN ('EXACT', 'ALIAS') AND similarity IS NULL)
    );

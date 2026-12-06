-- =============================================================================
-- V7 — la réserve de découpage, par compétence
-- =============================================================================
-- POURQUOI CETTE COLONNE EXISTE
--
-- La section 18 demande un badge « section incertaine » sur chaque compétence
-- dont la preuve vient d'un découpage douteux (colonnes entrelacées, titre
-- détaché : D-028). L'information existe, mais elle ne traversait pas le
-- matching : le moteur gelé aplatit les preuves d'un résultat en chaînes de
-- caractères (`scoring.ResultatCompetence.evidence: tuple[str, ...]`), donc
-- `section_reliable` arrivait bien sur `/ai/extract-cv` et se perdait sur
-- `/ai/match`.
--
-- Décidé le 2026-12-06 : l'enveloppe FastAPI reconduit la réserve depuis la MÊME
-- compétence du CV que le moteur a appariée, celle que `cv_skill` désigne. Elle
-- la transporte, elle ne la déduit pas, et le moteur n'est pas touché (D-039).
--
-- POURQUOI ELLE EST PERSISTÉE, ET PAS SEULEMENT TRANSPORTÉE
--
-- `GET /api/matches/{id}` reconstruit sa réponse depuis `match_skill_results`,
-- sans rappeler le moteur. Sans cette colonne, le même appariement porterait le
-- badge au sortir de `POST /api/matches` et l'aurait perdu une fois relu : deux
-- réponses différentes pour la même ligne, exactement ce que la règle d'identité
-- de la section 17.1 refuse. Une colonne nullable coûte moins que cette
-- incohérence.
--
-- CE QUE LES TROIS ÉTATS VEULENT DIRE
--
--   * TRUE  — toutes les preuves de la compétence du CV viennent d'une section
--             au découpage sûr.
--   * FALSE — au moins UNE preuve vient d'une section incertaine. Le choix est
--             volontairement pessimiste : n'avertir que si toutes les preuves
--             sont douteuses tairait le cas le plus fréquent, celui d'une
--             compétence vue une fois dans une colonne mal séparée.
--   * NULL  — il n'y a aucune compétence du CV en face, donc aucune preuve et
--             aucun découpage à qualifier. C'est le cas de tout MISSING, et
--             c'est pourquoi la colonne est nullable : écrire TRUE y
--             affirmerait une sûreté qu'on n'a pas mesurée, la même faute que
--             présenter une similarité sous le seuil comme un crédit partiel.
--
-- AUCUN SCORE N'EN DÉPEND. La colonne sert à l'explication (section 13), jamais
-- au calcul : les 300 paires du développement rendent les mêmes scores, les
-- mêmes sous-scores et les mêmes étiquettes avant et après cet ajout.
--
-- Pas de contrainte liant cette colonne à `label`. Elle serait tentante
-- — « NULL si et seulement si MISSING » — mais elle serait FAUSSE : une
-- compétence du CV appariée sans aucune preuve transmise existe (termes de
-- repli, `_preuves_depuis_json`), et elle vaut alors NULL sans être MISSING.
-- Une contrainte écrite d'après une lecture du texte plutôt que d'après une
-- exécution est précisément ce que `V5` et `V6` ont eu à corriger.
--
-- MESURÉ, pour ne pas confondre ce qui est POSSIBLE et ce qui ARRIVE : sur les
-- 7 offres du catalogue et le CV de `IdentiteParcoursTest`, toute compétence
-- appariée porte bien une réserve renseignée — le cas des termes de repli ne se
-- présente pas sur ces données. `IdentiteParcoursTest` l'affirme donc comme une
-- règle, et c'est volontaire : si le cas de repli apparaît un jour, le test
-- échouera en NOMMANT la compétence concernée, ce qui vaut mieux qu'une colonne
-- silencieusement nulle. La colonne reste nullable parce que le schéma doit
-- accepter le cas ; le test dit qu'il ne se produit pas ici.
-- =============================================================================

ALTER TABLE match_skill_results
    ADD COLUMN cv_section_reliable BOOLEAN;

COMMENT ON COLUMN match_skill_results.cv_section_reliable IS
    'Faux si au moins une preuve de la competence du CV vient d''une section au '
    'decoupage incertain (D-028) ; NULL si aucune competence du CV en face. '
    'Explication seulement : aucun score n''en depend.';

-- =============================================================================
-- V5 — les avertissements de segmentation d'un CV
-- =============================================================================
-- POURQUOI UNE COLONNE DE PLUS QUE LE TABLEAU DE LA SECTION 16
--
-- La section 16 décrit `cvs` par « libellé anonyme, chemin du PDF, texte brut,
-- indicateur synthétique, date ». Elle a été écrite avant qu'on sache que le
-- moteur émet des avertissements de segmentation — et avant de mesurer, sur le
-- test, que **6 CV sur 12** sont signalés non fiables par le moteur lui-même.
--
-- Ces avertissements doivent remonter jusqu'à l'interface : les taire donnerait
-- une fausse impression de sûreté sur un découpage dont on sait qu'il se
-- dégrade hors du développement (limite écrite en section 31). Or sans colonne,
-- `POST /api/cvs` les rendrait une fois et `GET /api/cvs/{id}` ne les
-- retrouverait jamais : l'information ne survivrait pas au rechargement d'une
-- page.
--
-- La recalculer côté Java n'est pas une option : il faudrait redécouper le CV,
-- donc écrire une seconde segmentation, ce que la section 15 interdit.
--
-- Écart assumé, et le plus petit possible : une colonne, sur une table,
-- avec une valeur par défaut, donc aucune ligne existante n'est invalidée.
-- =============================================================================

ALTER TABLE cvs
    ADD COLUMN warnings jsonb NOT NULL DEFAULT '[]'::jsonb;

COMMENT ON COLUMN cvs.warnings IS
    'Avertissements de segmentation du moteur, tels quels. Jamais réécrits : '
    'c''est le moteur qui sait pourquoi il doute.';

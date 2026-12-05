-- =============================================================================
-- V2 — les 9 tables de la section 16
-- =============================================================================
-- **PAS DE TABLE `users`**, et ce n'est pas un oubli : le MVP est local et sans
-- authentification (section 27), et la section 16 l'écrit explicitement.
--
-- UN ÉCART ASSUMÉ AVEC LE TABLEAU DE LA SECTION 16
-- -----------------------------------------------
-- **`jobs.source_url` n'est pas créée.** Le champ existe dans le corpus pour la
-- traçabilité scientifique, mais l'application n'en a aucun usage et sa seule
-- présence inviterait un jour quelqu'un à visiter l'URL — ce que la section 28
-- place hors périmètre M1. Une colonne qu'on crée « au cas où » finit par être
-- lue. À signaler dans le rapport.
--
-- LES COLONNES `vector(384)` RESTENT NULL
-- --------------------------------------
-- Voir V1 : la recherche vectorielle est P1. Les colonnes sont donc
-- **nullables**, et c'est un choix, pas une tolérance — les déclarer NOT NULL
-- obligerait à calculer des vecteurs dont personne ne se sert.
--
-- POURQUOI DES CONTRAINTES `CHECK` ET NON DES TYPES ÉNUMÉRÉS
-- ---------------------------------------------------------
-- Un type `ENUM` PostgreSQL se modifie par `ALTER TYPE`, ce qui est lourd en
-- migration. Surtout, ces listes de valeurs viennent de
-- `dataset/schema/job.schema.json`, qui en est la **source unique** : les
-- recopier ici crée une seconde vérité. Un test
-- (`ai-engine/tests/test_migrations.py`) compare donc les `CHECK` de ce fichier
-- aux énumérations du schéma, et échoue si elles divergent.
-- =============================================================================


-- =============================================================================
-- CV et ce qu'on en extrait
-- =============================================================================

CREATE TABLE cvs (
    id              bigserial PRIMARY KEY,
    -- Libellé ANONYME (« CV-01 », « SYN-03 »). Jamais le nom d'une personne :
    -- la section 27 impose l'anonymisation, et le nom de fichier d'origine
    -- n'est pas conservé non plus.
    label           text        NOT NULL UNIQUE,
    -- Chemin du PDF dans le volume Docker, PAS dans le dépôt (section 27 :
    -- « jamais dans Git »). Nom opaque, le fichier étant renommé au dépôt.
    pdf_path        text,
    raw_text        text        NOT NULL,
    -- Tous les CV du projet sont synthétiques depuis D-013, et ce statut est
    -- DÉCLARÉ partout. Cette colonne le porte jusque dans la base : le
    -- présenter autrement serait une falsification de données.
    is_synthetic    boolean     NOT NULL DEFAULT true,
    created_at      timestamptz NOT NULL DEFAULT now(),
    embedding       vector(384),

    -- Un texte de moins de 200 caractères est refusé en amont (section 6.1,
    -- « document probablement scanné »). La contrainte le redit ici : un CV
    -- vide en base signifierait qu'un chemin a contourné l'extraction.
    CONSTRAINT cvs_texte_exploitable CHECK (length(raw_text) >= 200)
);

CREATE TABLE projects (
    id          bigserial PRIMARY KEY,
    cv_id       bigint NOT NULL REFERENCES cvs (id) ON DELETE CASCADE,
    title       text   NOT NULL,
    description text   NOT NULL DEFAULT '',
    embedding   vector(384)
);

CREATE INDEX projects_cv_id_idx ON projects (cv_id);

CREATE TABLE education (
    id          bigserial PRIMARY KEY,
    cv_id       bigint NOT NULL REFERENCES cvs (id) ON DELETE CASCADE,
    degree      text   NOT NULL,
    -- Domaine de FORMATION du candidat, l'un des 7 de
    -- `ai-engine/data/education_domains.yaml`. Pas de CHECK ici : ce fichier est
    -- la source unique (section 9.3) et recopier ses 7 valeurs dans le schéma
    -- créerait une divergence silencieuse le jour où il changerait.
    field_domain text,
    institution text,
    -- Le NIVEAU (Licence, Master, ingénieur) n'entre PAS dans S_education
    -- (section 9.3) : il relève du module de conditions, abandonné par D-014.
    -- La colonne existe parce que la section 16 la prévoit ; rien ne la lit.
    level       text
);

CREATE INDEX education_cv_id_idx ON education (cv_id);


-- =============================================================================
-- Le dictionnaire de compétences
-- =============================================================================
-- Alimentée par V4, **générée depuis `ai-engine/data/skills.yaml`**, qui est
-- figé avec `frozen.yaml` et dont l'empreinte SHA-256 est vérifiée au
-- chargement du moteur. La base n'est donc jamais la source : elle en est une
-- copie en lecture seule.
--
-- La section 15 exige que Spring Boot « vérifie qu'une compétence renvoyée par
-- FastAPI appartient au dictionnaire versionné avant de l'enregistrer ». Les
-- clés étrangères de `cv_skills`, `job_skills` et `match_skill_results` rendent
-- cette règle **structurelle** : une compétence inconnue est refusée par la
-- base, pas seulement par le code applicatif.

CREATE TABLE skills (
    -- L'identifiant CANONIQUE est la clé primaire : « postgresql », jamais
    -- « Postgres » ni « postgre sql ». C'est tout l'objet de la normalisation
    -- (section 7.4), et une clé technique en plus n'apporterait rien.
    skill_id  text PRIMARY KEY,
    label     text NOT NULL,
    category  text NOT NULL,
    esco_uri  text,
    embedding vector(384)
);

CREATE TABLE cv_skills (
    cv_id     bigint NOT NULL REFERENCES cvs (id)       ON DELETE CASCADE,
    skill_id  text   NOT NULL REFERENCES skills (skill_id),
    -- Le terme tel qu'il est ÉCRIT dans le CV (« Postgres »), conservé pour
    -- l'affichage : la section 13 n'affiche que des preuves présentes dans le
    -- document.
    raw_term  text,
    -- Les preuves complètes, structurées (terme, section, extrait, position,
    -- fiabilité). JSONB comme la section 16 le prévoit, et le contrat de
    -- `ai-engine/app/schemas.py` les transporte champ pour champ : le trajet
    -- extraction -> base -> matching est donc sans perte (D-041).
    evidence  jsonb  NOT NULL DEFAULT '[]'::jsonb,

    PRIMARY KEY (cv_id, skill_id)
);


-- =============================================================================
-- Offres
-- =============================================================================

CREATE TABLE jobs (
    id          bigserial PRIMARY KEY,
    -- L'identifiant lisible du catalogue (« JOB-101 »). UNIQUE, et c'est ce qui
    -- rend le chargeur du catalogue IDEMPOTENT : il rejoue sans dupliquer, par
    -- upsert sur cette colonne.
    external_id text        NOT NULL UNIQUE,
    title       text        NOT NULL,
    company     text,
    description text        NOT NULL,
    offer_type  text        NOT NULL,
    domain      text        NOT NULL,
    -- Optionnelle, et jamais une condition : la localisation est un FILTRE du
    -- catalogue, prévu en P2 (section 14).
    location    text,
    origin      text        NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    embedding   vector(384),

    -- Valeurs reprises de `dataset/schema/job.schema.json`, comparées à ce
    -- fichier par un test (voir l'en-tête).
    CONSTRAINT jobs_offer_type_connu CHECK (
        offer_type IN ('internship', 'apprenticeship', 'junior_job', 'job')
    ),
    CONSTRAINT jobs_domain_connu CHECK (
        domain IN ('backend', 'frontend', 'fullstack', 'data', 'ia',
                   'cybersecurite', 'mobile', 'devops', 'genie-logiciel',
                   'reseaux', 'embarque', 'autre')
    ),
    -- Les deux valeurs de la section 16 sont acceptées, mais **l'application
    -- ne charge que PUBLISHED** : c'est la parade du risque R12, tenue par le
    -- chargeur et par `ai-engine/tests/test_catalogue.py`, qui compare jusqu'aux
    -- TEXTES pour qu'une offre du corpus recopiée sous un autre identifiant
    -- échoue. Une contrainte `origin = 'PUBLISHED'` garantirait la règle au
    -- niveau du schéma ; elle n'est pas posée ici parce qu'elle s'écarterait du
    -- tableau de la section 16, qui décrit la colonne avec ses deux valeurs.
    CONSTRAINT jobs_origin_connu CHECK (origin IN ('CORPUS', 'PUBLISHED'))
);

CREATE TABLE job_skills (
    job_id     bigint NOT NULL REFERENCES jobs (id) ON DELETE CASCADE,
    skill_id   text   NOT NULL REFERENCES skills (skill_id),
    raw_term   text,
    -- Par défaut REQUIRED (section 7.6) ; une compétence portant les deux
    -- marqueurs est comptée REQUIRED (D-018). Le POIDS (2 ou 1) n'est pas
    -- stocké : il appartient à la configuration gelée, et Spring Boot ne
    -- recalcule jamais un score.
    requirement text  NOT NULL DEFAULT 'REQUIRED',

    PRIMARY KEY (job_id, skill_id),
    CONSTRAINT job_skills_requirement_connue CHECK (
        requirement IN ('REQUIRED', 'PREFERRED')
    )
);


-- =============================================================================
-- Résultats de matching
-- =============================================================================

CREATE TABLE match_results (
    id              bigserial PRIMARY KEY,
    cv_id           bigint NOT NULL REFERENCES cvs (id)  ON DELETE CASCADE,
    job_id          bigint NOT NULL REFERENCES jobs (id) ON DELETE CASCADE,
    score           double precision NOT NULL,
    -- Les QUATRE sous-scores, chacun dans sa colonne. Un JSONB serait plus
    -- souple et moins vérifiable : la section 13 impose que les quatre soient
    -- visibles, et quatre colonnes nommées se contraignent une par une.
    score_skills    double precision NOT NULL,
    score_projects  double precision NOT NULL,
    score_education double precision NOT NULL,
    score_global    double precision NOT NULL,
    -- « frozen-v1 ». Un score sans son identifiant de configuration n'est pas
    -- interprétable (section 13), et c'est lui qui entre dans l'unicité
    -- ci-dessous : deux configurations peuvent coexister sans s'écraser.
    config_version  text   NOT NULL,
    created_at      timestamptz NOT NULL DEFAULT now(),

    CONSTRAINT match_results_unicite UNIQUE (cv_id, job_id, config_version),

    -- Les bornes de la section 9.6. Un score hors [0,1] signalerait une erreur
    -- de calcul ou de transport, et mieux vaut que l'écriture échoue que de
    -- l'afficher.
    CONSTRAINT match_results_score_borne     CHECK (score           BETWEEN 0 AND 1),
    CONSTRAINT match_results_skills_borne    CHECK (score_skills    BETWEEN 0 AND 1),
    CONSTRAINT match_results_projects_borne  CHECK (score_projects  BETWEEN 0 AND 1),
    CONSTRAINT match_results_education_borne CHECK (score_education BETWEEN 0 AND 1),
    CONSTRAINT match_results_global_borne    CHECK (score_global    BETWEEN 0 AND 1)
);

CREATE INDEX match_results_cv_id_idx ON match_results (cv_id);

CREATE TABLE match_skill_results (
    id         bigserial PRIMARY KEY,
    match_id   bigint NOT NULL REFERENCES match_results (id) ON DELETE CASCADE,
    -- La compétence de l'OFFRE : c'est elle qu'on parcourt dans la cascade de
    -- la section 8. Clé étrangère vers le dictionnaire, donc une étiquette ne
    -- peut pas porter sur une compétence inconnue.
    job_skill  text   NOT NULL REFERENCES skills (skill_id),
    weight     integer NOT NULL,
    label      text   NOT NULL,
    -- La compétence du CV qui a répondu, NULL pour MISSING.
    cv_skill   text   REFERENCES skills (skill_id),
    cv_term    text,
    -- Renseignée pour SEMANTIC seulement, et jamais sous τ : la section 8
    -- n'accorde aucun crédit partiel en dessous du seuil.
    similarity double precision,
    evidence   jsonb  NOT NULL DEFAULT '[]'::jsonb,

    -- REDONDANTE, et conservée exprès. La contrainte de cascade ci-dessous
    -- rejette déjà toute étiquette hors des quatre, puisqu'une valeur inconnue
    -- échoue dans ses deux branches — vérifié le 2026-12-05 en soumettant
    -- `label = 'PRESQUE'`, refusé par la cascade et non par celle-ci. Elle reste
    -- parce qu'elle nomme les quatre étiquettes de la section 8 à l'endroit où
    -- on les cherche ; une contrainte qui documente coûte moins qu'un lecteur
    -- qui doit déduire la liste d'une expression booléenne.
    CONSTRAINT match_skill_results_etiquette_connue CHECK (
        label IN ('EXACT', 'ALIAS', 'SEMANTIC', 'MISSING')
    ),
    CONSTRAINT match_skill_results_poids_connu CHECK (weight IN (1, 2)),
    CONSTRAINT match_skill_results_similarite_bornee CHECK (
        similarity IS NULL OR similarity BETWEEN 0 AND 1
    ),
    -- La cascade de la section 8 écrite comme une contrainte : MISSING n'a
    -- aucune compétence du CV en face, EXACT et ALIAS en ont forcément une.
    CONSTRAINT match_skill_results_cascade_coherente CHECK (
        (label = 'MISSING'  AND cv_skill IS NULL)
     OR (label IN ('EXACT', 'ALIAS', 'SEMANTIC') AND cv_skill IS NOT NULL)
    ),
    -- Une similarité n'a de sens que pour SEMANTIC : l'afficher ailleurs
    -- laisserait croire à une mesure là où mᵢ vaut 1 par construction.
    CONSTRAINT match_skill_results_similarite_si_semantique CHECK (
        (label = 'SEMANTIC' AND similarity IS NOT NULL)
     OR (label <> 'SEMANTIC' AND similarity IS NULL)
    )
);

CREATE INDEX match_skill_results_match_id_idx ON match_skill_results (match_id);

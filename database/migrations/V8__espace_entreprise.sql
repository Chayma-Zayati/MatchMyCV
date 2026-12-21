-- =============================================================================
-- V8 — l'espace entreprise : comptes, et propriété d'une offre (D-052)
-- =============================================================================
-- CE QUE CETTE MIGRATION CHANGE À UNE DÉCISION ÉCRITE DANS V2, ET POURQUOI
--
-- `V2__schema_initial.sql` porte, en quatrième ligne : « **PAS DE TABLE
-- `users`**, et ce n'est pas un oubli : le MVP est local et sans
-- authentification. » Cette phrase reste vraie de V2 et n'est PAS réécrite —
-- une migration appliquée ne se modifie plus, pas même dans un commentaire
-- (règle retenue le 2026-12-06, après le refus de validation de Flyway sur
-- l'en-tête de V7). C'est ICI que la décision est amendée, et nulle part
-- ailleurs.
--
-- D-052, 2026-12-21, demande explicite de l'étudiante : une entreprise doit se
-- connecter avant de publier. La section 0.3 exige une validation avant
-- d'ajouter « authentification ou comptes » ; cette demande EST cette
-- validation, et elle est tracée dans `docs/decisions.md`.
--
-- LA TABLE NE S'APPELLE PAS `users`, ET CE N'EST PAS UNE RUSE DE NOMMAGE
--
-- Il n'y a pas d'utilisateur au sens du produit : §18 et D-014 maintiennent un
-- seul parcours candidate, SANS compte — une candidate dépose son CV sans
-- s'inscrire, et rien ne change pour elle. Le compte ne concerne QUE le
-- parcours 4 de §17.1, la publication d'une offre. `companies` décrit donc
-- exactement ce qu'elle contient, là où `users` promettrait un modèle
-- d'utilisateur que l'application n'a pas.
--
-- CE QU'UN COMPTE PROUVE, ET CE QU'IL NE PROUVE PAS
--
-- Il prouve la PROPRIÉTÉ : une offre appartient à l'entreprise qui l'a
-- publiée, et aucune autre ne peut l'écraser. C'est réel et vérifiable.
--
-- Il ne prouve PAS l'IDENTITÉ : l'inscription est libre et l'adresse n'est pas
-- vérifiée, parce que §15 interdit toute requête sortante — donc aucun courriel
-- de confirmation ne peut partir. N'importe qui peut créer un compte. La limite
-- de §31, « publication sans vérification de l'entreprise », reste donc vraie
-- mot pour mot, et doit rester écrite dans le rapport.
--
-- POURQUOI `jobs.company_id` EST NULLABLE
--
-- Les sept offres du catalogue de démonstration (`JOB-101` à `JOB-107`) sont
-- chargées par script, sans compte, et le resteront : elles n'ont pas de
-- propriétaire et il serait faux de leur en inventer un. `ON DELETE RESTRICT`
-- plutôt que `CASCADE` : supprimer un compte ne doit pas faire disparaître des
-- offres que des candidates voient dans le catalogue.
-- =============================================================================

CREATE TABLE companies (
    id              BIGSERIAL PRIMARY KEY,
    email           TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    name            TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),

    -- L'adresse sert d'identifiant de connexion. Elle est stockée en
    -- minuscules par l'application, et la contrainte le rend vérifiable :
    -- sans elle, « Contact@X.tn » et « contact@x.tn » seraient deux comptes.
    CONSTRAINT email_en_minuscules CHECK (email = lower(email)),
    CONSTRAINT email_plausible     CHECK (email LIKE '%_@_%._%'),

    -- Le hachage BCrypt fait toujours 60 caractères et commence par `$2`.
    -- La contrainte n'est pas décorative : elle rend IMPOSSIBLE d'écrire un
    -- mot de passe en clair dans cette colonne, y compris par un script.
    CONSTRAINT mot_de_passe_hache CHECK (
        length(password_hash) = 60 AND password_hash LIKE '$2%'
    ),

    CONSTRAINT nom_non_vide CHECK (length(trim(name)) > 0)
);

-- La recherche de connexion porte sur l'adresse ; l'unicité crée déjà l'index.

ALTER TABLE jobs
    ADD COLUMN company_id BIGINT NULL
        REFERENCES companies (id) ON DELETE RESTRICT;

CREATE INDEX idx_jobs_company ON jobs (company_id);

-- Une offre du CORPUS ne peut appartenir à personne : R12 devient structurel
-- sur ce point aussi. Le corpus n'entre jamais en base (le chargeur le refuse),
-- mais si cela arrivait, lui donner un propriétaire serait pire encore.
ALTER TABLE jobs
    ADD CONSTRAINT corpus_sans_proprietaire CHECK (
        origin <> 'CORPUS' OR company_id IS NULL
    );

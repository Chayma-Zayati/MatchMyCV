-- =============================================================================
-- V3 — les index HNSW, créés « dès le départ » comme la section 16 l'exige
-- =============================================================================
-- POURQUOI MAINTENANT, ALORS QUE LES COLONNES RESTENT NULL
-- -------------------------------------------------------
-- La section 16 l'écrit : « Index HNSW créé dès le départ, mais avec ~30 offres
-- le MVP classe **exhaustivement** ; la recherche vectorielle est P1. » Les
-- deux moitiés de cette phrase tiennent ensemble : l'index existe pour que le
-- passage à la recherche vectorielle soit **une requête à écrire**, pas une
-- migration à faire sur une base qui contient déjà des données.
--
-- Créer un index HNSW sur une colonne entièrement NULL est sans effet et sans
-- coût : il n'indexe aucune ligne. Il n'accélère donc rien aujourd'hui, et il
-- ne faut pas prétendre le contraire dans le rapport — **pgvector est prévu
-- mais pas utilisé** dans le MVP.
--
-- POURQUOI LA DISTANCE COSINUS
-- ----------------------------
-- Parce que c'est la seule que le moteur emploie : les sections 9.2 et 9.4
-- comparent par `cos`, et `matching_engine/embeddings.py` normalise les
-- vecteurs à la source pour que le cosinus soit un simple produit scalaire.
-- Choisir ici `vector_l2_ops` donnerait un index inutilisable par la requête
-- qu'on écrirait en P1, et l'erreur ne se verrait qu'à ce moment-là.
--
-- `vector_ip_ops` serait équivalent sur des vecteurs L2-normalisés, mais
-- dépendrait de cette normalisation ailleurs dans le code : `cosine` dit
-- l'intention et reste juste même si un vecteur arrivait non normalisé.
-- =============================================================================

-- Les deux index qui serviraient réellement en P1 : classer les offres pour un
-- CV, ou retrouver des CV proches d'une offre.
CREATE INDEX jobs_embedding_hnsw ON jobs
    USING hnsw (embedding vector_cosine_ops);

CREATE INDEX cvs_embedding_hnsw ON cvs
    USING hnsw (embedding vector_cosine_ops);

-- `S_projects` compare projet par projet (section 9.2) : un index sur les
-- projets a donc le même sens que sur les CV.
CREATE INDEX projects_embedding_hnsw ON projects
    USING hnsw (embedding vector_cosine_ops);

-- PAS d'index HNSW sur `skills.embedding`, et c'est délibéré. La branche
-- SEMANTIC (section 8) compare les libellés de compétences **dans le moteur**,
-- sur au plus quelques dizaines de vecteurs tenus en mémoire ; un index
-- approximatif y serait plus lent que le calcul direct, et surtout il
-- introduirait une approximation là où le moteur gelé est exact. τ = 0,85 ne
-- laisse passer que 5 rapprochements (D-031) : il n'y a rien à accélérer.

# Plan du backend — dimanche 6 au mardi 8 décembre 2026

> **Plan, pas du code.** Rien n'est encore implémenté. À valider avant d'écrire la première
> ligne.
>
> **Contrainte qui domine tout le reste (D-039)** : `ai-engine/matching_engine/`, `config/`
> et `ai-engine/data/` sont **figés au tag `eval-test-v2`** et ne sont plus modifiés.
> `ai-engine/tests/test_gel_moteur.py` échoue si l'un change. Tout le travail décrit ici se
> fait dans `ai-engine/app/`, `backend/`, `frontend/`, `database/` et `docs/`.

## État d'avancement

**Jour 1 (FastAPI) : fait le 2026-12-05**, soit un jour avant la date prévue, à la demande
de l'étudiante pour prendre de l'avance sur l'échéance du 20 décembre. Le reste du plan
garde ses dates : PostgreSQL et Spring Boot le 7, matching et cohérence le 8.

Livré et **vérifié par 26 tests** (`ai-engine/tests/test_api.py`,
`ai-engine/tests/test_api_hors_ligne.py`) :

- les trois endpoints `/ai/extract-cv`, `/ai/extract-job`, `/ai/match`, plus `/health` ;
- les schémas Pydantic, écrits avant les handlers ;
- **le test central** : le score rendu par `/ai/match` est **égal** à celui que le trajet
  d'`evaluation/run.py` obtient, sur les **300 paires du développement** (10 CV × 30
  offres) — score, quatre sous-scores, étiquettes **et ordre du classement**. Étendu à la
  demande de l'étudiante, qui a relevé qu'une paire témoin n'aurait pas détecté le défaut
  NFKC ; porté de 210 à 300 parce que l'annotation n'a aucun rôle dans une comparaison de
  calcul et que `SYN-10`, `SYN-07` et `SYN-09` couvrent des chemins que les sept CV annotés
  ne couvrent pas. **Contrôlé par mutation** : correctif retiré, les 10 CV échouent ;
- le service démarre sur `frozen-v1` et **refuse de démarrer** sans la configuration gelée ;
- hors ligne et sans cache, le chargement du modèle **échoue** : il n'ira jamais le
  chercher, donc le gel ne peut pas être contourné par le réseau.

**Docker installé le 2026-12-05 au soir, et la base vérifiée.** Docker Desktop 4.101.0,
Docker 29.10.1, Compose v5.8.1. Installation **par utilisateur** : le binaire est sous
`%LOCALAPPDATA%/Programs/DockerDesktop/resources/bin`, donc Docker Desktop n'apparaît pas
dans le registre machine, et un shell déjà ouvert avant l'installation ne le trouve pas —
il faut en ouvrir un nouveau. Le risque que signalait la version précédente de ce
paragraphe **est levé pour la partie base de données**, et le repli sans conteneur n'a pas
lieu d'être.

Mesuré, non supposé :

- `docker compose config` valide le fichier ; seuls `ai` et `db` sont listés, `ai-tests`
  restant masqué derrière son profil ;
- `docker compose up -d db` démarre `pgvector/pgvector:pg16`, qui passe `healthy` ;
- la base annonce **PostgreSQL 16.16**, conforme à la section 16 — et non le PostgreSQL
  **18 sans pgvector** installé nativement sur la machine, qui aurait imposé deux écarts ;
- **pgvector 0.8.7** est disponible et `CREATE EXTENSION vector` réussit ;
- le contrôle qui débloque réellement le 7 décembre : une colonne **`vector(384)`** et un
  **index HNSW** (`vector_cosine_ops`) se créent, et la colonne **accepte NULL** — c'est
  exactement le cas du MVP, où les vecteurs ne sont pas calculés. Table d'essai supprimée,
  schéma `public` vérifié vide ;
- `HostConfig.PortBindings` est **vide** : la base n'est joignable que depuis le réseau
  interne, comme la section 15 l'exige.

**Image `ai` construite, et les 300 paires vérifiées dedans.** `torch` y est en
`2.11.0+cpu` (`torch.version.cuda` vaut `None`) et les 10 CV passent à l'intérieur de
l'image : la réserve de D-041 sur la variante CPU est **levée par une mesure**.

**Image allégée le 2026-12-06 : 8,35 Go → 3,90 Go.** La cause du poids était mesurée —
`snapshot_download` rapatriait les **28 fichiers** du dépôt de modèle, soit les poids
`safetensors` que `sentence-transformers` charge *et* les mêmes poids convertis en ONNX,
OpenVINO, TensorFlow et Rust. Le cache `/opt/hf` est passé de **4,1 Go à 458 Mo, 19
fichiers** ; `torch` n'y était que pour 752 Mo et n'a pas bougé.

Le filtre est une **liste blanche** de 9 fichiers (`allow_patterns`), et non une liste noire.
La différence compte : une liste noire laisserait entrer en silence un format publié plus
tard, alors qu'une liste blanche ne peut que **manquer** un fichier — et ce manque est
bruyant, `sentence-transformers` refusant alors de charger le modèle. Aucun joker dans la
liste, pour la même raison.

Vérifié, et pas supposé : hors ligne et sans réseau (`--network none`, `HF_HUB_OFFLINE=1`),
le modèle **se charge depuis l'image allégée** — `frozen-v1`, la bonne révision, un vecteur
`(1, 384)` de norme 1,0 — puis **les 300 paires repassent dans le conteneur allégé**, 10 CV,
scores, quatre sous-scores, étiquettes et ordre du classement identiques. Deux tests de
`test_api_hors_ligne.py` verrouillent le filtre : qu'il soit bien une liste blanche sans
joker, et qu'il **couvre tout ce que contient le cache local du moteur évalué** — contrôle
fait contre ce cache, et non contre une liste recopiée.

### Jour 2 commencé le 2026-12-05 — les migrations

Les quatre migrations de `database/migrations/` sont écrites **et appliquées pour de bon**
sur `pgvector/pgvector:pg16`, dans une base jetable supprimée ensuite pour laisser
`matchmycv` vierge pour Flyway. Résultat : 9 tables exactement, 4 colonnes `vector(384)`
nullables, 3 index HNSW en `vector_cosine_ops`, 231 compétences, `jobs.source_url` absente.
Les 10 contraintes ont été contrôlées en leur soumettant des données qu'elles doivent
refuser. `ai-engine/tests/test_migrations.py` les verrouille sur leurs sources, sans exiger
Docker, et trois mutations vérifient que ces tests peuvent échouer.

### Jour 2 terminé le 2026-12-06 — Spring Boot écrit et lit

Les 9 entités JPA, leurs dépôts, le client HTTP vers FastAPI, `POST /api/cvs`,
`GET /api/cvs/{id}` et le chargeur du catalogue sont écrits. **32 tests, 0 échec, 0 ignoré**,
dont les 6 qui exigent PostgreSQL : Flyway applique les cinq migrations et Hibernate valide
le schéma en `ddl-auto: validate`.

Trois points à retenir.

**La chaîne du dictionnaire est vérifiée de bout en bout**, comme demandé. `V4` n'est pas
écrite à la main : `database/scripts/generer_migration_skills.py` la **génère** depuis
`skills.yaml`. `DictionnaireEnBaseTest` ferme la boucle en trois temps — l'empreinte SHA-256
de `skills.yaml` égale celle que `frozen.yaml` enregistre, la table `skills` égale le fichier
**champ par champ**, et aucun alias n'est stocké en base. Contrôlé par mutation : `'Java'`
changé en `'Java SE'` dans `V4` est détecté, en nommant `[libelle de java]` ; `V4` restaurée
à l'octet. Il n'y a donc pas deux listes qui pourraient diverger.

**`V5` ajoute `cvs.warnings`.** Écart assumé avec le tableau de §16, qui a été écrit avant
qu'on sache que le moteur émet des avertissements de segmentation — et avant de mesurer que
**6 CV de test sur 12** sont signalés non fiables. Sans la colonne, `POST /api/cvs` les
rendrait une fois et `GET /api/cvs/{id}` ne les retrouverait jamais ; les recalculer en Java
serait la seconde segmentation que §15 interdit.

**`mvn test` est cassé sur cette machine, pas dans le code : c'est un faux positif de
Kaspersky** (diagnostic du 2026-12-06, détail dans la spécification du projet §36). Le fichier de classe d'un
seul test est supprimé quelques secondes après que Maven l'a écrit, alors que le build annonce
`BUILD SUCCESS` ; Surefire déclare alors `Unable to create test class`. Ni OneDrive — le dépôt
est hors de tout dossier synchronisé — ni Defender, dont la protection en temps réel est
désactivée. La suppression suit le **contenu** de la classe compilée, partout sur le disque,
et la bisection montre qu'aucun test ne la déclenche seul : détection heuristique générique.
Correctif propre : une **exclusion Kaspersky** sur le dossier du projet. **Posée par
l'étudiante le 2026-12-08, et vérifiée** : trois `mvnw -o clean test-compile` d'affilée donnent
18 classes de test sur 18, `TeleversementCvTest.class` présente aux trois passages (8 948 octets
identiques), puis la suite entière sur l'hôte — 108 tests, 0 échec, 25 ignorés, et **aucune**
occurrence de `Unable to create test class`. La suppression étant **intermittente**, ces trois
passages ne prouvent pas qu'elle ne reviendra jamais : si elle revient, vérifier d'abord que
c'est **ce fichier-là** qui manque, avant de soupçonner le code.

> **Précisé le 2026-12-08, par la mesure.** Le fichier supprimé est **nommé** :
> `backend/target/test-classes/tn/isimm/matchmycv/cv/TeleversementCvTest.class`. La suppression
> est **intermittente** — elle n'arrive pas à chaque compilation —, donc `mvn test` passe
> parfois : ce jour-là, 108 tests, 0 échec, 25 ignorés, `TeleversementCvTest` compris. Le test
> en cause porte la signature `%PDF` dans son code.
>
> **Et le conteneur n'est PAS un secours : c'est la route normale.** Les **25** tests ignorés en
> local le resteront **même avec l'exclusion**, parce qu'ils exigent PostgreSQL et FastAPI et
> que §15 interdit de publier leurs ports — depuis l'hôte, ils sont inatteignables par
> construction. L'exclusion ne débloque que les **83** tests qui ne touchent ni la base ni le
> moteur.

**Route de vérification retenue, et c'est la route normale de la suite complète** :
copier les sources *dans* un conteneur Maven, et non les monter en bind (un bind mount
expose le système de fichiers de l'hôte, donc le suppresseur s'applique encore et la panne se
reproduit — ce qui m'a d'abord fait croire, à tort, que le code était en cause).

```bash
docker run --rm -v "C:/ISIMM/Master1/MatchMyCV:/depot:ro" -v "C:/Users/WSI/.m2:/root/.m2"   -e MATCHMYCV_DB_URL="jdbc:postgresql://host.docker.internal:55433/matchmycv"   -e POSTGRES_USER=matchmycv -e POSTGRES_PASSWORD=essai   --add-host=host.docker.internal:host-gateway   maven:3.9-eclipse-temurin-21 sh -c "mkdir -p /travail/backend /travail/ai-engine/data     /travail/config /travail/database /travail/dataset/schema   && cp -r /depot/backend/src /depot/backend/pom.xml /travail/backend/   && cp /depot/ai-engine/data/*.yaml /travail/ai-engine/data/   && cp /depot/config/*.yaml /travail/config/   && cp -r /depot/database/migrations /travail/database/   && cp /depot/dataset/schema/*.json /travail/dataset/schema/   && cd /travail/backend && mvn -B -ntp test"
```

C'est ce détour qui a mis au jour le **seul vrai défaut** de la journée : une violation de
contrainte sur un paramètre de requête remontait en **500**, donc le serveur annonçait une
panne là où l'entrée était invalide. Corrigé par un gestionnaire dédié, qui rend 400.

### Jour 3 terminé le 2026-12-06 — la règle d'identité est mesurée

Les six endpoints de §17.2 sont écrits. **78 tests, 0 échec, 0 ignoré**, dont les 7 de la
règle d'identité, qui exigent PostgreSQL **et** le moteur gelé derrière FastAPI.

Résultat principal : pour les **7 offres** du catalogue, vérifier une offre seule et la
retrouver dans le classement entier donnent le même score, les mêmes quatre sous-scores et les
mêmes étiquettes, à **1e-6** près (tolérance D-035, les deux parcours ne soumettant pas les
mêmes lots d'encodage). Et une analyse ponctuelle ne crée **aucune ligne** dans aucune des neuf
tables — compté, pas supposé.

**Écart §26 / §17.2 signalé** : un texte collé ne porte pas de domaine, donc `S_education = 0`,
donc l'égalité « exacte » que §26 demande n'est pas atteignable pour une offre à domaine. Les
tests mesurent les deux cas. Détail et décision à prendre : la spécification du projet §36.

**Trois défauts trouvés en écrivant pour de bon en base**, qu'aucun test à dépôt simulé ne
pouvait voir : clés composites non instanciées, `@Transactional` inerte par auto-invocation
dans le chargeur de catalogue, et une contrainte de similarité trop stricte pour `MISSING`
(migration `V6`). Détail dans la spécification du projet §36.

**Commande de vérification**, avec `db` et `ai` démarrés par `docker compose up -d db ai` :

```bash
py -3 backend/scripts/tests_java.py
py -3 backend/scripts/tests_java.py -- -Dtest=ImageAiAJourTest
```

**La ligne de `docker run` qui figurait ici a été remplacée par ce script le 2026-12-07**, et
pas par confort. Elle avait déjà été fausse une fois — elle ne copiait pas `dataset/schema/`,
donc `DomainesOffreTest` échouait sur un fichier absent, le test ayant été écrit après la
recette. Une recette qu'on recopie à la main dérive de ce qu'elle doit lancer. Le script porte
la liste des copies **en données** et y ajoute ce que la recette ne pouvait pas deviner :
`MATCHMYCV_EMPREINTE_ATTENDUE`, l'empreinte de `ai-engine/` calculée au lancement, sans
laquelle `ImageAiAJourTest` **échoue** au lieu de se taire.

Il conserve les deux propriétés de la recette : le conteneur Maven rejoint le réseau interne
(ni la base ni FastAPI n'exposent de port, §15), et les sources sont **copiées** dans
`/travail`, jamais montées en bind — un bind mount expose le système de fichiers de l'hôte,
donc le faux positif de Kaspersky s'y appliquerait encore.

### Le garde-fou contre une image périmée (2026-12-07)

Trois contrôles, parce qu'aucun des trois ne couvre seul tous les cas. L'ordre dans lequel ils
ont été écrits est celui dans lequel les trous ont été **constatés en les provoquant**, non
raisonnés :

| contrôle | où | ce qu'il voit | ce qu'il ne voit pas |
|---|---|---|---|
| étiquette de l'image | sur l'hôte, `tests_image.py` et `tests_java.py` | tout, y compris une image **sans** étiquette ou antérieure au garde-fou | rien |
| empreinte gravée contre empreinte attendue | dans l'image, `ai-engine/tests/conftest.py` | une image périmée **qui contient déjà le garde-fou** | une image trop vieille pour le contenir |
| `GET /health` | suite Java, `ImageAiAJourTest` | un conteneur `ai` **en cours d'exécution** sur une ancienne image | — |

Le deuxième a laissé passer les images de la veille **deux fois** : d'abord parce qu'elles ne
gravaient aucune empreinte — « pas d'empreinte » était lu comme « hors conteneur », donc
l'image la plus périmée de toutes était la seule à passer —, puis, ce trou comblé par
`/.dockerenv`, parce qu'elles ne contenaient pas encore le `conftest.py` qui l'aurait vu. **Un
garde-fou intégré à ce qu'il surveille ne peut pas détecter sa propre absence.** C'est de là
que vient le contrôle depuis l'hôte, qui lui est antérieur dans la chaîne et postérieur dans
l'écriture.

S'y ajoute un **plancher** du nombre de tests collectés (`PLANCHER` dans `conftest.py`) : une
suite qui maigrit sans rien dire est un silence de la même nature. Il s'est déclenché à sa
première exécution, à tort — `session.testscollected` n'est renseigné qu'**après** le hook de
collecte — ce qui est au moins la preuve qu'il se déclenche.

Reste le front end, une seule page (D-014), puis le rapport, le README, les figures et la
vidéo.

---

## Mise en route de Docker — marche à suivre

Quatre étapes, dans cet ordre. Chacune se vérifie avant de passer à la suivante : si la
troisième échoue, on sait que les deux premières étaient bonnes.

### 1. Installer Docker Desktop, avec WSL 2

La **virtualisation doit être activée dans le BIOS/UEFI**. Si l'installateur s'en plaint,
c'est là qu'il faut regarder — pas dans Windows. Après l'installation, un redémarrage est
en général nécessaire, et Docker Desktop doit être **lancé** (l'icône présente dans la zone
de notification) avant que la moindre commande `docker` ne réponde.

Vérification :

```bash
docker --version
docker compose version
```

### 2. Créer le `.env`

`docker-compose.yml` utilise `${POSTGRES_PASSWORD:?...}` : la pile **refuse de démarrer**
si la variable est absente, au lieu de se rabattre sur un mot de passe par défaut qui
finirait par être le mot de passe réel.

```bash
cp .env.example .env
# puis remplir POSTGRES_PASSWORD dans .env (il est ignoré par Git)
```

Et une relecture du fichier sans rien construire, qui attrape une faute de frappe en une
seconde :

```bash
docker compose config
```

### 3. La base seule, et pgvector

C'est l'étape qui débloque le travail du 7 décembre.

```bash
docker compose up db
```

Dans un autre terminal, la vérification qui compte :

```bash
docker compose exec db psql -U matchmycv -d matchmycv   -c "CREATE EXTENSION IF NOT EXISTS vector;"   -c "SELECT extversion FROM pg_extension WHERE extname = 'vector';"
```

Une version affichée (par exemple `0.8.1`) signifie que pgvector est disponible. Le
7 décembre, cette création d'extension deviendra la **première migration Flyway** : on ne
la laisse pas à une commande tapée à la main.

Rappel à écrire au rapport : **pgvector est prévu mais pas utilisé** dans le MVP. Les
colonnes `vector(384)` et l'index HNSW existent, mais le classement est exhaustif sur
7 offres. Le jury ne doit pas croire que l'application fait de la recherche vectorielle.

### 4. L'image `ai`, puis les 300 paires dans le conteneur

La première construction est **longue** — plus d'un gigaoctet entre `torch` et le modèle
d'embeddings — et c'est normal. Le modèle est téléchargé **pendant** la construction, à la
révision figée : cette étape-là a donc besoin du réseau. Le conteneur, lui, démarre hors
ligne.

```bash
docker compose build ai
docker compose up ai        # doit afficher « moteur chargé : configuration frozen-v1 »
```

Puis la mesure qui lève la réserve de D-041 sur la variante CPU de `torch` :

```bash
docker compose --profile tests run --rm ai-tests   python -m pytest ai-engine/tests/test_api.py -q -k test_le_score -p no:cacheprovider
```

Les 10 CV doivent passer. S'il subsiste un écart, il sera en virgule flottante et borné :
la mesure du 2026-12-05 donne 1,38·10⁻⁵ comme écart le plus serré entre deux scores
consécutifs, soit 2 766 fois le bruit attendu, donc **aucun classement ne peut basculer**.
Un échec sur l'**ordre** du classement, en revanche, voudrait dire autre chose qu'un
arrondi, et devrait être rapporté tel quel.

### Si Docker ne peut pas s'installer

Ne pas choisir un repli seul : en parler à l'encadrement d'abord. Les options
intermédiaires existent, mais chacune est un écart à écrire dans le rapport, et le critère
d'acceptation « clone propre + `docker compose up` fonctionnel » (§29) tomberait.

---

## 0. Ce que le périmètre réel impose

Le plan suit **D-014**, pas la version intégrale des sections 17 et 18 :

| Prévu au cahier des charges | Retenu après D-014 |
|---|---|
| 4 pages d'interface | **1 seule page** |
| Publication d'offres par formulaire (`POST /api/jobs`) | **script de chargement uniquement** |
| Module de conditions à vérifier (P1) | **abandonné** |
| LLM local (P1) | **abandonné** |

Donc : **pas de formulaire de publication, pas de page « Publier »**, et l'application
n'affiche **aucune condition à vérifier**. Les trois parcours qui restent sont ceux qui
portent le cœur scientifique : analyser un CV, classer le catalogue, analyser un texte
d'offre collé.

Cinq règles non négociables, reprises de la spécification du projet :

1. **Aucune requête sortante, aucune URL, aucun scraping.** Aucun champ URL dans aucun
   formulaire, aucun DTO, aucune table. `source_url` existe dans le corpus pour la
   traçabilité : il n'est **pas** chargé par l'application.
2. **Le catalogue, c'est 7 offres : `JOB-101` à `JOB-107`, et elles seules.** L'application
   lit `database/seeds/jobs/` (`origin: PUBLISHED`), **jamais** `dataset/jobs/` (`JOB-01` à
   `JOB-30`, `origin: CORPUS`, annoté, porteur des `gold_skills`). Les deux ensembles sont
   disjoints : 30 + 7 ne fait pas un catalogue de 37, il fait **7 offres dans l'application
   et 30 réservées à l'évaluation**. Une version antérieure de ce plan écrivait « ~37
   offres » — c'était une faute d'arithmétique, en contradiction avec cette règle même ; le
   contrôle a montré qu'aucune offre du corpus n'avait été recopiée (intersection vide).
   **Vérifié par `ai-engine/tests/test_catalogue.py`**, cinq tests, dont un qui compare les
   **textes** et pas seulement les identifiants : recopier `JOB-07` en `JOB-108` avec
   `origin: PUBLISHED` contournerait la règle au lieu de la respecter, et échoue. C'est la
   parade de R12. Sept offres suffisent à une démonstration, et le cloisonnement reste net.
3. **Les `gold_skills` et `gold_conditions` ne sont jamais chargés** (§6.3), ni
   `source_url` : le chargeur les ignore, et un test vérifie qu'ils sont déjà absents du
   catalogue — un champ ignoré finit toujours par être lu un jour par quelqu'un.
4. **Aucun vrai CV dans Git.** `dataset/cvs/raw/` et `anonymized/` restent ignorés ; les
   PDF téléversés par l'application vont dans un volume Docker, pas dans le dépôt.
5. **FastAPI est sans état** : aucune connexion à PostgreSQL, aucune écriture, aucun cache
   entre deux requêtes.
6. **Spring Boot est le seul propriétaire des données.**

## 1. FastAPI — `ai-engine/app/`

Rôle : **envelopper le moteur gelé**, sans rien calculer de plus. Charge
`config.charger(gelee=True)` **une fois** au démarrage, et le modèle d'embeddings avec.
Si `frozen.yaml` ou une empreinte de données ne correspond pas, le service **refuse de
démarrer** — c'est déjà le comportement de `charger(gelee=True)`, et c'est ce qui garantit
que la démonstration montre le moteur évalué.

### Trois endpoints

`POST /ai/extract-cv` — multipart, un PDF.

- Appelle `text.depuis_pdf` → `text.normaliser` → `sections.decouper` →
  `skills.extraire_cv` → `sections.projets` → `education.domaines_de_formation`.
- Rend le texte brut, les compétences avec leurs preuves, les projets, les domaines de
  formation, et **les avertissements de segmentation**.
- PDF inexploitable (moins de 200 caractères, §6.1) → **422** avec le message lisible de
  `PdfInexploitable`.

`POST /ai/extract-job` — un texte (titre + description).

- `skills.extraire_offre`, avec `exiger_minimum=True` : moins de 3 compétences → **422**
  expliquant pourquoi (§7.6). C'est le cas réel « chef de projet senior ».

`POST /ai/match` — un CV déjà extrait + une liste d'offres déjà extraites.

- Appelle `scoring.Moteur.classer` et rend, par offre : le score, les **4 sous-scores**, et
  la liste des compétences avec `EXACT` / `ALIAS` / `SEMANTIC` / `MISSING`, leurs poids,
  leurs preuves et la similarité quand elle existe. C'est `Resultat.explication()`, déjà
  écrit.

**Pas de `/ai/embed`** : §17.3 le classe en P1 et rien n'en a besoin dans ce périmètre.

### Deux choix à valider

- **Le classement se fait en un seul appel.** Spring envoie le CV extrait **et les 7
  offres extraites du catalogue** dans une requête, FastAPI rend le classement complet. Avec **7
  offres** c'est un payload de quelques dizaines de kilo-octets et un seul chargement de
  modèle. L'alternative — un appel par offre — multiplierait par 7 le surcoût réseau pour
  un gain nul. **Conséquence assumée** : Spring n'a besoin d'**aucun** embedding pour le MVP, donc
  les colonnes `vector(384)` existent (§16) mais restent **NULL**. La recherche vectorielle
  est P1, la section 16 le dit déjà : « avec ~30 offres le MVP classe exhaustivement ».
- **L'extraction est séparée du matching.** Trois endroits doivent produire le même score
  pour le même texte (catalogue, vérification d'une offre, texte collé) ; les séparer rend
  la **règle d'identité de §17.1** facile à tester, et c'est le test de cohérence déjà prévu
  par §26.

## 2. Contrats JSON

Un seul vocabulaire des deux côtés, pour que les DTO Spring et les schémas Pydantic se
correspondent littéralement (R9).

`POST /ai/extract-cv` → réponse :

```json
{
  "raw_text": "…",
  "skills": [
    {"skill_id": "spring-boot", "terms": ["Spring Boot"],
     "evidence": ["Compétences", "Projet : Gestion de stock"]}
  ],
  "projects": ["Gestion de stock — API REST avec Spring Boot…"],
  "education_domains": ["informatique"],
  "warnings": ["« Certifications » était collé à la fin de …"]
}
```

`POST /ai/extract-job` → requête `{"title": "…", "description": "…"}`, réponse :

```json
{
  "skills": [{"skill_id": "postgresql", "term": "Postgres", "requirement": "REQUIRED"}],
  "warnings": []
}
```

`POST /ai/match` → requête :

```json
{
  "cv": {"raw_text": "…", "skills": [...], "projects": [...], "education_domains": [...]},
  "jobs": [{"id": "JOB-101", "title": "…", "description": "…", "domain": "backend",
            "skills": [...]}]
}
```

réponse : une liste triée, chaque élément étant exactement la structure de §13 —
`score`, `subscores`, `skills[]` avec `label`, `weight`, `evidence`, `cv_term`,
`similarity`, plus `config_version`. **`conditions` reste présent et toujours vide** : le
module est abandonné (D-014) mais la place est réservée, et §14 exige que les conditions ne
modifient jamais le score — un tableau vide le rend structurel.

**Un point de vigilance** : `requirement` vaut `REQUIRED` ou `PREFERRED` ; le poids (2 ou 1)
est appliqué **par le moteur**, pas par Spring. Spring ne recalcule jamais un score.

## 3. Spring Boot — `backend/`

Java 21, Spring Boot 3, Spring Data JPA, Flyway, springdoc-openapi.

### Six endpoints (sept moins la publication, D-014)

| Endpoint | Rôle |
|---|---|
| `POST /api/cvs` | upload multipart → `/ai/extract-cv` → enregistre CV, compétences, preuves, projets, formation |
| `GET /api/cvs/{id}` | le CV et ce qui en a été extrait |
| `GET /api/jobs` | le catalogue, filtrable par type et domaine |
| `POST /api/matches` | `{cvId, jobId?}` — sans `jobId` : classe tout le catalogue ; avec : une seule offre |
| `GET /api/matches/{id}` | un résultat et son explication |
| `POST /api/analyses` | `{cvId, jobText}` — texte limité à 20 000 caractères, **rien n'est enregistré** |

`POST /api/jobs` **n'existe pas** : le catalogue est chargé par un script (§3.2).

### Chargement du catalogue

Un `CommandLineRunner` activé par profil (`--spring.profiles.active=seed`), qui lit
`database/seeds/jobs/JOB-1*.json`, appelle `/ai/extract-job`, et insère. **Idempotent** :
rejoue sans dupliquer, par upsert sur l'identifiant d'offre. Il **refuse** tout fichier dont
`origin` n'est pas `PUBLISHED` et **ignore** les champs `gold_*` et `source_url` — c'est la
règle 2 du §0, et elle doit être un test, pas une intention.

### Sécurité (§27)

PDF uniquement, vérifié par **type MIME *et* signature `%PDF`** ; 5 Mo maximum ; fichier
**renommé** par un identifiant opaque ; stocké **hors du dossier servi**, dans un volume
Docker ; CORS limité à l'origine du front ; secrets dans `.env` non versionné, avec
`.env.example` versionné. Pas d'authentification : le MVP est local, et §27 l'assume.

## 4. Schéma de la base — `database/migrations/`

§16 prévoit 9 tables, sans table `users`. Avec le module de conditions abandonné, **7
suffisent** pour ce périmètre :

| Table | Contenu | Vecteur |
|---|---|---|
| `cvs` | libellé anonyme, chemin du PDF, texte brut, indicateur synthétique, date | `vector(384)`, NULL en MVP |
| `projects` | cv_id, titre, description | `vector(384)`, NULL en MVP |
| `education` | cv_id, diplôme, **domaine de formation**, établissement, niveau | — |
| `skills` | identifiant canonique **unique**, libellé, catégorie | `vector(384)`, NULL en MVP |
| `cv_skills` | cv_id, skill_id, terme brut, preuves (JSONB) | — |
| `jobs` | titre, entreprise, description, `offer_type`, `domain`, `location`, `origin`, date | `vector(384)`, NULL en MVP |
| `job_skills` | job_id, skill_id, terme brut, `REQUIRED` / `PREFERRED` | — |
| `match_results` | cv_id, job_id, score, **4 sous-scores**, version de configuration, date ; **unicité (cv, job, config)** | — |
| `match_skill_results` | match_id, compétence de l'offre, poids, étiquette, compétence du CV, similarité, preuve | — |

**À valider** : garder les 9 tables telles quelles — `match_results` et
`match_skill_results` sont indispensables, donc le compte réel est **9 moins 0**. Aucune
table n'est supprimée ; ce sont seulement les **colonnes de conditions** qui n'existent pas,
et elles n'étaient dans aucune table. **Le schéma de §16 est donc appliqué tel quel.**

Trois points de vigilance :

- **`jobs.source_url` n'est pas créée.** Le champ existe dans le corpus pour la traçabilité
  scientifique ; l'application n'en a aucun usage et sa seule présence inviterait à visiter
  l'URL. C'est un **écart assumé avec le tableau de §16**, à signaler.
- **`skills` est alimentée depuis le dictionnaire versionné**, par une migration Flyway
  générée depuis `skills.yaml` **en lecture seule**. Spring **vérifie** qu'une compétence
  renvoyée par FastAPI y figure avant de l'enregistrer (§15), et refuse sinon : c'est ce qui
  empêche le service Python d'introduire silencieusement une compétence inconnue.
- **Index HNSW créé dès le départ** (§16) même si les colonnes restent NULL : la migration
  qui le crée est écrite maintenant, pas plus tard.

## 5. Ordre de réalisation, jour par jour

L'ordre suit une règle : **chaque jour se termine sur quelque chose qui tourne et qui est
testé**. Aucun jour ne dépend d'un travail du lendemain.

### Dimanche 6 décembre — FastAPI, de bout en bout

1. `docker-compose.yml` (encore **vide** aujourd'hui) : service `db` (pgvector), service
   `ai`. Réseau interne ; **seuls** le front et Spring exposeront un port.
2. **Le modèle d'embeddings est intégré à l'image, pas téléchargé à l'exécution.** Le
   `Dockerfile` le récupère **à la révision figée**
   `e8f8c211226b894fcb81acc59f3b34ba3efd5f42` pendant la construction (ou il est monté en
   volume depuis un cache local), et le conteneur démarre avec **`HF_HUB_OFFLINE=1`**.
   Deux raisons, et la seconde est la plus importante :
   - la démonstration ne doit pas dépendre d'internet le jour de la soutenance ;
   - **un téléchargement implicite contournerait le gel.** Sans `HF_HUB_OFFLINE=1`, une
     résolution de `main` pourrait rapporter un modèle différent de celui évalué, sans que
     rien ne le signale. Avec, toute tentative d'accès réseau **échoue au démarrage** au
     lieu de réussir silencieusement.
   Un test vérifie qu'au démarrage le service **refuse de partir** si le modèle n'est pas
   déjà présent localement — c'est-à-dire qu'il n'ira jamais le chercher.
3. Schémas Pydantic des trois endpoints, écrits **avant** les handlers : ce sont eux le
   contrat.
4. Les trois endpoints, chacun déléguant au moteur gelé sans un calcul de son cru.
5. Tests : un PDF de développement passe de bout en bout ; un PDF vierge rend 422 ; une
   offre à 2 compétences rend 422 ; **le score rendu par `/ai/match` est égal à celui que
   `evaluation/run.py` obtient pour la même paire** — c'est le test qui prouve que l'API
   expose bien le moteur évalué.
6. Vérifier que le service **refuse de démarrer** si `frozen.yaml` est altéré.

**Fin de journée** : `curl` donne un score explicable sur un vrai CV. Le reste n'est que
persistance et affichage.

### Lundi 7 décembre — PostgreSQL et Spring Boot, écriture

1. Migrations Flyway : les 9 tables, les contraintes d'unicité, l'index HNSW, et la table
   `skills` alimentée depuis le dictionnaire.
2. Entités JPA, dépôts, client HTTP vers FastAPI (`RestClient`, timeouts explicites).
3. `POST /api/cvs` et `GET /api/cvs/{id}`, avec les contrôles de sécurité de §3.3.
4. Script de chargement du catalogue, **idempotent**, et le test qui refuse une offre
   `CORPUS`.
5. Tests : JUnit 5 + Mockito avec FastAPI **simulé** pour la logique ; un test d'intégration
   sur la base du Docker Compose pour le trajet upload → extraction → stockage.

**Fin de journée** : un CV téléversé est en base avec ses compétences, ses preuves, ses
projets et sa formation ; le catalogue est chargé.

### Mardi 8 décembre — matching, lecture, cohérence

1. `POST /api/matches` (avec et sans `jobId`) : lit le CV et le catalogue, appelle
   `/ai/match`, **enregistre** dans `match_results` et `match_skill_results`.
2. `GET /api/matches/{id}` et `GET /api/jobs` avec ses filtres.
3. `POST /api/analyses` : texte collé, limite de 20 000 caractères, et **aucune écriture** —
   à vérifier par un test qui compte les lignes avant et après.
4. **Le test qui compte le plus** : la règle d'identité de §17.1. Même CV + même texte
   d'offre + même configuration → **même score**, par les trois parcours. Le cas est déjà
   choisi par §26 :
   `ai-engine/tests/fixtures/pasted_offers/avidea_qa_automatisation.txt` ↔
   `database/seeds/jobs/JOB-103.json`.
5. OpenAPI via springdoc, et un test de contrat qui compare le JSON de FastAPI aux DTO.

**Fin de journée** : **MVP P0 du backend terminé**, les 6 endpoints testés. Reste le front
(1 page, D-014) et la démonstration.

## 6. Ce que ce plan ne fait pas, et pourquoi

- **Pas de recherche vectorielle** : P1, et avec 7 offres le classement exhaustif est
  instantané. **pgvector est donc prévu mais PAS utilisé** dans le MVP — à écrire tel quel
  dans le rapport : le jury ne doit pas croire que l'application fait de la recherche
  vectorielle en base. Les colonnes et l'index existent pour que l'ajout soit une requête, pas une
  migration.
- **Pas de conditions à vérifier, pas de LLM** : abandonnés par D-014. `conditions: []`
  reste dans le JSON pour que §14 soit structurelle.
- **Pas de formulaire de publication ni de page entreprise** : D-014.
- **Pas d'authentification** : §27, MVP local.
- **Aucune modification du moteur.** Si un comportement du moteur gêne l'intégration, la
  réponse est d'adapter l'enveloppe, ou de l'écrire en limite — **pas** de toucher aux
  trois dossiers gelés (D-039).

## 7. Risques de ces trois jours

| Risque | Parade |
|---|---|
| Premier contact avec pgvector et Flyway sous Docker | les migrations du lundi sont écrites **avant** les entités ; en cas de blocage, le dimanche a déjà livré un service utile |
| Contrat Spring / FastAPI (R9) | schémas Pydantic écrits avant les handlers, test de contrat mardi, OpenAPI |
| Démarrage lent de FastAPI (chargement du modèle) | chargé **une fois** au démarrage ; `GET /health` qui attend le modèle prêt |
| Le modèle téléchargé à l'exécution le jour de la soutenance, ou pire, dans une autre révision | intégré à l'image à la révision figée, `HF_HUB_OFFLINE=1`, démarrage refusé si absent |
| Charge des cours | chaque journée est autonome ; si mardi déborde, `GET /api/jobs` passe en dernier (c'est la coupe que §33 prévoit déjà) |
| Dérive du moteur pendant l'intégration | `test_gel_moteur.py` dans la suite, exécuté à chaque fois |

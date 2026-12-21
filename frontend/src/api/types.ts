/**
 * Miroir des DTO Java, écrit à la main.
 *
 * Décision du 2026-12-06 (D-044) : les types ne sont PAS générés depuis
 * `springdoc-openapi`, bien qu'il soit déjà en place. Pour sept appels, une
 * étape de build supplémentaire coûte plus qu'elle ne rapporte. Le garde-fou
 * est le même que pour `AiContracts.java` face à `schemas.py` : un test de
 * contrat côté Java (parade R9).
 *
 * Donc : toute modification d'un DTO Java se reporte ICI, à la main. Les noms
 * de champs sont ceux que Jackson sérialise, caractère pour caractère.
 */

/** `CvDtos.PreuveVue` — une preuve tirée du CV, affichée en clair (§13). */
export interface Preuve {
  term: string
  section: string
  sectionTitle: string | null
  excerpt: string
  position: number
  /**
   * Faux quand le moteur n'est pas sûr de son découpage en sections : mise en
   * page sur deux colonnes, titre détaché (D-028). L'interface affiche alors un
   * badge « section incertaine ». À ne jamais masquer : taire la réserve
   * donnerait une fausse impression de sûreté.
   */
  sectionReliable: boolean
}

/** `CvDtos.CompetenceVue`. Aucun niveau de maîtrise : §13 l'interdit. */
export interface CompetenceCv {
  skillId: string
  label: string
  category: string | null
  /** Les écritures trouvées dans le CV (« Postgres », « PostgreSQL »). */
  terms: string[]
  evidence: Preuve[]
}

/** `CvDtos.FormationVue`. Le NIVEAU du diplôme n'entre pas dans S_education (§9.3). */
export interface Formation {
  degree: string
  fieldDomain: string | null
}

/** `CvDtos.CvVue`. Un CV n'est désigné que par son libellé anonyme (§27). */
export interface Cv {
  id: number
  label: string
  synthetic: boolean
  createdAt: string
  skills: CompetenceCv[]
  projects: string[]
  education: Formation[]
  warnings: string[]
}

/** Les quatre étiquettes de §8, du plus sûr au moins sûr. */
export type Etiquette = 'EXACT' | 'ALIAS' | 'SEMANTIC' | 'MISSING'

/** `MatchDtos.SousScoresVue`. Affichés, jamais recomposés (§15). */
export interface SousScores {
  skills: number
  projects: number
  education: number
  global: number
}

/** `MatchDtos.CompetenceResultatVue` — le sort d'une compétence de l'offre. */
export interface CompetenceResultat {
  competenceOffre: string
  /** 2 = requise, 1 = souhaitée. Calculé par le moteur, jamais ici. */
  poids: number
  etiquette: Etiquette
  competenceCv: string | null
  termeCv: string | null
  /**
   * Obligatoire pour `SEMANTIC`, interdite pour `EXACT` et `ALIAS`, FACULTATIVE
   * pour `MISSING` — le moteur rend la similarité mesurée sous τ (`ci-cd` à
   * 0,2973). §8 interdit le CRÉDIT partiel sous le seuil, pas la traçabilité de
   * la mesure. L'interface ne doit donc JAMAIS présenter un `MISSING` comme un
   * rapprochement : sous τ, il n'y a rien.
   */
  similarite: number | null
  preuves: string[]
  /**
   * Faux quand au moins une preuve vient d'une section au découpage incertain
   * (colonnes entrelacées, titre détaché : D-028) ; `null` quand il n'y a aucune
   * compétence du CV en face, donc pour tout `MISSING` — une réserve INCONNUE
   * n'est pas une réserve constatée, et afficher un badge sur `null` serait
   * affirmer un doute qu'on n'a pas mesuré.
   *
   * Champ **ajouté** le 2026-12-06. Avant lui, l'information se perdait : le
   * moteur gelé aplatit les preuves d'un résultat de matching en chaînes de
   * caractères, donc `sectionReliable` arrivait sur `GET /api/cvs/{id}` et
   * jamais sur `POST /api/matches`. L'enveloppe FastAPI la reconduit depuis la
   * compétence du CV que `competenceCv` désigne, et `V7` la persiste pour que
   * `GET /api/matches/{id}` rende la même chose que le classement.
   */
  sectionFiable: boolean | null
}

/** `MatchDtos.MatchVue` — un score et son explication. */
export interface Match {
  /** `null` pour une analyse ponctuelle, qui n'enregistre rien (§17.1). */
  id: number | null
  offreId: string | null
  offreTitre: string | null
  offreEntreprise: string | null
  offreType: string | null
  offreDomaine: string | null
  /**
   * Arrondi à quatre décimales par le moteur. Deux offres séparées de moins de
   * 5e-5 portent donc le même nombre à l'écran alors que leur ORDRE est juste
   * (D-041) : c'est pourquoi le rang est affiché.
   */
  score: number
  pourcentage: number
  sousScores: SousScores
  competences: CompetenceResultat[]
  avertissements: string[]
  versionConfiguration: string
  /**
   * Faux UNIQUEMENT pour une offre collée sans domaine (D-043). `S_education`
   * vaut alors 0, mais ce 0 n'est pas une mesure : afficher « non évaluable :
   * domaine non précisé ». À distinguer du vrai zéro du domaine `autre`
   * (D-042), où `educationEvaluable` vaut true.
   */
  educationEvaluable: boolean
  calculeLe: string | null
}

/**
 * `MatchDtos.ClassementVue`.
 *
 * L'ordre de `resultats` EST le classement : il vient du moteur, qui départage
 * les égalités par identifiant d'offre. Le retrier côté client serait une
 * seconde implémentation du classement.
 */
export interface Classement {
  cvId: number
  cvLibelle: string
  versionConfiguration: string
  resultats: Match[]
}

/** `GestionnaireErreurs.Probleme` — le corps d'une réponse d'erreur. */
export interface Probleme {
  status: number
  message: string
  timestamp: string
}

/** `ConfigurationGelee.Poids` — les quatre poids de §9.6, jeu B (D-032). */
export interface PoidsConfiguration {
  skills: number
  projects: number
  education: number
  global: number
}

/** `ConfigurationGelee.Modele` — nom ET révision (§12, D-021). */
export interface ModeleConfiguration {
  nom: string
  revision: string
}

/**
 * `ConfigurationGelee.Vue` — ce que `GET /api/config` rend.
 *
 * Ces valeurs sont AFFICHÉES, jamais appliquées. Le front ne calcule aucun
 * score (§15) : τ et les poids servent à expliquer à l'écran ce que le moteur
 * a fait, et à le faire depuis `frozen.yaml` plutôt que depuis une copie qui
 * pourrait diverger.
 */
export interface ConfigurationGelee {
  configVersion: string
  seuilSemantique: number
  poids: PoidsConfiguration
  modele: ModeleConfiguration
}

/**
 * `JobController.CompetenceOffreVue` — une compétence d'une offre du catalogue.
 *
 * `exigence` vaut `REQUIRED` ou `PREFERRED`. **Le poids (2 ou 1) n'est PAS
 * rendu par l'API** et n'est pas déduit ici : il appartient à la configuration
 * gelée et c'est le moteur qui l'applique (§9.1). L'écran affiche donc le
 * marqueur, jamais un nombre.
 */
export interface CompetenceOffre {
  competenceId: string
  libelle: string
  termeOffre: string
  exigence: 'REQUIRED' | 'PREFERRED'
}

/**
 * `JobController.OffreVue` — ce que `GET /api/jobs` rend, pour l'écran
 * Catalogue (D-048).
 *
 * **Aucun score ici, et c'est structurel** : un score n'existe qu'au regard
 * d'un CV (§9), et cet écran s'ouvre sans CV. Aucun champ d'adresse non plus
 * (§28) : la colonne de traçabilité du corpus n'est même pas créée en base, et
 * l'application ne visite jamais de lien.
 *
 * Le mot interdit n'est pas écrit ici volontairement : `ContratTypeScriptTest`
 * cherche la chaîne dans le FICHIER, commentaires compris, et il a raison —
 * un champ d'adresse commence souvent par être mentionné.
 */
export interface Offre {
  id: number
  offreId: string
  titre: string
  entreprise: string
  type: string
  domaine: string
  localisation: string | null
  description: string
  competences: CompetenceOffre[]
}

/**
 * `JobController.DemandePublication` — ce que le formulaire de publication
 * envoie à `POST /api/jobs` (D-050, parcours 4 de §17.1).
 *
 * **Publication SANS COMPTE** : §17.1 l'écrit (« démonstration locale ») et
 * l'authentification reste hors périmètre M1 (§28). Il n'y a donc ni
 * identifiant d'entreprise, ni session, ni propriétaire.
 *
 * **Trois champs manquent volontairement**, et chacun pour une raison :
 * - l'identifiant d'offre : le serveur le génère. Le fournir permettrait
 *   d'écraser une offre existante, l'upsert étant idempotent — et sans comptes,
 *   n'importe qui pourrait remplacer le contenu d'une autre entreprise ;
 * - l'origine : forcée à `PUBLISHED` côté serveur, ce qui rend R12 structurel ;
 * - une adresse : §28 la met hors périmètre, §29 en fait un critère
 *   d'acceptation, et la colonne n'existe pas en base (D-049).
 *
 * Les compétences ne sont pas saisies non plus : c'est le moteur qui les
 * extrait du texte (§7.6). Une offre dont il extrait moins de trois
 * compétences est refusée par un 422 portant son message.
 */
export interface DemandePublication {
  titre: string
  entreprise: string
  description: string
  type: string
  domaine: string
  localisation: string
}

/**
 * `CompanyController.EntrepriseVue` — le compte entreprise connecté (D-052).
 *
 * **AUCUN CHAMP DE MOT DE PASSE, et ce n'est pas un oubli** : le serveur ne
 * stocke qu'une empreinte BCrypt et ne la rend jamais. Un champ ici, même
 * nommé `empreinte`, ferait traverser au navigateur une donnée qui n'a aucune
 * raison d'y arriver.
 *
 * Le cookie de session n'apparaît pas non plus : il est `HttpOnly`, donc
 * illisible par le script. Le front sait qui est connecté en demandant
 * `GET /api/companies/me`, jamais en lisant un cookie.
 */
export interface Entreprise {
  id: number
  email: string
  nom: string
}

/**
 * `CompanyController.DemandeInscription` — le formulaire d'inscription.
 *
 * Le mot de passe fait au moins 8 caractères, et la règle est vérifiée **deux
 * fois côté serveur** : par l'annotation du record, puis par le service. Le
 * contrôle fait ici n'est qu'un confort — il évite un aller-retour, il ne
 * protège rien.
 */
export interface DemandeInscription {
  email: string
  motDePasse: string
  nom: string
}

/**
 * `CompanyController.DemandeConnexion` — le formulaire de connexion.
 *
 * Une connexion refusée rend **401 avec le même message** que l'adresse soit
 * inconnue ou le mot de passe faux : l'écran rend ce message tel quel et ne
 * doit surtout pas chercher à deviner lequel des deux champs est en cause.
 */
export interface DemandeConnexion {
  email: string
  motDePasse: string
}

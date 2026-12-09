import { get, postForm, postJson } from './client'
import type {
  Classement,
  ConfigurationGelee,
  Cv,
  DemandePublication,
  Match,
  Offre,
} from './types'

/**
 * Les appels du parcours candidate, et eux seuls.
 *
 * `POST /api/jobs` existe côté serveur (§17.2) mais n'apparaît PAS ici : la
 * publication d'offres est hors périmètre (D-014, D-044), et le catalogue se
 * charge par script. C'est la seule absence qui reste — `GET /api/jobs` a été
 * ajouté le 2026-12-09 pour l'écran Catalogue (D-048), qui s'ouvre SANS CV et
 * ne peut donc pas lire les offres dans un classement.
 */

export const TAILLE_MAX_PDF = 5 * 1024 * 1024
export const LONGUEUR_MAX_OFFRE = 20_000

/** Le motif de §27 : un libellé de CV est anonyme par construction. */
export const MOTIF_LIBELLE = /^[A-Za-z0-9_-]{1,32}$/

/**
 * Les quatre `offer_type` de `dataset/schema/job.schema.json`, dans l'ordre du
 * schéma. Recopiés comme `TypesOffre.java` les recopie, et un test Java compare
 * cette liste-là au schéma.
 *
 * §5.1 : le type ne change JAMAIS le score. Il décrit l'opportunité, il ne la
 * note pas — l'expérience demandée relève du module de conditions.
 *
 * La liste vit ici et non dans un écran : elle sert au formulaire de
 * publication ET au filtre du catalogue, et deux copies divergeraient.
 */
export const TYPES_OFFRE = [
  { valeur: 'internship', libelle: 'Stage' },
  { valeur: 'apprenticeship', libelle: 'Alternance' },
  { valeur: 'junior_job', libelle: 'Emploi débutant' },
  { valeur: 'job', libelle: 'Emploi' },
] as const

/**
 * Les douze domaines de `dataset/schema/job.schema.json`, dans l'ordre du
 * schéma. Recopiés comme `DomainesOffre.java` les recopie, et pour la même
 * raison : le domaine facultatif d'une offre collée (D-043) doit être choisi
 * dans une liste, pas saisi. Le serveur revalide et refuse en 400 ce qui n'en
 * fait pas partie — « fullstak » passerait sinon pour une mesure.
 */
export const DOMAINES = [
  { valeur: 'backend', libelle: 'Backend' },
  { valeur: 'frontend', libelle: 'Frontend' },
  { valeur: 'fullstack', libelle: 'Fullstack' },
  { valeur: 'data', libelle: 'Data' },
  { valeur: 'ia', libelle: 'Intelligence artificielle' },
  { valeur: 'cybersecurite', libelle: 'Cybersécurité' },
  { valeur: 'mobile', libelle: 'Mobile' },
  { valeur: 'devops', libelle: 'DevOps' },
  { valeur: 'genie-logiciel', libelle: 'Génie logiciel' },
  { valeur: 'reseaux', libelle: 'Réseaux' },
  { valeur: 'embarque', libelle: 'Embarqué' },
  { valeur: 'autre', libelle: 'Autre' },
] as const

/**
 * `GET /api/config` — la configuration gelée, lue par le serveur dans
 * `config/frozen.yaml`.
 *
 * Appelé pour que τ et les quatre poids ne soient écrits NULLE PART dans ce
 * code. Les y écrire créerait une seconde source à côté de `frozen.yaml` : le
 * jour où l'une bouge, l'interface annoncerait des poids que le moteur
 * n'applique pas, et le jury lirait des chiffres faux.
 */
export function lireConfiguration(): Promise<ConfigurationGelee> {
  return get<ConfigurationGelee>('/config')
}

/**
 * `GET /api/jobs` — les offres publiées dans l'application.
 *
 * Ne rend que l'origine `PUBLISHED` : les 30 offres du corpus scientifique
 * n'entrent jamais dans l'application (R12), et le serveur ne les expose pas.
 * Aucun score : il n'en existe pas sans CV.
 */
/**
 * `POST /api/jobs` — publication d'une offre, sans compte (D-050).
 *
 * Rend l'offre telle que le catalogue la rendra : l'entreprise voit donc
 * aussitôt CE QUE LE MOTEUR A COMPRIS de son texte. C'est la contrepartie du
 * refus à moins de trois compétences, et le seul moyen de corriger une annonce
 * mal rédigée.
 */
export function publierOffre(demande: DemandePublication): Promise<Offre> {
  return postJson<Offre>('/jobs', demande)
}

export function lireOffres(): Promise<Offre[]> {
  return get<Offre[]>('/jobs')
}

/** `POST /api/cvs` — téléversement multipart. */
export function deposerCv(fichier: File, libelle: string): Promise<Cv> {
  const corps = new FormData()
  corps.append('file', fichier)
  corps.append('label', libelle)
  return postForm<Cv>('/cvs', corps)
}

/** `GET /api/cvs/{id}` — ce que l'extraction a compris, sans aucune offre. */
export function lireCv(id: number): Promise<Cv> {
  return get<Cv>(`/cvs/${id}`)
}

/**
 * `POST /api/matches` sans `jobId` — le catalogue ENTIER classé (D-040).
 *
 * Chaque élément porte déjà les sous-scores, les étiquettes et les preuves,
 * donc le panneau de détail n'a aucun second appel à faire.
 */
export function classer(cvId: number): Promise<Classement> {
  return postJson<Classement>('/matches', { cvId })
}

/**
 * `POST /api/matches` avec `jobId` — une offre seule.
 *
 * Réservé au LIEN DIRECT vers une offre, ouvert sans passer par le classement.
 * Appelé depuis le classement, il rendrait des valeurs à 1e-6 près de celles
 * déjà affichées (D-035, composition des lots d'encodage) : la carte et son
 * panneau montreraient deux nombres différents pour la même offre.
 */
export function classerUne(cvId: number, jobId: number): Promise<Match> {
  return postJson<Match>('/matches', { cvId, jobId })
}

/**
 * `POST /api/analyses` — rien n'est enregistré (§17.1).
 *
 * `domaine` est FACULTATIF (D-043). Fourni, le score est exactement celui
 * qu'on obtiendrait si l'offre était au catalogue ; absent, la réponse porte
 * `educationEvaluable = false` et la formation s'affiche « non évaluable »,
 * surtout pas comme un zéro.
 */
export function analyser(
  cvId: number,
  texteOffre: string,
  domaine?: string,
): Promise<Match> {
  return postJson<Match>('/analyses', {
    cvId,
    jobText: texteOffre,
    ...(domaine ? { domain: domaine } : {}),
  })
}

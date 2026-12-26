import { get, postForm, postJson, supprimer } from './client'
import type {
  Classement,
  ConfigurationGelee,
  Cv,
  DemandeConnexion,
  DemandeInscription,
  DemandePublication,
  Entreprise,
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

/**
 * Le minimum du mot de passe d'un compte entreprise (D-052).
 *
 * **C'est une recopie de `CompanyService.LONGUEUR_MINIMALE_MOT_DE_PASSE`, et
 * elle ne protège rien** : le serveur vérifie la règle deux fois (annotation du
 * record, puis service). Cette valeur sert uniquement à écrire le message du
 * formulaire et à éviter un aller-retour. Si les deux divergeaient, c'est le
 * serveur qui tranche — et l'écran afficherait un refus qu'il n'avait pas
 * annoncé, ce qui est désagréable mais jamais dangereux.
 */
export const LONGUEUR_MINIMALE_MOT_DE_PASSE = 8

/** Le motif de §27 : un libellé de CV est anonyme par construction. */
export const MOTIF_LIBELLE = /^[A-Za-z0-9_-]{1,32}$/

/*
  Les deux référentiels (`TYPES_OFFRE`, `DOMAINES`) vivent dans
  `referentiels.ts` et sont ré-exportés ici : ce sont des données, pas des
  appels, et un test qui simule ce module ne doit pas les perdre.
*/
export { DOMAINES, TYPES_OFFRE } from './referentiels'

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
 * `POST /api/jobs` — publication d'une offre, par une entreprise CONNECTÉE
 * (D-050, puis D-052).
 *
 * Rend l'offre telle que le catalogue la rendra : l'entreprise voit donc
 * aussitôt CE QUE LE MOTEUR A COMPRIS de son texte. C'est la contrepartie du
 * refus à moins de trois compétences, et le seul moyen de corriger une annonce
 * mal rédigée.
 *
 * **Exige une session depuis D-052** : sans compte connecté, le serveur rend
 * 401. Le propriétaire de l'offre est lu DANS LA SESSION et n'apparaît nulle
 * part dans le corps — l'envoyer permettrait de publier au nom d'autrui.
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

/* ------------------------------------------------------------------ *
 * L'espace entreprise (D-052)
 *
 * Aucune de ces fonctions ne manipule de cookie : il est `HttpOnly`, donc
 * illisible par le script, et le navigateur le joint seul. « Qui est
 * connecté » se demande au serveur, il ne se déduit jamais d'un état gardé
 * dans la page — un état local resterait « connecté » après l'expiration de
 * la session, et l'écran promettrait un droit que le serveur refuse.
 * ------------------------------------------------------------------ */

/** `POST /api/companies` — inscription, et connexion dans la foulée. */
export function inscrireEntreprise(demande: DemandeInscription): Promise<Entreprise> {
  return postJson<Entreprise>('/companies', demande)
}

/**
 * `POST /api/sessions` — connexion.
 *
 * Un échec rend 401 avec un message INDIFFÉRENCIÉ : adresse inconnue et mot de
 * passe faux se répondent pareil, pour qu'on ne puisse pas énumérer les
 * entreprises inscrites. L'écran affiche ce message tel quel.
 */
export function connecterEntreprise(demande: DemandeConnexion): Promise<Entreprise> {
  return postJson<Entreprise>('/sessions', demande)
}

/** `DELETE /api/sessions` — déconnexion. Détruit la session côté serveur. */
export function deconnecterEntreprise(): Promise<void> {
  return supprimer('/sessions')
}

/**
 * `GET /api/companies/me` — qui est connecté, ou 401.
 *
 * C'est la SEULE source de vérité de l'état connecté : le cookie étant
 * `HttpOnly`, le script ne peut pas le lire, et un garde qui se fierait à une
 * variable de la page laisserait voir le formulaire alors que l'envoi
 * échouerait en 401.
 *
 * **Le front ne l'appelle plus depuis le 2026-12-26.** À la demande de
 * l'étudiante, un rafraîchissement ne doit pas reconnecter : `App` détruit la
 * session au démarrage (`DELETE /api/sessions`) au lieu de la relire, donc
 * l'état connecté ne survit pas à un rechargement et il n'y a plus rien à
 * demander. La fonction reste écrite parce que l'endpoint existe (§17.2) et
 * qu'il est la bonne porte si la session devait un jour être restaurée.
 */
export function lireEntrepriseCourante(): Promise<Entreprise> {
  return get<Entreprise>('/companies/me')
}

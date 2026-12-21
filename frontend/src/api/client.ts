import type { Probleme } from './types'

/**
 * Le seul point de contact avec le réseau.
 *
 * Le front ne parle qu'à Spring Boot (§15) : pas un appel à FastAPI, pas une
 * requête vers un site externe. Les chemins sont relatifs, donc le proxy de
 * développement et le service qui sert les fichiers statiques en conteneur
 * décident seuls de l'hôte.
 */
const BASE = '/api'

/**
 * Une réponse d'erreur du serveur, avec SON message.
 *
 * Le message n'est pas réécrit ici : le serveur rédige déjà pour être lu, et
 * surtout un 422 transporte le message du MOTEUR, qui explique quoi faire
 * (« document probablement scanné ou inexploitable »). En produire une seconde
 * version ferait deux textes à maintenir pour un même refus.
 */
export class ErreurApi extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ErreurApi'
    this.status = status
  }
}

/**
 * Les secours, employés UNIQUEMENT quand le serveur n'a rien dit de lisible —
 * un 413 du conteneur, par exemple, qui ne passe pas par le gestionnaire
 * d'erreurs et ne rend donc pas de `Probleme`.
 *
 * Aucun de ces textes n'emploie le vocabulaire interdit par §14 : un refus
 * porte sur un document ou sur un service, jamais sur une personne.
 */
const SECOURS: Record<number, string> = {
  400: "La demande n'est pas valide.",
  401: "Vous n'êtes pas connecté·e. Connectez-vous, puis réessayez.",
  404: "Cet élément est introuvable.",
  409: 'Cette action entre en conflit avec ce qui est déjà enregistré.',
  413: 'Ce fichier dépasse la taille maximale de 5 Mo.',
  415: "Ce fichier n'est pas un PDF.",
  422: "Ce document n'a pas pu être analysé.",
  500: "Le serveur a rencontré un problème.",
  503: "Le service d'analyse n'a pas répondu.",
}

async function lire<T>(reponse: Response): Promise<T> {
  if (reponse.ok) {
    if (reponse.status === 204) return undefined as T
    return (await reponse.json()) as T
  }

  let message = SECOURS[reponse.status] ?? 'Une erreur est survenue.'
  try {
    const corps = (await reponse.json()) as Partial<Probleme>
    if (typeof corps.message === 'string' && corps.message.trim() !== '') {
      message = corps.message
    }
  } catch {
    // Le corps n'est pas du JSON : on garde le message de secours.
  }
  throw new ErreurApi(reponse.status, message)
}

/**
 * Une panne de réseau n'est pas une erreur HTTP : `fetch` rejette sans statut.
 * On la rend comme un 0, avec le message qui dit quoi faire — le cas le plus
 * fréquent en démonstration est un backend qui n'est pas démarré.
 */
async function envoyer<T>(chemin: string, init?: RequestInit): Promise<T> {
  let reponse: Response
  try {
    // `credentials: 'same-origin'` est DEJA le defaut de fetch, et il est
    // ecrit ici pour que le cookie de session (D-052) ne depende pas d'un
    // defaut implicite : le front et l'API sont servis par la meme origine
    // (relais `/api` de nginx et de Vite), donc le navigateur joint le cookie
    // seul -- le script ne le lit jamais, il est `HttpOnly`.
    reponse = await fetch(`${BASE}${chemin}`, { credentials: 'same-origin', ...init })
  } catch {
    throw new ErreurApi(
      0,
      "Le serveur est injoignable. Vérifiez qu'il est démarré, puis réessayez.",
    )
  }
  return lire<T>(reponse)
}

export function get<T>(chemin: string): Promise<T> {
  return envoyer<T>(chemin)
}

export function postJson<T>(chemin: string, corps: unknown): Promise<T> {
  return envoyer<T>(chemin, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(corps),
  })
}

export function postForm<T>(chemin: string, corps: FormData): Promise<T> {
  // Pas d'en-tête Content-Type : le navigateur doit poser lui-même la
  // frontière multipart, et l'écrire à la main la casse.
  return envoyer<T>(chemin, { method: 'POST', body: corps })
}

/** Les requêtes sans corps : la déconnexion (D-052). */
export function supprimer(chemin: string): Promise<void> {
  return envoyer<void>(chemin, { method: 'DELETE' })
}

import { DOMAINES, TYPES_OFFRE } from '@/api/referentiels'

/**
 * Les libellés lisibles d'un `offer_type` et d'un `domain`, dérivés des listes
 * de `api/referentiels.ts` — elles-mêmes alignées sur `job.schema.json` par un
 * test Java.
 *
 * Ce fichier existe parce que la table « internship → Stage » était écrite
 * DEUX FOIS, dans la carte du classement et dans le catalogue, et qu'une
 * troisième allait l'être. Les dériver garantit qu'un type ajouté au schéma
 * apparaît partout ou nulle part, jamais à moitié.
 */
export const TYPES_LISIBLES: Record<string, string> = Object.fromEntries(
  TYPES_OFFRE.map(({ valeur, libelle }) => [valeur, libelle]),
)

/** Le libellé d'un domaine, ou la valeur brute si elle est inconnue. */
export function nomDomaine(valeur: string): string {
  return DOMAINES.find((domaine) => domaine.valeur === valeur)?.libelle ?? valeur
}

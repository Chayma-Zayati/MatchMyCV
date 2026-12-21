import { Check, CircleDashed, Repeat2, Waypoints } from 'lucide-react'
import { cn } from 'cn'
import type { Etiquette } from '@/api/types'

/**
 * LES QUATRE ÉTIQUETTES DE §8, ET LEUR SEULE DESCRIPTION.
 *
 * Elles vivaient dans `CompetenceExpliquee`, et le mot affiché était recopié
 * dans la fenêtre « Comment le score est calculé » puis dans l'accueil : trois
 * endroits pour quatre étiquettes que la section 8 fixe une fois. Une table
 * unique, donc, et les écrans la lisent.
 *
 * LE TEXTE ACCOMPAGNE TOUJOURS LA COULEUR ET L'ICÔNE. Une pastille qui ne se
 * distinguerait que par sa teinte serait illisible pour une personne
 * daltonienne, et au vidéoprojecteur pour tout le monde (WCAG 1.4.1). Les
 * couleurs elles-mêmes sont dans `index.css`, mesurées.
 *
 * `MISSING` est ardoise et non rouge, délibérément : le rouge dirait
 * « rejeté », mot que §14 interdit. Une compétence absente est un constat, pas
 * un verdict sur une personne.
 */
export const ETIQUETTES: Record<
  Etiquette,
  {
    /** Le mot affiché à l'écran, en français. */
    texte: string
    /** Ce que le code recouvre, pour le glossaire. */
    detail: string
    icone: typeof Check
    classe: string
  }
> = {
  EXACT: {
    texte: 'Présente',
    detail: 'écrite comme dans l’offre',
    icone: Check,
    classe: 'bg-exact-soft text-exact',
  },
  ALIAS: {
    texte: 'Présente, écrite autrement',
    detail: '« Postgres » pour « PostgreSQL »',
    icone: Repeat2,
    classe: 'bg-alias-soft text-alias',
  },
  SEMANTIC: {
    texte: 'Proche',
    detail: 'rapprochée par le sens, au-dessus du seuil',
    icone: Waypoints,
    classe: 'bg-semantic-soft text-semantic',
  },
  MISSING: {
    texte: 'Absente',
    detail: 'sous le seuil : aucun crédit',
    icone: CircleDashed,
    classe: 'bg-missing-soft text-missing',
  },
}

/** L'ordre de §8, du plus sûr au moins sûr. Jamais alphabétique. */
export const ORDRE_ETIQUETTES: Etiquette[] = ['EXACT', 'ALIAS', 'SEMANTIC', 'MISSING']

export function PastilleEtiquette({
  etiquette,
  className,
}: {
  etiquette: Etiquette
  className?: string
}) {
  const { texte, icone: Icone, classe } = ETIQUETTES[etiquette]

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium',
        classe,
        className,
      )}
    >
      <Icone aria-hidden="true" className="size-3" />
      {texte}
    </span>
  )
}

/**
 * REQUISES AVANT SOUHAITÉES (§13), et l'ordre est écrit ici une seule fois.
 *
 * La règle vivait dans trois composants — le panneau de détail, l'offre
 * collée, et la carte du classement depuis le 2026-12-15. Trois filtres
 * identiques finissent par diverger, et celui qui divergerait inverserait
 * l'ordre que §13 impose.
 *
 * `poids !== 2` et non `poids === 1` : D-018 compte comme REQUISE une
 * compétence portant les deux marqueurs, donc tout ce qui n'est pas à 2 est
 * souhaité, quelle que soit la valeur.
 */
export function grouperParPoids<T extends { poids: number }>(competences: readonly T[]) {
  return {
    requises: competences.filter((c) => c.poids === 2),
    souhaitees: competences.filter((c) => c.poids !== 2),
  }
}

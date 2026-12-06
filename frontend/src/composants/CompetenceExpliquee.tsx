import { AlertTriangle, Check, CircleDashed, Repeat2, Waypoints } from 'lucide-react'
import type { CompetenceResultat, Etiquette } from '@/api/types'

/**
 * Une compétence de l'offre, son sort, et la preuve tirée du CV.
 *
 * Trois règles du cahier des charges se rencontrent ici.
 *
 * **§13 — la preuve est écrite en clair, sous la compétence.** Décidé le
 * 2026-12-06 (D-044) contre un popover : une preuve qu'il faut survoler est
 * invisible à la projection et dans la vidéo, alors que c'est la démonstration
 * même de l'explicabilité. Et elle devient accessible par construction, sans
 * dépendre d'un survol ni d'un focus.
 *
 * **§8 — sous τ, il n'y a rien.** Le moteur rend la similarité mesurée même
 * pour `MISSING` (`ci-cd` à 0,2973) : c'est une mesure réelle, simplement trop
 * basse pour accorder du crédit. L'afficher sans la qualifier ferait croire à
 * un demi-point. Elle est donc accompagnée de « aucun crédit », et jamais
 * présentée comme un rapprochement.
 *
 * **§13 — aucun niveau de maîtrise.** Une compétence est présente, proche ou
 * absente. Il n'y a pas de pourcentage par compétence.
 */

const ETIQUETTES: Record<
  Etiquette,
  { texte: string; icone: typeof Check; classe: string }
> = {
  // Le TEXTE accompagne toujours la couleur et l'icone : une pastille qui ne
  // se distinguerait que par sa teinte serait illisible pour une personne
  // daltonienne, et au videoprojecteur pour tout le monde.
  EXACT: {
    texte: 'Présente',
    icone: Check,
    classe: 'bg-exact-soft text-exact',
  },
  ALIAS: {
    texte: 'Présente, écrite autrement',
    icone: Repeat2,
    classe: 'bg-alias-soft text-alias',
  },
  SEMANTIC: {
    texte: 'Proche',
    icone: Waypoints,
    classe: 'bg-semantic-soft text-semantic',
  },
  MISSING: {
    texte: 'Absente',
    icone: CircleDashed,
    classe: 'bg-missing-soft text-missing',
  },
}

function virgule(valeur: number): string {
  return valeur.toFixed(2).replace('.', ',')
}

export function CompetenceExpliquee({ resultat }: { resultat: CompetenceResultat }) {
  const { texte, icone: Icone, classe } = ETIQUETTES[resultat.etiquette]

  return (
    <li className="border-b py-3 last:border-b-0">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">{resultat.competenceOffre}</span>
        <span
          className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${classe}`}
        >
          <Icone aria-hidden="true" className="size-3" />
          {texte}
        </span>
      </div>

      {/* Ce que le CV portait en face, quand ce n'est pas le meme mot. */}
      {resultat.etiquette === 'ALIAS' && resultat.termeCv && (
        <p className="mt-1 text-xs text-muted-foreground">
          Votre CV écrit « {resultat.termeCv} » : même compétence, autre écriture.
        </p>
      )}

      {resultat.etiquette === 'SEMANTIC' && resultat.competenceCv && (
        <p className="mt-1 text-xs text-muted-foreground">
          Rapprochée de « {resultat.competenceCv} » de votre CV
          {resultat.similarite !== null && (
            <>, similarité {virgule(resultat.similarite)}</>
          )}
          .
        </p>
      )}

      {resultat.etiquette === 'MISSING' && resultat.similarite !== null && (
        <p className="mt-1 text-xs text-muted-foreground">
          Similarité mesurée sous le seuil ({virgule(resultat.similarite)}) :{' '}
          <span className="font-medium">aucun crédit</span>.
        </p>
      )}

      {/*
        La reserve de decoupage, par competence (section 18).

        Le badge n'apparait que sur `false`. Sur `null` il n'y a rien a dire :
        aucune competence du CV en face, donc aucune preuve a qualifier -- et
        afficher un doute non mesure serait la meme faute que presenter une
        similarite sous le seuil comme un credit.
      */}
      {resultat.sectionFiable === false && (
        <p className="mt-1 inline-flex items-center gap-1 rounded bg-amber-50 px-1.5 py-0.5 text-xs text-amber-900">
          <AlertTriangle aria-hidden="true" className="size-3 shrink-0" />
          section incertaine : le découpage du CV était ambigu ici
        </p>
      )}

      {/* LA PREUVE, en clair. Rien a survoler, rien a deplier. */}
      {resultat.preuves.length > 0 && (
        <ul className="mt-2 space-y-1">
          {resultat.preuves.map((preuve, index) => (
            <li
              key={index}
              className="border-l-2 border-muted pl-3 text-xs text-muted-foreground italic"
            >
              « {preuve} »
            </li>
          ))}
        </ul>
      )}
    </li>
  )
}

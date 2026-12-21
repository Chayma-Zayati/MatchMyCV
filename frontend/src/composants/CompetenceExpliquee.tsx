import { cn } from 'cn'
import { BadgeSectionIncertaine } from '@/composants/BadgeSectionIncertaine'
import { PastilleEtiquette } from '@/composants/etiquettes'
import type { CompetenceResultat } from '@/api/types'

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

/*
  La table des quatre etiquettes a ete DEPLACEE dans `composants/etiquettes.tsx`
  a la refonte du 2026-12-15. Elle vivait ici, et son mot francais etait recopie
  dans la fenetre « Comment le score est calcule » puis dans l'accueil : trois
  ecritures pour quatre etiquettes que §8 fixe une fois.
*/

function virgule(valeur: number): string {
  return valeur.toFixed(2).replace('.', ',')
}

export function CompetenceExpliquee({
  resultat,
  /**
   * Rang dans la liste, pour l'apparition décalée. Plafonné à l'appel : une
   * offre de trente compétences ferait attendre la dernière une seconde et
   * demie.
   */
  index = 0,
}: {
  resultat: CompetenceResultat
  index?: number
}) {
  // Une competence ABSENTE porte un style distinct en plus de sa pastille :
  // un filet a gauche et un nom en gris. La pastille garde son icone et son
  // mot, qui restent les porteurs de l'information (§8, WCAG 1.4.1) -- la
  // couleur et le filet ne font que les appuyer.
  const absente = resultat.etiquette === 'MISSING'

  return (
    <li
      className={cn(
        'anime-apparition border-b py-3 last:border-b-0',
        absente && 'border-l-2 border-l-missing/30 pl-3',
      )}
      style={{ animationDelay: `${Math.min(index, 10) * 50}ms` }}
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className={cn('font-medium', absente && 'font-normal text-muted-foreground')}>
          {resultat.competenceOffre}
        </span>
        <PastilleEtiquette etiquette={resultat.etiquette} />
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
      {resultat.sectionFiable === false && <BadgeSectionIncertaine className="mt-1" />}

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

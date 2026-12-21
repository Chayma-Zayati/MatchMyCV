import { useState } from 'react'
import { AlertTriangle, ArrowRight, ChevronDown } from 'lucide-react'
import { Link } from 'react-router-dom'
import { cn } from 'cn'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { BarresSousScores } from '@/composants/BarresSousScores'
import { PastilleEtiquette, grouperParPoids } from '@/composants/etiquettes'
import { TYPES_LISIBLES } from '@/composants/libelles'
import { useCompteur } from '@/composants/useCompteur'
import type { CompetenceResultat, Match } from '@/api/types'

/**
 * Une offre du classement.
 *
 * Le RANG est affiché, et ce n'est pas décoratif (D-041) : l'API rend des
 * scores arrondis à quatre décimales, donc deux offres séparées de moins de
 * 5·10⁻⁵ portent le même pourcentage à l'écran alors que leur ordre est juste.
 * L'écart consécutif le plus serré mesuré au test vaut 1,38·10⁻⁵, le cas est
 * donc réel. Sans le rang, le classement paraîtrait arbitraire là où il ne
 * l'est pas.
 *
 * Le rang vient de la POSITION dans `resultats`, jamais d'un tri local : §15
 * réserve le classement au moteur, qui départage les égalités par identifiant
 * d'offre. La première place porte la couleur d'accent : c'est une information
 * mesurée — elle est réellement première — et non une mise en avant inventée.
 */
export function CarteOffre({ resultat, rang }: { resultat: Match; rang: number }) {
  const premiere = rang === 1
  const [ouvert, setOuvert] = useState(false)

  /*
    LE COMPTEUR N'INVENTE RIEN : il parcourt 0 → `resultat.pourcentage`, et la
    dernière image porte EXACTEMENT cette valeur (voir `useCompteur`). Le
    chiffre du moteur est celui qui reste affiché, donc celui que le jury lit.
  */
  const pourcentage = useCompteur(resultat.pourcentage, 900)

  const { requises, souhaitees } = grouperParPoids(resultat.competences)
  const identifiant = `competences-${resultat.offreId ?? rang}`

  return (
    <article
      /*
        Apparition en fondu montant, décalée par le RANG. Le décalage vient de
        la position dans le classement, donc d'une donnée du moteur, et non
        d'un compteur d'animation : deux cartes de même rang n'existent pas.
        Plafonné pour que la septième n'attende pas une seconde.
      */
      className={cn(
        'anime-apparition group flex gap-3 rounded-2xl bg-card p-4 ring-1 transition-shadow sm:gap-5 sm:p-5',
        premiere ? 'ring-foreground/20' : 'ring-foreground/10',
        'hover:shadow-[0_1px_2px_rgba(0,0,0,0.04),0_8px_24px_-12px_rgba(0,0,0,0.25)]',
      )}
      style={{ animationDelay: `${Math.min(rang - 1, 6) * 60}ms` }}
    >
      <span
        className={cn(
          'flex size-10 shrink-0 items-center justify-center rounded-xl font-display text-sm font-bold tabular-nums',
          premiere ? 'bg-accent text-accent-foreground' : 'bg-muted text-muted-foreground',
        )}
        aria-hidden="true"
      >
        {rang}
      </span>

      <div className="min-w-0 flex-1">
        <h3 className="font-display text-base font-semibold text-balance">
          <Link
            to={`/classement/${resultat.offreId}`}
            // Repere de retour du focus a la fermeture du panneau. Le panneau
            // etant une route, il se monte deja ouvert et Radix n'a aucun
            // element d'origine a restaurer : c'est l'ecran qui s'en charge.
            data-offre={resultat.offreId ?? undefined}
            className="rounded hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            {/* Le rang est repete ici pour les lecteurs d'ecran : la pastille
                ci-dessus est decorative, et l'intitule du lien doit se suffire
                a lui-meme hors contexte. */}
            <span className="sr-only">Rang {rang} : </span>
            {resultat.offreTitre}
          </Link>
        </h3>

        <p className="mt-0.5 truncate text-sm text-muted-foreground">
          {resultat.offreEntreprise}
        </p>

        <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
          {resultat.offreType && (
            <Badge variant="secondary">
              {TYPES_LISIBLES[resultat.offreType] ?? resultat.offreType}
            </Badge>
          )}
          {resultat.offreDomaine && (
            <Badge variant="outline">{resultat.offreDomaine}</Badge>
          )}
          {resultat.avertissements.length > 0 && (
            <Badge variant="outline" className="gap-1 text-semantic">
              <AlertTriangle aria-hidden="true" className="size-3" />
              {resultat.avertissements.length === 1
                ? '1 réserve'
                : `${resultat.avertissements.length} réserves`}
            </Badge>
          )}
        </div>

        <div className="mt-4">
          <BarresSousScores
            sousScores={resultat.sousScores}
            educationEvaluable={resultat.educationEvaluable}
          />
        </div>

        {/*
          LE DÉPLIANT, ET CE QU'IL N'A PAS LE DROIT DE CONTENIR.

          Il montre les PASTILLES des compétences, rien d'autre. Les preuves
          tirées du CV restent écrites en clair dans le panneau de détail : D-044
          les a sorties d'un popover parce qu'une preuve qu'il faut découvrir est
          invisible à la projection, et les replier ici referait exactement cette
          faute.

          Aucun appel réseau : `resultat.competences` est déjà dans la réponse
          du classement (D-044). Déplier ne demande rien à personne.

          La hauteur est animée par `grid-template-rows: 0fr → 1fr` : la page ne
          saute pas, les cartes du dessous glissent avec la transition, et
          aucune hauteur n'est mesurée en JavaScript.
        */}
        {resultat.competences.length > 0 && (
          <>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              aria-expanded={ouvert}
              aria-controls={identifiant}
              onClick={() => setOuvert((etat) => !etat)}
              className="mt-3 -ml-2.5 text-muted-foreground"
            >
              {ouvert ? 'Masquer' : 'Voir'} les {resultat.competences.length}{' '}
              compétences de l’offre
              <ChevronDown
                aria-hidden="true"
                className={cn(
                  'size-4 transition-transform duration-300',
                  ouvert && 'rotate-180',
                )}
              />
            </Button>

            <div
              id={identifiant}
              className={cn(
                'grid transition-[grid-template-rows] duration-300 ease-out',
                ouvert ? 'grid-rows-[1fr]' : 'grid-rows-[0fr]',
              )}
            >
              <div className="overflow-hidden">
                <div className="mt-3 grid gap-2.5">
                  <GroupeCompetences titre="Requises" competences={requises} />
                  <GroupeCompetences titre="Souhaitées" competences={souhaitees} />
                </div>
              </div>
            </div>
          </>
        )}
      </div>

      <div className="flex shrink-0 flex-col items-end justify-between gap-4">
        <p className="text-right">
          {/* `pourcentage` vient du serveur. Le recalculer depuis `score`
              serait un second arrondi, donc une seconde verite possible. */}
          {/* Sans ce libelle, un lecteur d'ecran annonce « 49 pour cent »
              apres les quatre sous-scores, sans dire de quoi il s'agit : le
              chiffre le plus important de la carte serait le seul sans nom. */}
          <span className="sr-only">Score de correspondance : </span>
          <span className="font-display text-3xl leading-none font-bold tabular-nums sm:text-4xl">
            {pourcentage}
          </span>
          <span className="text-sm text-muted-foreground"> %</span>
        </p>
        {/* `asChild` : le lien garde sa sémantique de lien — c'est bien une
            navigation — et prend les états de `Button`, écrits une fois. */}
        <Button asChild variant="outline" size="sm">
          <Link to={`/classement/${resultat.offreId}`}>
            Détail
            <span className="sr-only"> de {resultat.offreTitre}</span>
            <ArrowRight aria-hidden="true" className="size-4" />
          </Link>
        </Button>
      </div>
    </article>
  )
}

/**
 * Un groupe de pastilles, requises ou souhaitées (§13, ordre dans
 * `grouperParPoids`).
 *
 * **Une compétence absente porte un style distinct**, et pas seulement une
 * couleur : la pastille `MISSING` a déjà son icône et son mot (§8, WCAG
 * 1.4.1), et le nom de la compétence passe en gris avec un cadre en pointillé
 * — la même convention que la zone de dépôt, où le pointillé veut dire « rien
 * ici pour l'instant ».
 */
function GroupeCompetences({
  titre,
  competences,
}: {
  titre: string
  competences: readonly CompetenceResultat[]
}) {
  if (competences.length === 0) return null

  return (
    <div>
      <p className="eyebrow">
        {titre} ({competences.length})
      </p>
      <ul className="mt-1.5 flex flex-wrap gap-1.5">
        {competences.map((competence, index) => {
          const absente = competence.etiquette === 'MISSING'
          return (
            <li
              key={`${competence.competenceOffre}-${index}`}
              className={cn(
                'anime-apparition inline-flex items-center gap-1.5 rounded-lg border px-2 py-1 text-xs',
                absente
                  ? 'border-dashed border-missing/40 text-muted-foreground'
                  : 'border-transparent bg-muted/60',
              )}
              style={{ animationDelay: `${Math.min(index, 8) * 45}ms` }}
            >
              <span className={cn('font-medium', absente && 'font-normal')}>
                {competence.competenceOffre}
              </span>
              <PastilleEtiquette etiquette={competence.etiquette} />
            </li>
          )
        })}
      </ul>
    </div>
  )
}

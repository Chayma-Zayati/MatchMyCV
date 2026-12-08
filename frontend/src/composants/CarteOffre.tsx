import { AlertTriangle, ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent } from '@/components/ui/card'
import { BarresSousScores } from '@/composants/BarresSousScores'
import type { Match } from '@/api/types'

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
 * d'offre.
 */

const TYPES: Record<string, string> = {
  internship: 'Stage',
  apprenticeship: 'Alternance',
  junior_job: 'Emploi débutant',
  job: 'Emploi',
}

export function CarteOffre({ resultat, rang }: { resultat: Match; rang: number }) {
  return (
    <Card className="transition-shadow hover:shadow-md">
      <CardContent className="flex gap-4">
        <span
          className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-muted text-sm font-semibold tabular-nums"
          aria-hidden="true"
        >
          {rang}
        </span>

        <div className="min-w-0 flex-1">
          <h3 className="truncate text-base font-semibold">
            <Link
              to={`/classement/${resultat.offreId}`}
              // Repere de retour du focus a la fermeture du panneau. Le panneau
              // etant une route, il se monte deja ouvert et Radix n'a aucun
              // element d'origine a restaurer : c'est l'ecran qui s'en charge.
              data-offre={resultat.offreId ?? undefined}
              className="rounded hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            >
              {/* Le rang est repete ici pour les lecteurs d'ecran : la
                  pastille ci-dessus est decorative, et l'intitule du lien doit
                  se suffire a lui-meme hors contexte. */}
              <span className="sr-only">Rang {rang} : </span>
              {resultat.offreTitre}
            </Link>
          </h3>

          <p className="mt-0.5 truncate text-sm text-muted-foreground">
            {resultat.offreEntreprise}
          </p>

          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            {resultat.offreType && (
              <Badge variant="secondary">
                {TYPES[resultat.offreType] ?? resultat.offreType}
              </Badge>
            )}
            {resultat.offreDomaine && (
              <Badge variant="outline">{resultat.offreDomaine}</Badge>
            )}
            {resultat.avertissements.length > 0 && (
              <Badge variant="outline" className="gap-1 text-amber-700">
                <AlertTriangle aria-hidden="true" className="size-3" />
                {resultat.avertissements.length === 1
                  ? '1 réserve'
                  : `${resultat.avertissements.length} réserves`}
              </Badge>
            )}
          </div>

          <div className="mt-3">
            <BarresSousScores
              sousScores={resultat.sousScores}
              educationEvaluable={resultat.educationEvaluable}
            />
          </div>
        </div>

        <div className="flex shrink-0 flex-col items-end justify-between">
          <p className="text-right">
            {/* `pourcentage` vient du serveur. Le recalculer depuis `score`
                serait un second arrondi, donc une seconde verite possible. */}
            {/* Sans ce libelle, un lecteur d'ecran annonce « 49 pour cent »
                apres les quatre sous-scores, sans dire de quoi il s'agit : le
                chiffre le plus important de la carte serait le seul sans nom. */}
            <span className="sr-only">Score de correspondance : </span>
            <span className="text-3xl font-bold tabular-nums">
              {resultat.pourcentage}
            </span>
            <span className="text-sm text-muted-foreground"> %</span>
          </p>
          <Link
            to={`/classement/${resultat.offreId}`}
            className="flex items-center gap-1 rounded text-sm font-medium text-primary hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            Détail
            <span className="sr-only"> de {resultat.offreTitre}</span>
            <ChevronRight aria-hidden="true" className="size-4" />
          </Link>
        </div>
      </CardContent>
    </Card>
  )
}

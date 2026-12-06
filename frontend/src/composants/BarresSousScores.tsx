import { Progress } from '@/components/ui/progress'
import type { SousScores } from '@/api/types'

/**
 * Les quatre sous-scores de §9, en barres.
 *
 * Ils sont affichés TELS QUE L'API LES REND. Ce composant ne multiplie rien par
 * un poids, ne recompose pas le score et ne vérifie pas que la somme pondérée
 * retombe sur `score` : ce serait une seconde implémentation de §9.6, donc les
 * « deux implémentations, deux scores » que §15 interdit. La maquette du
 * 2026-12-06 calculait ses valeurs d'exemple dans la page ; c'était pour que
 * des nombres fictifs restent cohérents entre eux, et ce serait une faute ici.
 *
 * `× 100` et l'arrondi ne sont pas un calcul de score : §9.6 dit « Affichage :
 * 100 × S_match, arrondi ». C'est la mise en forme que la spécification décrit.
 */

const LIBELLES: { cle: keyof SousScores; libelle: string }[] = [
  { cle: 'skills', libelle: 'Compétences' },
  { cle: 'projects', libelle: 'Projets' },
  { cle: 'education', libelle: 'Formation' },
  { cle: 'global', libelle: 'Similarité globale' },
]

interface Proprietes {
  sousScores: SousScores
  /**
   * Faux uniquement pour une offre collée sans domaine (D-043) : `education`
   * vaut alors 0 sans que ce 0 soit une mesure. La barre est remplacée par une
   * phrase, et surtout pas affichée à zéro — confondre une ABSENCE
   * D'INFORMATION avec une MESURE ferait passer le vrai zéro du domaine `autre`
   * (D-042) et celui-là pour la même chose.
   */
  educationEvaluable?: boolean
}

export function BarresSousScores({ sousScores, educationEvaluable = true }: Proprietes) {
  return (
    <dl className="grid gap-2">
      {LIBELLES.map(({ cle, libelle }) => {
        const nonEvaluable = cle === 'education' && !educationEvaluable
        const valeur = sousScores[cle]
        const pourcentage = Math.round(valeur * 100)

        return (
          <div key={cle} className="grid grid-cols-[9rem_1fr_3rem] items-center gap-3">
            <dt className="text-xs text-muted-foreground">{libelle}</dt>
            {nonEvaluable ? (
              <dd className="col-span-2 text-xs text-muted-foreground italic">
                non évaluable : domaine non précisé
              </dd>
            ) : (
              <>
                <dd className="contents">
                  <Progress
                    value={pourcentage}
                    aria-label={`${libelle} : ${pourcentage} %`}
                    className="h-2"
                  />
                  <span className="text-right text-xs font-medium tabular-nums">
                    {pourcentage} %
                  </span>
                </dd>
              </>
            )}
          </div>
        )
      })}
    </dl>
  )
}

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

/**
 * Les deux sous-scores qui passent par la CALIBRATION de §9.5, donc les deux
 * seuls dont un 1,0000 puisse etre un PLAFOND D'ECHELLE et non une valeur
 * atteinte : `cal(s) = min(1, max(0, (s - a) / (b - a)))` confond toutes les
 * similarites au-dela de la borne haute.
 *
 * `skills` et `education` en sont absents a dessein. Un `skills` a 1 veut dire
 * que toutes les competences demandees sont la, et un `education` a 1 que les
 * domaines coincident (§9.3) : ce sont de vraies valeurs, et les nommer
 * « maximum de l'echelle » ferait passer une mesure pour un plafond — la faute
 * symetrique de celle que D-043 evite entre un zero mesure et une absence
 * d'information.
 */
const CALIBRES: (keyof SousScores)[] = ['projects', 'global']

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
  /**
   * Vrai dans les vues de DETAIL (panneau d'une offre, resultat d'une offre
   * collee), ou un sous-score calibre exactement egal a 1 porte la mention
   * « maximum de l'echelle ». Faux sur les cartes du classement : la colonne
   * des valeurs y fait 3rem et sept cartes repeteraient la meme phrase.
   *
   * Le front ne calcule rien : il NOMME une valeur recue du moteur. La
   * comparaison a 1 porte sur la valeur telle que l'API la rend.
   */
  nommerPlafond?: boolean
}

export function BarresSousScores({
  sousScores,
  educationEvaluable = true,
  nommerPlafond = false,
}: Proprietes) {
  return (
    <dl className="grid gap-2">
      {LIBELLES.map(({ cle, libelle }) => {
        const nonEvaluable = cle === 'education' && !educationEvaluable
        const valeur = sousScores[cle]
        const pourcentage = Math.round(valeur * 100)
        const auPlafond = nommerPlafond && valeur === 1 && CALIBRES.includes(cle)

        return (
          <div
            key={cle}
            className="grid grid-cols-[6.5rem_1fr_2.75rem] items-center gap-x-2 gap-y-0.5 sm:grid-cols-[9rem_1fr_3rem] sm:gap-x-3"
          >
            <dt className="text-xs text-muted-foreground">{libelle}</dt>
            {nonEvaluable ? (
              <dd className="col-span-2 text-xs text-muted-foreground italic">
                non évaluable : domaine non précisé
              </dd>
            ) : (
              <>
                <dd className="contents">
                  {/*
                    LA BARRE SE REMPLIT JUSQU'À LA VALEUR DU MOTEUR, et ne
                    peut pas s'arrêter ailleurs : `--decalage` porte la
                    position finale, qui est aussi celle que Radix pose en
                    style en ligne. L'animation n'a donc aucune valeur propre
                    — elle ne fait que parcourir le trajet.
                  */}
                  <Progress
                    value={pourcentage}
                    aria-label={`${libelle} : ${pourcentage} %`}
                    className="anime-barre h-2"
                    style={{ ['--decalage' as string]: `-${100 - pourcentage}%` }}
                  />
                  <span className="text-right text-xs font-medium tabular-nums">
                    {pourcentage} %
                  </span>
                  {auPlafond && (
                    <span className="col-start-2 col-span-2 text-xs italic text-muted-foreground">
                      100 % (maximum de l’échelle)
                    </span>
                  )}
                </dd>
              </>
            )}
          </div>
        )
      })}
    </dl>
  )
}

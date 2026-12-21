import { AlertTriangle } from 'lucide-react'
import { useRef } from 'react'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet'
import { Separator } from '@/components/ui/separator'
import { BarresSousScores } from '@/composants/BarresSousScores'
import { CompetenceExpliquee } from '@/composants/CompetenceExpliquee'
import { grouperParPoids } from '@/composants/etiquettes'
import { useCompteur } from '@/composants/useCompteur'
import type { Match } from '@/api/types'

/**
 * Écran 3 — pourquoi cette offre est classée là.
 *
 * C'est l'écran qui montre le cœur du projet, donc celui qui a été écrit avant
 * les écrans secondaires et non après (ordre du plan validé le 2026-12-06).
 *
 * **Aucun appel réseau ici** (D-044). `resultat` vient du classement déjà
 * chargé. Un second appel avec `jobId` rendrait des valeurs à 1e-6 près des
 * premières (D-035 : l'encodeur met ses vecteurs en cache par texte et la
 * composition des lots déplace les scores de 2 à 5·10⁻⁹), donc la carte et son
 * panneau afficheraient DEUX NOMBRES DIFFÉRENTS pour la même offre. Ce
 * composant ne reçoit d'ailleurs aucune fonction d'appel : la règle est
 * structurelle, pas une discipline.
 *
 * **Requises avant souhaitées** (§13). Le regroupement lit `poids` — 2 ou 1 —
 * tel que le moteur l'a fixé (D-018 : une compétence portant les deux marqueurs
 * est comptée requise). Rien n'est recalculé.
 */

interface Proprietes {
  resultat: Match
  /** Appelé à la fermeture : par Échap, par le bouton, ou par un clic dehors. */
  onFermer: () => void
}

export function PanneauDetail({ resultat, onFermer }: Proprietes) {
  const titre = useRef<HTMLHeadingElement>(null)

  const { requises, souhaitees } = grouperParPoids(resultat.competences)
  // 0 → `resultat.pourcentage`, et la derniere image porte exactement cette
  // valeur : le panneau et la carte affichent donc le meme chiffre (D-044).
  const pourcentage = useCompteur(resultat.pourcentage, 900)

  return (
    <Sheet
      open
      onOpenChange={(ouvert) => {
        if (!ouvert) onFermer()
      }}
    >
      <SheetContent
        side="right"
        aria-label={`Détail de ${resultat.offreTitre}`}
        /*
         * Le focus entre dans le panneau, sur son TITRE.
         *
         * Par defaut Radix le pose sur le premier element focusable, qui est le
         * bouton de fermeture : un lecteur d'ecran annoncerait donc « fermer »
         * avant d'avoir dit de quoi parle le panneau. `preventDefault` est fait
         * ICI et non dans un effet, parce que Radix pose son focus initial
         * apres le montage -- un effet serait ecrase.
         */
        onOpenAutoFocus={(evenement) => {
          evenement.preventDefault()
          titre.current?.focus()
        }}
        /*
         * Sous 768 px, plein ecran : un panneau de 75 % de large sur telephone
         * laisse une bande inutilisable et rogne les preuves, qui sont
         * justement ce qu'il faut lire.
         */
        className="w-full max-w-none overflow-y-auto sm:max-w-none md:w-[34rem] md:max-w-[34rem]"
      >
        <SheetHeader className="pr-12">
          <SheetTitle ref={titre} tabIndex={-1} className="font-display text-xl font-bold text-balance">
            {resultat.offreTitre}
          </SheetTitle>
          <SheetDescription>
            {resultat.offreEntreprise}
            {resultat.offreId && <> · {resultat.offreId}</>}
          </SheetDescription>
        </SheetHeader>

        <div className="space-y-6 px-4 pb-10">
          <div>
            <p className="flex items-baseline gap-1.5">
              <span className="font-display text-5xl font-bold tabular-nums">
                {pourcentage}
              </span>
              <span className="text-muted-foreground">% de compatibilité</span>
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              Configuration {resultat.versionConfiguration}. Ce score mesure
              l'adéquation au contenu de l'offre ; vous restez seule juge de
              l'opportunité de postuler.
            </p>
          </div>

          <BarresSousScores
            sousScores={resultat.sousScores}
            educationEvaluable={resultat.educationEvaluable}
            nommerPlafond
          />

          {/*
            Les reserves du moteur sont VISIBLES SANS RIEN DEPLIER. Taire un
            decoupage incertain donnerait une fausse impression de surete, et
            six CV de test sur douze sont signales non fiables : ce n'est pas un
            cas rare.
          */}
          {resultat.avertissements.length > 0 && (
            <div className="rounded-xl border border-semantic/40 bg-semantic-soft p-4">
              <p className="flex items-center gap-2 text-xs font-semibold text-semantic">
                <AlertTriangle aria-hidden="true" className="size-4 shrink-0" />
                Réserves de l'analyse
              </p>
              <ul className="mt-2 space-y-1 pl-6 text-xs">
                {resultat.avertissements.map((avertissement, index) => (
                  <li key={index} className="list-disc">
                    {avertissement}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <Separator />

          <section>
            <h3 className="font-display text-sm font-semibold">
              Compétences requises{' '}
              <span className="font-normal text-muted-foreground">
                ({requises.length})
              </span>
            </h3>
            {requises.length === 0 ? (
              <p className="mt-2 text-xs text-muted-foreground">
                Cette offre ne nomme aucune compétence requise.
              </p>
            ) : (
              <ul className="mt-1">
                {requises.map((competence, index) => (
                  <CompetenceExpliquee
                    key={competence.competenceOffre}
                    resultat={competence}
                    index={index}
                  />
                ))}
              </ul>
            )}
          </section>

          {souhaitees.length > 0 && (
            <section>
              <h3 className="font-display text-sm font-semibold">
                Compétences souhaitées{' '}
                <span className="font-normal text-muted-foreground">
                  ({souhaitees.length})
                </span>
              </h3>
              <ul className="mt-1">
                {souhaitees.map((competence, index) => (
                  <CompetenceExpliquee
                    key={competence.competenceOffre}
                    resultat={competence}
                    index={index}
                  />
                ))}
              </ul>
            </section>
          )}
        </div>
      </SheetContent>
    </Sheet>
  )
}

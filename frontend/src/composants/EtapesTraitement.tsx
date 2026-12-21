import { Check } from 'lucide-react'
import { cn } from 'cn'

/**
 * LES CINQ ÉTAPES DU TRAITEMENT, ET CE QU'ELLES ONT LE DROIT D'AFFIRMER.
 *
 * Ce composant ne décide rien. Il reçoit, pour chaque étape, un état que
 * l'écran a dérivé d'une RÉPONSE du serveur, et il le dessine. Il n'a ni
 * minuteur, ni compteur, ni pourcentage — et c'est la contrainte principale,
 * pas un choix d'implémentation.
 *
 * ──────────────────────────────────────────────────────────────────────────
 * CE QUE LE BACKEND DIT, ET CE QU'IL NE DIT PAS.
 *
 * Aucun des trois appels ne transmet d'avancement intermédiaire : ni
 * `POST /api/cvs`, ni `POST /api/matches`, ni `POST /api/analyses`. Chacun est
 * une requête unique qui rend un seul JSON à la fin — FastAPI non plus ne
 * diffuse rien (§17.3). Il n'y a donc aucune granularité à l'intérieur d'un
 * appel, et faire avancer les étapes une à une sur un `setTimeout` serait
 * inventer une mesure, ce que §0.2 interdit.
 *
 * Mais il reste une information VRAIE, et elle est plus fine qu'un simple
 * « en cours » : le pipeline de §7 est réparti sur **deux appels distincts**,
 * déclenchés par deux actions de l'utilisatrice.
 *
 *   `POST /api/cvs`      → lecture du PDF, compétences, projets et formation
 *   `POST /api/matches`  → similarités, puis classement
 *
 * Quand le premier a rendu sa réponse, on SAIT que ses trois étapes sont
 * terminées, et on peut le prouver par son contenu : le nombre de compétences,
 * de projets et de formations est dans la réponse. Les coches de cet écran
 * sont donc des faits reçus, jamais des suppositions — et la ligne de
 * progression ne se remplit qu'entre deux étapes réellement confirmées.
 *
 * Pendant un appel, TOUTES les étapes qu'il couvre sont marquées « en cours »
 * en même temps. C'est exact et c'est voulu : le serveur ne dit pas laquelle
 * est en train de tourner, et en désigner une seule serait affirmer un ordre
 * d'exécution qu'on ne mesure pas. La note sous la liste le dit en toutes
 * lettres.
 *
 * ──────────────────────────────────────────────────────────────────────────
 * UNE ÉTAPE RENOMMÉE, ET IL FAUT LE DIRE.
 *
 * L'étape demandée sous le nom « analyse des expériences » s'appelle ici
 * **« Projets et formation »**. Le moteur ne tire rien de la section
 * Expérience : §9 n'a aucun sous-score d'expérience, et les années
 * d'expérience relèvent du module de conditions (§14), abandonné par D-014.
 * Afficher « analyse des expériences » annoncerait un traitement qui n'existe
 * pas. Le nom retenu est celui de ce que la réponse contient réellement —
 * `projects` et `education`.
 */

export const ETAPES_PIPELINE = [
  { cle: 'lecture', titre: 'Lecture du document' },
  { cle: 'competences', titre: 'Extraction des compétences' },
  { cle: 'sections', titre: 'Projets et formation' },
  { cle: 'similarites', titre: 'Calcul des similarités' },
  { cle: 'classement', titre: 'Classement des résultats' },
] as const

export type CleEtape = (typeof ETAPES_PIPELINE)[number]['cle']

export type EtatEtape = 'attente' | 'en-cours' | 'fait'

export interface DetailEtape {
  etat: EtatEtape
  /**
   * Le fait que le serveur a renvoyé, une fois l'étape terminée : « 19
   * compétences reconnues », « 7 offres classées ». Jamais une estimation, et
   * jamais un pourcentage.
   */
  confirmation?: string
}

/**
 * « 1 projet » / « 2 projets ». Écrit une fois : les écrans qui alimentent ce
 * composant affichaient sinon « compétence(s) reconnue(s) », une forme qui
 * évite l'accord au lieu de le faire.
 */
export function accord(nombre: number, singulier: string, pluriel: string): string {
  return `${nombre} ${nombre === 1 ? singulier : pluriel}`
}

/** Le mot lu par un lecteur d'écran. La couleur et l'icône ne sont jamais
 *  seules porteuses de l'état (WCAG 1.4.1). */
const MOTS: Record<EtatEtape, string> = {
  attente: 'en attente',
  'en-cours': 'en cours',
  fait: 'terminée',
}

export function EtapesTraitement({
  etats,
  note,
  className,
}: {
  etats: Record<CleEtape, DetailEtape>
  /** La phrase qui dit ce que le serveur ne transmet pas. */
  note?: string
  className?: string
}) {
  return (
    <div className={cn('rounded-2xl bg-card p-5 ring-1 ring-foreground/10', className)}>
      <ol aria-label="Étapes du traitement" className="grid">
        {ETAPES_PIPELINE.map(({ cle, titre }, index) => {
          const { etat, confirmation } = etats[cle]
          const fait = etat === 'fait'
          const enCours = etat === 'en-cours'
          const derniere = index === ETAPES_PIPELINE.length - 1

          return (
            <li
              key={cle}
              aria-current={enCours ? 'step' : undefined}
              className={cn(
                'anime-apparition relative grid grid-cols-[1.75rem_minmax(0,1fr)] gap-x-3',
                !derniere && 'pb-5',
              )}
              style={{ animationDelay: `${index * 70}ms` }}
            >
              {/*
                LA LIGNE DE PROGRESSION. Elle ne se colore qu'en SORTIE d'une
                étape terminée : tant que l'étape du dessus n'est pas confirmée,
                le trait reste neutre. C'est pour cela qu'elle ne peut pas
                mentir — elle n'a aucune valeur propre, elle relit l'état.
              */}
              {!derniere && (
                <span
                  aria-hidden="true"
                  className={cn(
                    'absolute top-7 left-[0.8125rem] h-[calc(100%-1.75rem)] w-0.5 rounded-full transition-colors duration-500',
                    fait ? 'bg-exact' : 'bg-border',
                  )}
                />
              )}

              <span
                className={cn(
                  'z-10 flex size-7 items-center justify-center rounded-full text-xs font-semibold transition-colors duration-300',
                  fait && 'bg-exact-soft text-exact',
                  enCours && 'bg-accent text-accent-foreground',
                  etat === 'attente' && 'bg-muted text-muted-foreground',
                )}
              >
                {fait ? (
                  <Check aria-hidden="true" className="anime-coche size-4" />
                ) : enCours ? (
                  // L'INDICATEUR DE L'ÉTAPE ACTIVE. Un point qui bat plutôt
                  // qu'un rouet : trois étapes peuvent être actives ensemble,
                  // et trois rouets côte à côte agitent sans rien apprendre.
                  <span
                    aria-hidden="true"
                    className="size-2 animate-pulse rounded-full bg-accent-foreground"
                  />
                ) : (
                  index + 1
                )}
              </span>

              <div className="min-w-0 pt-0.5">
                <p
                  className={cn(
                    'text-sm font-medium transition-colors duration-300',
                    etat === 'attente' && 'text-muted-foreground',
                  )}
                >
                  {titre}
                  <span className="sr-only"> — {MOTS[etat]}</span>
                </p>
                {confirmation && (
                  <p className="mt-0.5 text-xs text-muted-foreground">{confirmation}</p>
                )}
              </div>
            </li>
          )
        })}
      </ol>

      {note && (
        <p className="mt-4 border-t border-border pt-3 text-xs leading-relaxed text-muted-foreground">
          {note}
        </p>
      )}
    </div>
  )
}

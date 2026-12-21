import { useEffect, useRef, useState } from 'react'
import { Navigate, useNavigate, useParams } from 'react-router-dom'
import { Skeleton } from '@/components/ui/skeleton'
import { CarteOffre } from '@/composants/CarteOffre'
import { CommentLeScoreEstCalcule } from '@/composants/CommentLeScoreEstCalcule'
import { EnTetePage } from '@/composants/EnTetePage'
import {
  EtapesTraitement,
  accord,
  type CleEtape,
  type DetailEtape,
} from '@/composants/EtapesTraitement'
import { Surligne } from '@/composants/Surligne'
import { EtatErreur } from '@/composants/EtatErreur'
import { PanneauDetail } from '@/composants/PanneauDetail'
import { classer } from '@/api/matchmycv'
import type { Classement as ClassementVue, ConfigurationGelee, Cv } from '@/api/types'

/**
 * Écran 2 — le catalogue ENTIER classé pour un CV.
 *
 * Trois règles tenues ici, chacune écrite quelque part :
 *
 * 1. **Aucun filtre**, ni type ni domaine (D-044). Sur sept offres ils
 *    n'apporteraient rien, et ils entrent en tension avec D-040, qui exige que
 *    le catalogue entier soit classé, quel que soit son effectif.
 * 2. **L'ordre n'est jamais retrié côté client** (§15). `resultats` arrive déjà
 *    classé, égalités départagées par identifiant d'offre. Un `sort` ici serait
 *    une seconde implémentation du classement, qui pourrait différer du moteur
 *    évalué.
 * 3. **Un seul appel** (D-044). La réponse porte déjà sous-scores, étiquettes et
 *    preuves de chaque offre, donc le panneau de détail n'a rien à redemander.
 *    Un second appel avec `jobId` rendrait des valeurs à 1e-6 près des
 *    premières (D-035) : la carte et son panneau afficheraient deux nombres
 *    différents pour la même offre.
 */

interface Proprietes {
  cv: Cv | null
  configuration: ConfigurationGelee | null
  /** Le classement déjà obtenu, conservé par `App` entre deux visites. */
  classement: ClassementVue | null
  onClassement: (classement: ClassementVue) => void
}

export function Classement({ cv, configuration, classement, onClassement }: Proprietes) {
  const [erreur, setErreur] = useState<unknown>(null)
  const [essai, setEssai] = useState(0)
  const { offreId } = useParams()
  const naviguer = useNavigate()
  const derniereOuverte = useRef<string | null>(null)

  const cvId = cv?.id ?? null
  const dejaCharge = classement !== null && classement.cvId === cvId

  useEffect(() => {
    if (cvId === null || dejaCharge) return
    let annule = false
    setErreur(null)
    classer(cvId)
      .then((obtenu) => {
        if (!annule) onClassement(obtenu)
      })
      .catch((probleme) => {
        if (!annule) setErreur(probleme)
      })
    return () => {
      annule = true
    }
    // `onClassement` est volontairement hors des dependances : la recreer a
    // chaque rendu de `App` relancerait l'appel en boucle.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cvId, dejaCharge, essai])

  /*
   * Le focus REVIENT sur la carte d'origine à la fermeture.
   *
   * Radix restaure le focus sur l'élément qui avait ouvert le panneau, mais ici
   * le panneau est une ROUTE : il se monte déjà ouvert, donc il n'y a rien à
   * restaurer de son point de vue. Sans cet effet, la fermeture renverrait le
   * focus au début du document et il faudrait retraverser toute la page au
   * clavier pour retrouver l'offre qu'on vient de lire. Le cas de la touche
   * Échap et celui du bouton « retour » du navigateur passent tous deux par là,
   * puisque les deux changent la route.
   */
  useEffect(() => {
    const precedente = derniereOuverte.current
    derniereOuverte.current = offreId ?? null
    if (offreId || !precedente) return
    document
      .querySelector<HTMLElement>(`[data-offre="${precedente}"]`)
      ?.focus()
  }, [offreId])

  // Sans CV, il n'y a rien a classer. Retour au depot plutot qu'un ecran vide.
  if (cv === null) return <Navigate to="/depot" replace />

  /* Terminées parce que la réponse de `POST /api/cvs` est en main, en cours
     parce que `POST /api/matches` est en vol. Rien n'est deviné. */
  const etapes: Record<CleEtape, DetailEtape> = {
    lecture: { etat: 'fait', confirmation: `CV ${cv.label} déposé.` },
    competences: {
      etat: 'fait',
      confirmation: `${accord(cv.skills?.length ?? 0, 'compétence reconnue', 'compétences reconnues')}.`,
    },
    sections: {
      etat: 'fait',
      confirmation: `${accord(cv.projects?.length ?? 0, 'projet', 'projets')}, ${accord(cv.education?.length ?? 0, 'formation', 'formations')}.`,
    },
    similarites: { etat: dejaCharge ? 'fait' : 'en-cours' },
    classement: {
      etat: dejaCharge ? 'fait' : 'en-cours',
      confirmation: dejaCharge
        ? `${accord(classement.resultats.length, 'offre classée', 'offres classées')}.`
        : undefined,
    },
  }

  const selectionnee = dejaCharge
    ? (classement.resultats.find((r) => r.offreId === offreId) ?? null)
    : null

  return (
    <div className="space-y-8">
      <EnTetePage
        eyebrow="Parcours candidate · étape 2"
        titre={
          <>
            Tout le catalogue, <Surligne>classé</Surligne> pour vous.
          </>
        }
        introduction="Chaque offre reçoit un rang et quatre sous-scores. L’ordre vient du moteur : il n’est jamais recalculé ici, et aucun filtre ne retire d’offre du classement."
      />

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="min-w-0">
          {/*
            `role="status"` et `aria-live="polite"` : le classement arrive après
            plusieurs secondes d'encodage, sans que rien ne bouge au clavier. Sans
            cette région, une personne qui utilise un lecteur d'écran n'apprendrait
            jamais que le calcul est terminé — elle entendrait « Calcul en cours »
            puis plus rien. `polite` et non `assertive` : l'attente est prévue, on
            n'interrompt pas la lecture en cours.
          */}
          <p role="status" aria-live="polite" className="text-sm text-muted-foreground">
            {dejaCharge
              ? `Les ${classement.resultats.length} offres du catalogue, classées pour ${classement.cvLibelle}.`
              : `Calcul en cours pour ${cv.label}…`}
          </p>

          {erreur !== null && (
            <div className="mt-6">
              <EtatErreur erreur={erreur} onReessayer={() => setEssai((n) => n + 1)} />
            </div>
          )}

          {erreur === null && !dejaCharge && (
            <div className="mt-6 grid gap-3" aria-busy="true">
              {/*
                LES TROIS PREMIÈRES ÉTAPES SONT DÉJÀ CONFIRMÉES, et elles le
                sont par une réponse reçue : le CV a été déposé, et son contenu
                — compétences, projets, formation — est dans `cv`. Les afficher
                comme terminées n'est donc pas une supposition. Les deux
                dernières sont celles de `POST /api/matches`, en vol : elles
                passent « en cours » ENSEMBLE, parce que l'appel ne distingue
                pas le calcul du classement.
              */}
              <EtapesTraitement
                etats={etapes}
                note="Le calcul des similarités et le classement se font en un seul appel : aucun avancement intermédiaire n’est transmis, donc aucune progression chiffrée n’est affichée."
              />
              {[0, 1].map((i) => (
                <Skeleton key={i} className="h-44 w-full rounded-2xl" />
              ))}
            </div>
          )}

          {dejaCharge && (
            <>
              <ol className="mt-5 grid gap-4">
                {classement.resultats.map((resultat, index) => (
                  <li key={resultat.offreId ?? index}>
                    <CarteOffre resultat={resultat} rang={index + 1} />
                  </li>
                ))}
              </ol>

              {classement.resultats.length === 0 && (
                <p className="mt-6 text-sm text-muted-foreground">
                  Le catalogue est vide. Il se charge par script (
                  <code>database/seeds/jobs/</code>) ou par le formulaire de
                  publication.
                </p>
              )}
            </>
          )}
        </div>

        <aside className="space-y-4">
          <CommentLeScoreEstCalcule configuration={configuration} />
          <p className="rounded-xl bg-muted/60 px-4 py-3 text-xs leading-relaxed text-muted-foreground">
            Le rang est affiché parce que deux offres peuvent porter le même
            pourcentage à l’écran : les scores sont arrondis à quatre décimales,
            alors que l’ordre est calculé sur les valeurs complètes.
          </p>
        </aside>
      </div>

      {/*
        Le panneau lit `selectionnee`, prise dans le classement DEJA CHARGE.
        Aucun appel reseau n'est declenche par son ouverture (D-044), et il ne
        recoit aucune fonction d'appel : la regle est structurelle.

        `replace` a la fermeture : sans lui, le bouton « retour » reouvrirait le
        panneau qu'on vient de fermer.
      */}
      {selectionnee && (
        <PanneauDetail
          resultat={selectionnee}
          onFermer={() => naviguer('/classement', { replace: true })}
        />
      )}
    </div>
  )
}

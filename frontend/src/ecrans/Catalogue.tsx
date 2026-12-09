import { useCallback, useEffect, useState } from 'react'
import { Building2, MapPin } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { EtatErreur } from '@/composants/EtatErreur'
import { lireOffres } from '@/api/matchmycv'
import { DOMAINES } from '@/api/matchmycv'
import type { CompetenceOffre, Offre } from '@/api/types'

/**
 * « Catalogue » — toutes les offres publiées dans l'application, SANS CV.
 *
 * Cinquième écran, ajouté le 2026-12-09 (**D-048**). §18 en décrivait quatre
 * plus « Mon CV » ; l'écart est consigné, et la raison tient en une phrase :
 * le classement montre déjà le catalogue ENTIER (D-040 l'exige), mais seulement
 * après le dépôt d'un CV, donc rien ne permettait de voir ce que
 * l'application contient avant d'y déposer un document personnel.
 *
 * **AUCUN SCORE, ET CE N'EST PAS UN OUBLI.** Un score n'existe qu'au regard
 * d'un CV (§9) ; en afficher un ici — ou une « popularité », ou un classement
 * quelconque — serait inventer une valeur que le moteur n'a pas calculée. Cet
 * écran décrit les offres, il ne les ordonne pas : elles sortent dans l'ordre
 * que l'API rend, et **ne sont jamais retriées ici** (§15, comme le
 * classement).
 *
 * **Aucun champ d'URL** (§28) : l'API n'en rend aucun, la colonne n'existe même
 * pas en base, et l'application ne visite jamais de lien.
 *
 * **Aucune offre du corpus** : `GET /api/jobs` ne rend que l'origine
 * `PUBLISHED`, et le cloisonnement est un refus côté serveur, pas un filtre
 * d'affichage (R12).
 */

interface Proprietes {
  /** Vrai si un CV est déjà déposé : on propose alors d'aller au classement. */
  cvCharge: boolean
}

const TYPES: Record<string, string> = {
  internship: 'Stage',
  apprenticeship: 'Alternance',
  junior_job: 'Emploi débutant',
  job: 'Emploi',
}

/** Le libellé lisible d'un domaine, ou la valeur brute si elle est inconnue. */
function nomDomaine(valeur: string): string {
  return DOMAINES.find((domaine) => domaine.valeur === valeur)?.libelle ?? valeur
}

function Pastilles({ competences }: { competences: CompetenceOffre[] }) {
  // Requises avant souhaitees, comme le panneau de detail : §13 impose cet
  // ordre, et ce n'est pas qu'une habitude -- une competence requise pese
  // double dans le score (§9.1).
  const requises = competences.filter((c) => c.exigence === 'REQUIRED')
  const souhaitees = competences.filter((c) => c.exigence === 'PREFERRED')

  return (
    <div className="mt-3 space-y-2">
      {[
        { titre: 'Requises', liste: requises },
        { titre: 'Souhaitées', liste: souhaitees },
      ]
        .filter(({ liste }) => liste.length > 0)
        .map(({ titre, liste }) => (
          <div key={titre}>
            <h3 className="text-xs font-medium text-muted-foreground">
              {titre} ({liste.length})
            </h3>
            <ul className="mt-1 flex flex-wrap gap-1.5">
              {liste.map((competence) => (
                <li
                  key={competence.competenceId}
                  className="rounded-md border border-input px-2 py-0.5 text-xs"
                  // L'ECRITURE DE L'OFFRE est affichee, l'identifiant canonique
                  // est en infobulle : c'est la normalisation de §7.4 rendue
                  // visible, et c'est un argument d'explicabilite.
                  title={`identifiant canonique : ${competence.competenceId}`}
                >
                  {competence.termeOffre}
                </li>
              ))}
            </ul>
          </div>
        ))}
    </div>
  )
}

export function Catalogue({ cvCharge }: Proprietes) {
  const [offres, setOffres] = useState<Offre[] | null>(null)
  // `unknown` et non une chaine : `EtatErreur` lit le STATUT de l'erreur pour
  // decider si reessayer a un sens, et rend le message du serveur tel quel.
  const [erreur, setErreur] = useState<unknown>(null)
  const [tentative, setTentative] = useState(0)

  const reessayer = useCallback(() => {
    setErreur(null)
    setOffres(null)
    setTentative((n) => n + 1)
  }, [])

  useEffect(() => {
    let annule = false
    lireOffres()
      .then((lues) => {
        if (!annule) {
          setOffres(lues)
          setErreur(null)
        }
      })
      .catch((echec: unknown) => {
        if (!annule) setErreur(echec)
      })
    return () => {
      annule = true
    }
  }, [tentative])

  return (
    <section className="max-w-3xl">
      <h1 className="text-2xl font-semibold">Catalogue</h1>
      <p className="mt-1 text-sm text-muted-foreground">
        Les opportunités publiées dans l’application. Aucun score ici : un score n’existe
        qu’au regard d’un CV.{' '}
        {cvCharge
          ? 'Votre classement est dans « Classement ».'
          : 'Déposez un CV pour les voir classées et expliquées.'}
      </p>

      {erreur !== null && (
        <div className="mt-6">
          <EtatErreur erreur={erreur} onReessayer={reessayer} />
        </div>
      )}

      {/*
        La region est ANNONCEE : l'appel prend un instant et rien ne bouge au
        clavier pendant ce temps. Meme correction que le classement et l'offre
        collee, faite a l'etape 6 du front.
      */}
      <div role="status" aria-live="polite" className="mt-6">
        {offres === null && erreur === null && (
          <p className="text-sm text-muted-foreground">Chargement du catalogue…</p>
        )}
        {offres !== null && (
          <p className="text-sm text-muted-foreground">
            {offres.length} offre{offres.length > 1 ? 's' : ''} publiée
            {offres.length > 1 ? 's' : ''}.
          </p>
        )}
      </div>

      {offres !== null && (
        <ul className="mt-4 grid gap-4">
          {offres.map((offre) => (
            <li key={offre.id}>
              <Card>
                <CardContent className="pt-6">
                  <h2 className="text-base font-semibold">{offre.titre}</h2>

                  <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
                    <span className="inline-flex items-center gap-1">
                      <Building2 aria-hidden="true" className="size-3.5" />
                      {offre.entreprise}
                    </span>
                    {offre.localisation !== null && offre.localisation !== '' && (
                      <span className="inline-flex items-center gap-1">
                        <MapPin aria-hidden="true" className="size-3.5" />
                        {offre.localisation}
                      </span>
                    )}
                    <span>{TYPES[offre.type] ?? offre.type}</span>
                    <span>{nomDomaine(offre.domaine)}</span>
                    <span className="font-mono text-[0.7rem]">{offre.offreId}</span>
                  </p>

                  {offre.competences.length > 0 ? (
                    <Pastilles competences={offre.competences} />
                  ) : (
                    <p className="mt-3 text-xs italic text-muted-foreground">
                      Aucune compétence extraite de cette offre.
                    </p>
                  )}
                </CardContent>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

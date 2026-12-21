import { useCallback, useEffect, useMemo, useState } from 'react'
import { Building2, Inbox, MapPin, SearchX } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { EnTetePage } from '@/composants/EnTetePage'
import { EtatErreur } from '@/composants/EtatErreur'
import {
  FILTRE_VIDE,
  FiltreOffres,
  TOUS,
  filtreActif,
  type EtatFiltre,
} from '@/composants/FiltreOffres'
import { Surligne } from '@/composants/Surligne'
import { TYPES_LISIBLES, nomDomaine } from '@/composants/libelles'
import { lireOffres } from '@/api/matchmycv'
import type { CompetenceOffre, Offre } from '@/api/types'

/**
 * « Catalogue » — toutes les offres publiées dans l'application, SANS CV.
 *
 * Cinquième écran, ajouté le 2026-12-09 (**D-048**). Le classement montre déjà
 * le catalogue ENTIER (D-040 l'exige), mais seulement après le dépôt d'un CV,
 * donc rien ne permettait de voir ce que l'application contient avant d'y
 * déposer un document personnel.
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

function Pastilles({ competences }: { competences: CompetenceOffre[] }) {
  // Requises avant souhaitees, comme le panneau de detail : §13 impose cet
  // ordre, et ce n'est pas qu'une habitude -- une competence requise pese
  // double dans le score (§9.1).
  const requises = competences.filter((c) => c.exigence === 'REQUIRED')
  const souhaitees = competences.filter((c) => c.exigence === 'PREFERRED')

  return (
    <div className="mt-4 space-y-3">
      {[
        { titre: 'Requises', liste: requises, pointille: false },
        { titre: 'Souhaitées', liste: souhaitees, pointille: true },
      ]
        .filter(({ liste }) => liste.length > 0)
        .map(({ titre, liste, pointille }) => (
          <div key={titre}>
            <h3 className="text-xs font-medium text-muted-foreground">
              {titre} ({liste.length})
            </h3>
            <ul className="mt-1.5 flex flex-wrap gap-1.5">
              {liste.map((competence) => (
                <li
                  key={competence.competenceId}
                  className={
                    'rounded-md px-2 py-0.5 text-xs ' +
                    (pointille
                      ? 'border border-dashed border-input text-muted-foreground'
                      : 'bg-muted font-medium')
                  }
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

/**
 * Le filtrage lui-même. Il est ici, et non dans `FiltreOffres`, parce que
 * c'est l'écran qui détient la liste : le composant de commandes n'a pas à
 * connaître la forme d'une offre.
 */
function filtrer(offres: Offre[], filtre: EtatFiltre): Offre[] {
  const recherche = filtre.texte.trim().toLowerCase()
  return offres.filter((offre) => {
    if (filtre.type !== TOUS && offre.type !== filtre.type) return false
    if (filtre.domaine !== TOUS && offre.domaine !== filtre.domaine) return false
    if (recherche === '') return true
    // La recherche porte sur ce qui est AFFICHE, plus les ecritures des
    // competences : chercher « java » doit trouver une offre qui le demande.
    const champs = [
      offre.titre,
      offre.entreprise,
      offre.localisation ?? '',
      offre.offreId,
      ...offre.competences.map((competence) => competence.termeOffre),
      ...offre.competences.map((competence) => competence.competenceId),
    ]
    return champs.some((champ) => champ.toLowerCase().includes(recherche))
  })
}

export function Catalogue({ cvCharge }: Proprietes) {
  const [offres, setOffres] = useState<Offre[] | null>(null)
  // `unknown` et non une chaine : `EtatErreur` lit le STATUT de l'erreur pour
  // decider si reessayer a un sens, et rend le message du serveur tel quel.
  const [erreur, setErreur] = useState<unknown>(null)
  const [tentative, setTentative] = useState(0)
  const [filtre, setFiltre] = useState<EtatFiltre>(FILTRE_VIDE)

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

  const visibles = useMemo(
    () => (offres === null ? null : filtrer(offres, filtre)),
    [offres, filtre],
  )
  const actif = filtreActif(filtre)

  // Construites depuis les offres RECUES : une option qui ne rendrait rien
  // ferait croire a un catalogue vide.
  const typesPresents = useMemo(
    () => [...new Set((offres ?? []).map((offre) => offre.type))].sort(),
    [offres],
  )
  const domainesPresents = useMemo(
    () => [...new Set((offres ?? []).map((offre) => offre.domaine))].sort(),
    [offres],
  )

  return (
    <div className="space-y-8">
      <EnTetePage
        eyebrow="Catalogue · ouvert à tous"
        titre={
          <>
            Les offres, <Surligne>sans déposer</Surligne> de CV.
          </>
        }
        introduction="Les opportunités publiées dans l’application, avec les compétences que le moteur y a reconnues. Aucun score ici : un score n’existe qu’au regard d’un CV."
        actions={
          cvCharge ? (
            <Button asChild variant="outline">
              <Link to="/classement">Votre classement est dans « Classement »</Link>
            </Button>
          ) : (
            <Button asChild>
              <Link to="/depot">Déposez un CV pour les voir classées</Link>
            </Button>
          )
        }
      />

      {erreur !== null && <EtatErreur erreur={erreur} onReessayer={reessayer} />}

      <div className="grid items-start gap-6 lg:grid-cols-[15rem_minmax(0,1fr)]">
        {offres !== null && offres.length > 0 ? (
          <FiltreOffres
            filtre={filtre}
            onChangement={setFiltre}
            typesPresents={typesPresents}
            domainesPresents={domainesPresents}
          />
        ) : (
          // Rien a filtrer : la colonne reste vide plutot que de montrer des
          // commandes qui ne pourraient agir sur aucune offre.
          <div className="hidden lg:block" />
        )}

        <div className="min-w-0">
          {/*
            La region est ANNONCEE : l'appel prend un instant et rien ne bouge
            au clavier pendant ce temps, et le nombre d'offres change ensuite a
            chaque frappe dans le filtre -- une personne qui ne voit pas la
            liste doit l'entendre.
          */}
          <div role="status" aria-live="polite">
            {offres === null && erreur === null && (
              <p className="text-sm text-muted-foreground">Chargement du catalogue…</p>
            )}
            {offres !== null && visibles !== null && (
              <p className="text-sm text-muted-foreground">
                {actif
                  ? `${visibles.length} offre${visibles.length > 1 ? 's' : ''} sur ${offres.length}.`
                  : `${offres.length} offre${offres.length > 1 ? 's' : ''} publiée${offres.length > 1 ? 's' : ''}.`}
              </p>
            )}
          </div>

          {visibles !== null && visibles.length === 0 && offres !== null && (
            /*
              L'ÉTAT VIDE, ET SON ILLUSTRATION RESTE UNE ICÔNE.

              Elle est `aria-hidden` : c'est la PHRASE qui porte l'information,
              et elle dit toujours l'effectif réel du catalogue. Sans ce
              rappel, une liste vide se lirait « l'application ne contient
              rien » alors que seul le filtre ne rend rien (D-049).

              Deux cas distincts, deux icônes : un catalogue réellement vide
              n'est pas un filtre trop étroit, et les confondre enverrait
              chercher le problème du mauvais côté.
            */
            <div className="anime-apparition mt-4 flex flex-col items-center gap-3 rounded-2xl border border-dashed border-input px-6 py-10 text-center">
              <span className="flex size-12 items-center justify-center rounded-2xl bg-muted text-muted-foreground">
                {offres.length === 0 ? (
                  <Inbox aria-hidden="true" className="size-5" />
                ) : (
                  <SearchX aria-hidden="true" className="size-5" />
                )}
              </span>
              <p className="max-w-sm text-sm text-muted-foreground">
                {offres.length === 0
                  ? 'Le catalogue ne contient aucune offre pour le moment.'
                  : `Aucune offre ne correspond à ce filtre. Le catalogue en compte ${offres.length}.`}
              </p>
            </div>
          )}

          {visibles !== null && (
            <ul className="mt-4 grid gap-4">
              {visibles.map((offre, index) => (
                /*
                  LA CLÉ EST L'IDENTIFIANT DE L'OFFRE, ET C'EST CE QUI REND LE
                  FILTRAGE SUPPORTABLE. React conserve alors le nœud d'une
                  offre qui survit au filtre : elle ne rejoue pas son
                  apparition à chaque frappe. Seules celles qui ENTRENT dans le
                  résultat sont montées, donc animées — c'est exactement la
                  transition voulue quand le résultat change, et rien de plus.
                  Une clé fondée sur l'index ferait clignoter toute la liste.
                */
                <li key={offre.id}>
                  <article
                    /*
                      Surélévation au survol : de l'ombre et deux pixels, pas
                      de `cursor-pointer`. La carte n'est pas cliquable — il
                      n'y a aucun lien vers l'offre, la donnée n'existe pas
                      (§28, D-049) — et un curseur de main promettrait une
                      destination qui n'existe pas.
                    */
                    className="anime-apparition rounded-2xl bg-card p-5 ring-1 ring-foreground/10 transition-[box-shadow,transform] duration-200 hover:-translate-y-0.5 hover:shadow-[0_1px_2px_rgba(24,20,10,0.04),0_10px_28px_-14px_rgba(24,20,10,0.3)]"
                    style={{ animationDelay: `${Math.min(index, 6) * 55}ms` }}
                  >
                    <h2 className="font-display text-base font-semibold text-balance">
                      {offre.titre}
                    </h2>

                    <p className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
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
                      <span>{TYPES_LISIBLES[offre.type] ?? offre.type}</span>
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
                  </article>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  )
}

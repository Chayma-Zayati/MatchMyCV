import { useCallback, useEffect, useMemo, useState } from 'react'
import { Building2, MapPin, X } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { EtatErreur } from '@/composants/EtatErreur'
import { DOMAINES, TYPES_OFFRE, lireOffres } from '@/api/matchmycv'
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

/*
  La liste vient de `matchmycv.ts`, partagee avec le formulaire de publication
  (D-050) : deux copies divergeraient, et c'est un test Java qui tient celle-la
  alignee sur `job.schema.json`.
*/
const TYPES: Record<string, string> = Object.fromEntries(
  TYPES_OFFRE.map(({ valeur, libelle }) => [valeur, libelle]),
)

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

const TOUS = '__tous__'

/**
 * Le filtre, demande le 2026-12-09 (D-049).
 *
 * Il porte sur le CATALOGUE, pas sur le classement. La distinction n'est pas
 * cosmetique : D-044 a ecarte les filtres du classement et D-040 EXIGE que le
 * catalogue entier y soit classe, quel que soit son effectif. Filtrer un
 * classement cacherait des offres dont le rang est le resultat publie ; filtrer
 * une liste descriptive ne cache aucun resultat.
 *
 * Les listes deroulantes sont construites a partir des offres RECUES, pas des
 * douze domaines du schema : proposer un domaine qui ne rendrait aucune offre
 * donnerait l'impression d'un catalogue vide.
 */
function filtrer(
  offres: Offre[],
  type: string,
  domaine: string,
  texte: string,
): Offre[] {
  const recherche = texte.trim().toLowerCase()
  return offres.filter((offre) => {
    if (type !== TOUS && offre.type !== type) return false
    if (domaine !== TOUS && offre.domaine !== domaine) return false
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
  const [type, setType] = useState(TOUS)
  const [domaine, setDomaine] = useState(TOUS)
  const [texte, setTexte] = useState('')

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
    () => (offres === null ? null : filtrer(offres, type, domaine, texte)),
    [offres, type, domaine, texte],
  )
  const filtreActif = type !== TOUS || domaine !== TOUS || texte.trim() !== ''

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

  function reinitialiser() {
    setType(TOUS)
    setDomaine(TOUS)
    setTexte('')
  }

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
        LE FILTRE. Des <select> et un <input> natifs : ils sont accessibles au
        clavier sans une ligne de code, annonces par les lecteurs d'ecran, et
        n'ajoutent aucune dependance. Chaque commande porte un <label> VISIBLE
        -- un placeholder seul disparait des qu'on tape.
      */}
      {offres !== null && offres.length > 0 && (
        <div className="mt-6 flex flex-wrap items-end gap-3 rounded-lg border p-3">
          <div className="min-w-[12rem] flex-1">
            <label htmlFor="filtre-texte" className="block text-xs font-medium">
              Rechercher
            </label>
            <input
              id="filtre-texte"
              type="search"
              value={texte}
              onChange={(evenement) => setTexte(evenement.target.value)}
              placeholder="titre, entreprise, compétence…"
              className="mt-1 w-full rounded-md border border-input px-2 py-1.5 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            />
          </div>

          <div>
            <label htmlFor="filtre-type" className="block text-xs font-medium">
              Type
            </label>
            <select
              id="filtre-type"
              value={type}
              onChange={(evenement) => setType(evenement.target.value)}
              className="mt-1 rounded-md border border-input px-2 py-1.5 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            >
              <option value={TOUS}>Tous</option>
              {typesPresents.map((valeur) => (
                <option key={valeur} value={valeur}>
                  {TYPES[valeur] ?? valeur}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="filtre-domaine" className="block text-xs font-medium">
              Domaine
            </label>
            <select
              id="filtre-domaine"
              value={domaine}
              onChange={(evenement) => setDomaine(evenement.target.value)}
              className="mt-1 rounded-md border border-input px-2 py-1.5 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            >
              <option value={TOUS}>Tous</option>
              {domainesPresents.map((valeur) => (
                <option key={valeur} value={valeur}>
                  {nomDomaine(valeur)}
                </option>
              ))}
            </select>
          </div>

          {filtreActif && (
            <button
              type="button"
              onClick={reinitialiser}
              className="inline-flex items-center gap-1.5 rounded-md border border-input px-2 py-1.5 text-sm hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            >
              <X aria-hidden="true" className="size-3.5" />
              Tout afficher
            </button>
          )}
        </div>
      )}

      {/*
        La region est ANNONCEE : l'appel prend un instant et rien ne bouge au
        clavier pendant ce temps, et le nombre d'offres change ensuite a chaque
        frappe dans le filtre -- une personne qui ne voit pas la liste doit
        l'entendre. Meme correction que le classement et l'offre collee.
      */}
      <div role="status" aria-live="polite" className="mt-6">
        {offres === null && erreur === null && (
          <p className="text-sm text-muted-foreground">Chargement du catalogue…</p>
        )}
        {offres !== null && visibles !== null && (
          <p className="text-sm text-muted-foreground">
            {filtreActif
              ? `${visibles.length} offre${visibles.length > 1 ? 's' : ''} sur ${offres.length}.`
              : `${offres.length} offre${offres.length > 1 ? 's' : ''} publiée${offres.length > 1 ? 's' : ''}.`}
          </p>
        )}
      </div>

      {visibles !== null && visibles.length === 0 && (
        <p className="mt-4 text-sm text-muted-foreground">
          Aucune offre ne correspond à ce filtre. Le catalogue en compte {offres?.length ?? 0}.
        </p>
      )}

      {visibles !== null && (
        <ul className="mt-4 grid gap-4">
          {visibles.map((offre) => (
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

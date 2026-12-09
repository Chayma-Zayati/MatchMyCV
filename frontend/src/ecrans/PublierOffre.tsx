import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Building2, CheckCircle2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Textarea } from '@/components/ui/textarea'
import { EtatErreur } from '@/composants/EtatErreur'
import { DOMAINES, LONGUEUR_MAX_OFFRE, TYPES_OFFRE, publierOffre } from '@/api/matchmycv'
import type { Offre } from '@/api/types'

/**
 * Écran 6 — « Publier une opportunité » (§17.1, parcours 4).
 *
 * C'EST LE SEUL ÉCRAN DESTINÉ À UNE ENTREPRISE, ET IL N'EN FAIT PAS UN ESPACE.
 * Écrit le 2026-12-09 (D-050), il referme un écart ancien : §28 met la
 * « publication par formulaire » en **P0**, §17.1 en fait le parcours 4, et
 * §18 d'origine portait une page « Publier une opportunité » — mais rien de
 * tout cela n'avait été écrit, ni l'endpoint ni l'écran.
 *
 * CE QUI NE REVIENT PAS : il n'y a **ni compte, ni session, ni rôle**. §17.1
 * l'écrit (« sans compte, démonstration locale ») et §28 maintient
 * l'authentification hors périmètre M1. Une entreprise ne se connecte pas,
 * ne possède pas ses offres et ne peut pas les modifier ensuite.
 *
 * TROIS CHAMPS N'EXISTENT PAS, ET CHACUN POUR UNE RAISON :
 * - **aucune adresse** (§28 hors périmètre, §29 critère d'acceptation, et la
 *   colonne n'existe pas en base — D-049) ;
 * - **aucun identifiant d'offre** : le serveur le génère. Le saisir
 *   permettrait d'écraser l'offre d'une autre entreprise, l'upsert étant
 *   idempotent, et sans comptes rien ne l'empêcherait ;
 * - **aucune compétence** : c'est le moteur qui les extrait du texte (§7.6).
 *   Les faire saisir ferait du formulaire une seconde source, et une offre
 *   serait décrite différemment selon qu'elle vient du script ou d'ici.
 *
 * LE REFUS EST UNE FONCTION, PAS UNE PANNE. Une offre dont le moteur extrait
 * moins de trois compétences est refusée en 422, avec SON message. L'écran le
 * montre tel quel et explique quoi faire : une offre dont rien ne s'extrait
 * recevrait `S_skills = 0` pour tout le monde, donc figurerait au classement
 * sans qu'aucun score ne veuille dire quoi que ce soit.
 *
 * APRÈS SUCCÈS, L'ÉCRAN MONTRE CE QUE LE MOTEUR A COMPRIS — les compétences
 * extraites, requises avant souhaitées. C'est la contrepartie du refus, et le
 * seul moyen de corriger une annonce mal rédigée. Aucun second appel : la
 * réponse de `POST /api/jobs` est déjà l'offre que le catalogue rendra.
 */

/** Pas de valeur par défaut déguisée : on choisit, on ne laisse pas choisir. */
const NON_CHOISI = ''

export function PublierOffre() {
  const [titre, setTitre] = useState('')
  const [entreprise, setEntreprise] = useState('')
  const [description, setDescription] = useState('')
  const [type, setType] = useState<string>(NON_CHOISI)
  const [domaine, setDomaine] = useState<string>(NON_CHOISI)
  const [localisation, setLocalisation] = useState('')

  const [publiee, setPubliee] = useState<Offre | null>(null)
  const [erreur, setErreur] = useState<unknown>(null)
  const [enCours, setEnCours] = useState(false)

  const tropLong = description.length > LONGUEUR_MAX_OFFRE
  const incomplet =
    titre.trim() === '' ||
    entreprise.trim() === '' ||
    description.trim() === '' ||
    type === NON_CHOISI ||
    domaine === NON_CHOISI

  function envoyer(evenement: React.FormEvent) {
    evenement.preventDefault()
    if (incomplet || tropLong || enCours) return

    setEnCours(true)
    setErreur(null)
    setPubliee(null)
    publierOffre({
      titre: titre.trim(),
      entreprise: entreprise.trim(),
      description,
      type,
      domaine,
      localisation: localisation.trim(),
    })
      .then((offre) => {
        setPubliee(offre)
        // Les champs sont vidés : publier deux fois le même texte créerait
        // deux offres (le serveur n'accepte aucun identifiant), et laisser le
        // formulaire rempli inviterait à le faire sans le vouloir.
        setTitre('')
        setEntreprise('')
        setDescription('')
        setType(NON_CHOISI)
        setDomaine(NON_CHOISI)
        setLocalisation('')
      })
      .catch(setErreur)
      .finally(() => setEnCours(false))
  }

  const requises = publiee?.competences.filter((c) => c.exigence === 'REQUIRED') ?? []
  const souhaitees = publiee?.competences.filter((c) => c.exigence === 'PREFERRED') ?? []

  return (
    <div className="mx-auto max-w-3xl">
      <h1 className="text-2xl font-semibold">Publier une opportunité</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        Collez le texte de votre offre : le moteur en extrait les compétences,
        et l’offre rejoint le catalogue. Vous n’avez aucune compétence à saisir,
        et il n’y a pas de compte à créer — cette démonstration est locale.
      </p>

      <form onSubmit={envoyer} className="mt-6 grid gap-4">
        <div>
          <label htmlFor="titre" className="block text-sm font-medium">
            Intitulé du poste <span aria-hidden="true">*</span>
          </label>
          <input
            id="titre"
            required
            maxLength={300}
            value={titre}
            onChange={(e) => setTitre(e.target.value)}
            placeholder="Stage développeur back end"
            className="mt-1 w-full rounded-md border border-input px-3 py-2 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          />
        </div>

        <div>
          <label htmlFor="entreprise" className="block text-sm font-medium">
            Entreprise <span aria-hidden="true">*</span>
          </label>
          <input
            id="entreprise"
            required
            maxLength={200}
            value={entreprise}
            onChange={(e) => setEntreprise(e.target.value)}
            className="mt-1 w-full rounded-md border border-input px-3 py-2 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          />
          <p className="mt-1 text-xs text-muted-foreground">
            Aucune vérification n’est faite : l’application ne contrôle pas
            l’existence de l’entreprise (limite déclarée).
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="type" className="block text-sm font-medium">
              Type d’opportunité <span aria-hidden="true">*</span>
            </label>
            <select
              id="type"
              required
              value={type}
              onChange={(e) => setType(e.target.value)}
              className="mt-1 w-full rounded-md border border-input px-3 py-2 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            >
              <option value={NON_CHOISI}>Choisir…</option>
              {TYPES_OFFRE.map(({ valeur, libelle }) => (
                <option key={valeur} value={valeur}>
                  {libelle}
                </option>
              ))}
            </select>
            <p className="mt-1 text-xs text-muted-foreground">
              Le type ne change jamais le score : il décrit l’offre.
            </p>
          </div>

          <div>
            <label htmlFor="domaine" className="block text-sm font-medium">
              Domaine <span aria-hidden="true">*</span>
            </label>
            <select
              id="domaine"
              required
              value={domaine}
              onChange={(e) => setDomaine(e.target.value)}
              className="mt-1 w-full rounded-md border border-input px-3 py-2 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            >
              <option value={NON_CHOISI}>Choisir…</option>
              {DOMAINES.map(({ valeur, libelle }) => (
                <option key={valeur} value={valeur}>
                  {libelle}
                </option>
              ))}
            </select>
            {/*
              D-042 : la colonne « autre » vaut 0,0 pour les sept domaines de
              formation, donc une offre classee ainsi donne S_education = 0 a
              TOUS les candidats. C'est une valeur legitime, jamais une
              commodite -- et le dire ici est plus honnete que de la cacher.
            */}
            {domaine === 'autre' && (
              <p className="mt-1 text-xs text-muted-foreground">
                « Autre » est admis, mais le sous-score de formation vaudra 0
                pour tous les candidats. À ne choisir que si aucun autre
                domaine ne décrit le poste.
              </p>
            )}
          </div>
        </div>

        <div>
          <label htmlFor="localisation" className="block text-sm font-medium">
            Localisation
          </label>
          <input
            id="localisation"
            maxLength={200}
            value={localisation}
            onChange={(e) => setLocalisation(e.target.value)}
            placeholder="Sousse"
            className="mt-1 w-full rounded-md border border-input px-3 py-2 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          />
          <p className="mt-1 text-xs text-muted-foreground">
            Facultative, et jamais une condition : elle n’entre pas dans le score.
          </p>
        </div>

        <div>
          <label htmlFor="description" className="block text-sm font-medium">
            Texte de l’offre <span aria-hidden="true">*</span>
          </label>
          <Textarea
            id="description"
            required
            rows={12}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Missions, technologies, profil recherché…"
            className="mt-1"
          />
          <p
            className={`mt-1 text-xs ${tropLong ? 'text-destructive' : 'text-muted-foreground'}`}
          >
            {description.length.toLocaleString('fr-FR')} /{' '}
            {LONGUEUR_MAX_OFFRE.toLocaleString('fr-FR')} caractères.{' '}
            {tropLong
              ? 'Texte trop long : il n’est pas tronqué, il est refusé.'
              : 'Nommez les technologies : ce sont elles que le moteur reconnaît.'}
          </p>
        </div>

        {/* Aucun champ d'adresse ici, et il n'y en aura pas (§28). */}
        <p className="text-xs text-muted-foreground">
          <span aria-hidden="true">*</span> champs obligatoires. L’application ne
          demande aucun lien et n’en visite aucun.
        </p>

        <div>
          <Button type="submit" disabled={incomplet || tropLong || enCours}>
            {enCours ? 'Analyse de l’offre…' : 'Publier l’offre'}
          </Button>
        </div>
      </form>

      {/*
        Region ANNONCEE : l'extraction prend un instant, et le resultat arrive
        sans qu'aucun focus ne bouge. Meme correction que le classement et
        l'offre collee, faite a l'etape 6 du front.
      */}
      <div role="status" aria-live="polite" className="mt-6">
        {enCours && (
          <p className="text-sm text-muted-foreground">
            Le moteur lit votre texte et en extrait les compétences…
          </p>
        )}
        {publiee !== null && (
          <Card className="border-exact">
            <CardContent className="pt-6">
              <h2 className="flex items-center gap-2 text-base font-semibold">
                <CheckCircle2 aria-hidden="true" className="size-5 text-exact" />
                Offre publiée : {publiee.titre}
              </h2>
              <p className="mt-1 flex items-center gap-1.5 text-sm text-muted-foreground">
                <Building2 aria-hidden="true" className="size-4" />
                {publiee.entreprise} — référence {publiee.offreId}
              </p>

              <p className="mt-4 text-sm">
                Voici ce que le moteur a compris de votre texte. C’est sur ces
                compétences, et sur elles seules, que les candidats seront
                comparés à votre offre.
              </p>

              <dl className="mt-3 grid gap-3">
                <div>
                  <dt className="text-xs font-medium text-muted-foreground">
                    Compétences requises ({requises.length})
                  </dt>
                  <dd className="mt-1 flex flex-wrap gap-1.5">
                    {requises.length === 0 ? (
                      <span className="text-sm text-muted-foreground">aucune</span>
                    ) : (
                      requises.map((competence) => (
                        <span
                          key={competence.competenceId}
                          className="rounded-full border px-2 py-0.5 text-xs"
                        >
                          {competence.libelle}
                        </span>
                      ))
                    )}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-medium text-muted-foreground">
                    Compétences souhaitées ({souhaitees.length})
                  </dt>
                  <dd className="mt-1 flex flex-wrap gap-1.5">
                    {souhaitees.length === 0 ? (
                      <span className="text-sm text-muted-foreground">aucune</span>
                    ) : (
                      souhaitees.map((competence) => (
                        <span
                          key={competence.competenceId}
                          className="rounded-full border border-dashed px-2 py-0.5 text-xs"
                        >
                          {competence.libelle}
                        </span>
                      ))
                    )}
                  </dd>
                </div>
              </dl>

              <p className="mt-4 text-sm">
                <Link to="/offres" className="underline">
                  Voir l’offre dans le catalogue
                </Link>
              </p>
            </CardContent>
          </Card>
        )}
      </div>

      {/*
        Le message du serveur est rendu TEL QUEL. Un refus a moins de trois
        competences (§7.6) est le cas le plus frequent, et le moteur est seul a
        pouvoir dire pourquoi. L'explication qui suit, elle, dit quoi faire.
      */}
      {erreur !== null && (
        <div className="mt-6">
          <EtatErreur erreur={erreur} />
          <p className="mt-2 text-sm text-muted-foreground">
            Si l’offre a été refusée faute de compétences reconnues, nommez
            explicitement les technologies attendues (langages, frameworks,
            outils). Une offre rédigée en termes généraux ne peut pas être
            comparée à un CV, et un score y serait trompeur plutôt qu’utile.
          </p>
        </div>
      )}
    </div>
  )
}

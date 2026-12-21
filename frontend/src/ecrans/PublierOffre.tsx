import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Building2, Check, Loader2, LogIn } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { CarteExplication } from '@/composants/CarteExplication'
import { EnTetePage } from '@/composants/EnTetePage'
import { EtatErreur } from '@/composants/EtatErreur'
import { ChampSelect, ChampTexte, ChampZoneTexte } from '@/composants/champs'
import { Surligne } from '@/composants/Surligne'
import { DOMAINES, LONGUEUR_MAX_OFFRE, TYPES_OFFRE, publierOffre } from '@/api/matchmycv'
import type { Entreprise, Offre } from '@/api/types'

/**
 * Écran 6 — « Publier une opportunité » (§17.1, parcours 4).
 *
 * C'EST LE SEUL ÉCRAN DESTINÉ À UNE ENTREPRISE, ET IL N'EN FAIT PAS UN ESPACE.
 * Écrit le 2026-12-09 (D-050), il referme un écart ancien : §28 met la
 * « publication par formulaire » en **P0**, §17.1 en fait le parcours 4, et
 * §18 d'origine portait une page « Publier une opportunité » — mais rien de
 * tout cela n'avait été écrit, ni l'endpoint ni l'écran.
 *
 * UN COMPTE EST DÉSORMAIS NÉCESSAIRE (D-052, 2026-12-21). Cet écran écrivait
 * « ni compte, ni session, ni rôle » — c'était vrai jusqu'au 20 décembre, et
 * ça ne l'est plus. La phrase est corrigée ici plutôt que laissée en place :
 * une interface qui affirme le contraire de ce qu'elle fait est exactement le
 * défaut que D-047 a coûté une fois, et il avait été trouvé par quelqu'un qui
 * REGARDAIT L'ÉCRAN, pas par une mesure.
 *
 * CE QUE LE COMPTE CHANGE, ET CE QU'IL NE CHANGE PAS. Il établit **qui a
 * publié** une offre — le propriétaire est lu dans la session et n'apparaît
 * nulle part dans le corps de la requête, sans quoi on publierait au nom
 * d'autrui. Il n'établit **pas** que l'entreprise existe : rien ne vérifie
 * qu'une adresse appartient à la société qu'elle nomme (§31, « publication
 * sans vérification de l'entreprise »). Et il ne concerne **que l'écriture** :
 * déposer un CV, lire le classement et analyser une offre collée restent sans
 * compte.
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
 * DEMANDE DU 2026-12-15, ET CE QUI EN A ÉTÉ REFUSÉ. La reprise interactive du
 * formulaire demandait aussi « l'ajout de compétences sous forme de tags » et
 * « la suppression des tags avec transition ». Les deux sont **refusés**, et
 * par la consigne elle-même — « ne pas modifier les règles métier du
 * formulaire » : §18 et D-050 écrivent qu'**aucune compétence n'est saisie**,
 * et un test le vérifie déjà. Supprimer un tag reviendrait de surcroît à
 * corriger à la main ce que le moteur a extrait, donc à publier une offre qui
 * ne dit pas ce que le moteur en a compris. Les tags animés ci-dessous sont
 * ceux que le moteur **rend** ; ils apparaissent un à un, ils ne s'ajoutent ni
 * ne se retirent. Pour corriger une offre, on corrige son texte.
 *
 * APRÈS SUCCÈS, L'ÉCRAN MONTRE CE QUE LE MOTEUR A COMPRIS — les compétences
 * extraites, requises avant souhaitées. C'est la contrepartie du refus, et le
 * seul moyen de corriger une annonce mal rédigée. Aucun second appel : la
 * réponse de `POST /api/jobs` est déjà l'offre que le catalogue rendra.
 */

/** Pas de valeur par défaut déguisée : on choisit, on ne laisse pas choisir. */
const NON_CHOISI = ''

export function PublierOffre({
  compte,
  sessionLue,
}: {
  /** Le compte connecté, ou `null`. Vient de `GET /api/companies/me` (D-052). */
  compte: Entreprise | null
  /** Faux tant que la session n'a pas été demandée au serveur. */
  sessionLue: boolean
}) {
  const [titre, setTitre] = useState('')
  /*
    Le nom du compte PRE-REMPLIT le champ, sans le remplacer : il reste
    modifiable, parce que c'est le nom AFFICHE sur l'offre et qu'une societe
    peut publier sous une marque. Le proprietaire de l'offre, lui, ne se
    saisit pas -- il vient de la session.

    Pre-rempli A L'INITIALISATION et non dans un effet : un `setState` dans un
    effet declenche un second rendu pour une valeur qu'on connait deja (c'est
    ce qu'`oxlint` signale par `set-state-in-effect`). L'ecran est REMONTE
    quand le compte change -- `key` sur la route dans `App.tsx` --, donc cette
    initialisation suffit, et une connexion sous un autre compte n'herite pas
    d'un formulaire a moitie rempli.
  */
  const [entreprise, setEntreprise] = useState(compte?.nom ?? '')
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

  /*
    LE GARDE. Tant que la session n'est pas lue, on n'affiche NI le formulaire
    NI l'invitation a se connecter : annoncer « connectez-vous » a quelqu'un
    qui l'est deja, le temps d'un aller-retour, est une information fausse.

    Et c'est bien le SERVEUR qui garde l'ecriture : ce bloc epargne un 401
    inutile, il ne protege rien. Un garde cote navigateur se contourne en
    appelant l'API directement -- c'est pourquoi `POST /api/jobs` exige la
    session, et pourquoi un test Java verifie qu'il la refuse.
  */
  if (!sessionLue) {
    return (
      <p role="status" className="text-sm text-muted-foreground">
        Vérification de votre session…
      </p>
    )
  }

  if (compte === null) {
    return (
      <div className="space-y-8">
        <EnTetePage
          eyebrow="Espace entreprise"
          titre={
            <>
              Publier une <Surligne>opportunité</Surligne>.
            </>
          }
          introduction="Publier une offre demande un compte : il établit qui l’a publiée. La création prend quelques secondes et ne demande rien d’autre qu’une adresse et un mot de passe."
        />
        <div className="grid gap-4 rounded-2xl bg-card p-6 ring-1 ring-foreground/10 sm:max-w-xl">
          <p className="text-sm leading-relaxed">
            Vous n’êtes pas connecté·e. Les écrans destinés aux candidates — dépôt du CV,
            classement, analyse d’une offre collée — restent accessibles sans compte : seule
            l’écriture dans le catalogue en demande un.
          </p>
          <div className="flex flex-wrap gap-3">
            <Button asChild>
              <Link to="/connexion">
                <LogIn aria-hidden="true" className="size-4" />
                Se connecter
              </Link>
            </Button>
            <Button asChild variant="outline">
              <Link to="/inscription">Créer un compte</Link>
            </Button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-8">
      <EnTetePage
        eyebrow={`Espace entreprise · ${compte.nom}`}
        titre={
          <>
            Publier une <Surligne>opportunité</Surligne>.
          </>
        }
        introduction="Collez le texte de votre offre : le moteur en extrait les compétences, et l’offre rejoint le catalogue. Vous n’avez aucune compétence à saisir — le moteur les lit dans le texte."
      />

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <form
          onSubmit={envoyer}
          className="grid gap-5 rounded-2xl bg-card p-6 ring-1 ring-foreground/10"
        >
          <p className="eyebrow">01 · Votre annonce</p>

          <ChampTexte
            label="Intitulé du poste"
            obligatoire
            maxLength={300}
            value={titre}
            onChange={(e) => setTitre(e.target.value)}
            placeholder="Stage développeur back end"
          />

          <ChampTexte
            label="Entreprise"
            obligatoire
            maxLength={200}
            value={entreprise}
            onChange={(e) => setEntreprise(e.target.value)}
            aide="Aucune vérification n’est faite : l’application ne contrôle pas l’existence de l’entreprise (limite déclarée)."
          />

          <div className="grid gap-5 sm:grid-cols-2">
            <ChampSelect
              label="Type d’opportunité"
              obligatoire
              value={type}
              onChange={(e) => setType(e.target.value)}
              premiere={{ valeur: NON_CHOISI, libelle: 'Choisir…' }}
              options={TYPES_OFFRE}
              aide="Le type ne change jamais le score : il décrit l’offre."
            />

            <ChampSelect
              label="Domaine"
              obligatoire
              value={domaine}
              onChange={(e) => setDomaine(e.target.value)}
              premiere={{ valeur: NON_CHOISI, libelle: 'Choisir…' }}
              options={DOMAINES}
              /*
                D-042 : la colonne « autre » vaut 0,0 pour les sept domaines de
                formation, donc une offre classee ainsi donne S_education = 0 a
                TOUS les candidats. C'est une valeur legitime, jamais une
                commodite -- et le dire ici est plus honnete que de la cacher.
              */
              aide={
                domaine === 'autre'
                  ? '« Autre » est admis, mais le sous-score de formation vaudra 0 pour tous les candidats. À ne choisir que si aucun autre domaine ne décrit le poste.'
                  : undefined
              }
            />
          </div>

          <ChampTexte
            label="Localisation"
            maxLength={200}
            value={localisation}
            onChange={(e) => setLocalisation(e.target.value)}
            placeholder="Sousse"
            aide="Facultative, et jamais une condition : elle n’entre pas dans le score."
          />

          <ChampZoneTexte
            label="Texte de l’offre"
            obligatoire
            rows={12}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Missions, technologies, profil recherché…"
            compteur={{ longueur: description.length, maximum: LONGUEUR_MAX_OFFRE }}
            aide="Nommez les technologies : ce sont elles que le moteur reconnaît."
          />

          {/* Aucun champ d'adresse ici, et il n'y en aura pas (§28). */}
          <p className="text-xs text-muted-foreground">
            <span aria-hidden="true">*</span> champs obligatoires. L’application ne
            demande aucun lien et n’en visite aucun.
          </p>

          <div>
            <Button type="submit" size="lg" disabled={incomplet || tropLong || enCours}>
              {enCours && <Loader2 aria-hidden="true" className="size-4 animate-spin" />}
              {enCours ? 'Analyse de l’offre…' : 'Publier l’offre'}
            </Button>
          </div>
        </form>

        <div className="space-y-4">
          <CarteExplication
            ton="encre"
            titre="Ce qui se passe ensuite"
            points={[
              {
                titre: 'Lecture de votre texte',
                detail:
                  'Le moteur y reconnaît les technologies nommées et les classe en requises ou souhaitées, selon vos propres formulations.',
              },
              {
                titre: 'Au moins trois compétences',
                detail:
                  'Une offre dont rien ne s’extrait est refusée : elle recevrait le même score pour tout le monde, donc un score qui ne veut rien dire.',
              },
              {
                titre: 'Classement du catalogue',
                detail:
                  'Publiée, l’offre entre d’elle-même dans le catalogue et dans le classement de chaque CV déposé. Aucun identifiant, aucune adresse, aucun compte.',
              },
            ]}
          />

          {/*
            Region ANNONCEE : l'extraction prend un instant, et le resultat
            arrive sans qu'aucun focus ne bouge.
          */}
          <div role="status" aria-live="polite">
            {enCours && (
              <p className="text-sm text-muted-foreground">
                Le moteur lit votre texte et en extrait les compétences…
              </p>
            )}
            {publiee !== null && (
              <div className="anime-apparition rounded-2xl border border-exact bg-card p-5">
                <h2 className="flex items-center gap-2 font-display text-base font-semibold">
                  {/*
                    La meme coche que la confirmation du depot, et la meme
                    animation : elle ne se dessine qu'APRES la reponse reelle
                    du serveur -- `publiee !== null` n'existe pas avant.
                  */}
                  <span
                    aria-hidden="true"
                    className="grid size-6 shrink-0 place-items-center rounded-full bg-exact-soft text-exact"
                  >
                    <Check className="anime-coche size-4" />
                  </span>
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
                        requises.map((competence, index) => (
                          <span
                            key={competence.competenceId}
                            style={{ animationDelay: `${Math.min(index, 10) * 45}ms` }}
                            className="anime-apparition rounded-md bg-muted px-2 py-0.5 text-xs font-medium"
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
                        souhaitees.map((competence, index) => (
                          <span
                            key={competence.competenceId}
                            style={{
                              animationDelay: `${(requises.length + Math.min(index, 10)) * 45}ms`,
                            }}
                            className="anime-apparition rounded-md border border-dashed border-input px-2 py-0.5 text-xs text-muted-foreground"
                          >
                            {competence.libelle}
                          </span>
                        ))
                      )}
                    </dd>
                  </div>
                </dl>

                <p className="mt-4 text-sm">
                  <Link to="/offres" className="font-medium underline">
                    Voir l’offre dans le catalogue
                  </Link>
                </p>
              </div>
            )}
          </div>

          {/*
            Le message du serveur est rendu TEL QUEL. Un refus a moins de trois
            competences (§7.6) est le cas le plus frequent, et le moteur est
            seul a pouvoir dire pourquoi. L'explication qui suit, elle, dit quoi
            faire.
          */}
          {erreur !== null && (
            <div className="anime-apparition">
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
      </div>
    </div>
  )
}

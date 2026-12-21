import { useEffect, useRef, useState } from 'react'
import { Check, FileText, FileUp, Loader2, X } from 'lucide-react'
import { cn } from 'cn'
import { Button } from '@/components/ui/button'
import { CarteExplication } from '@/composants/CarteExplication'
import { CommentLeScoreEstCalcule } from '@/composants/CommentLeScoreEstCalcule'
import { EnTetePage } from '@/composants/EnTetePage'
import {
  EtapesTraitement,
  accord,
  type CleEtape,
  type DetailEtape,
} from '@/composants/EtapesTraitement'
import { EtatErreur } from '@/composants/EtatErreur'
import { ChampTexte } from '@/composants/champs'
import { ErreurApi } from '@/api/client'
import { MOTIF_LIBELLE, TAILLE_MAX_PDF, deposerCv } from '@/api/matchmycv'
import type { ConfigurationGelee, Cv } from '@/api/types'

/**
 * Écran « Déposer mon CV » — la première étape du parcours candidate.
 *
 * Il était à l'adresse `/` jusqu'à la refonte du 2026-12-15 : on arrivait sur
 * l'application devant une zone de dépôt de document personnel, sans qu'aucune
 * page n'ait expliqué ce qui en serait fait. L'accueil porte désormais cette
 * explication, et cet écran ne fait plus qu'une chose.
 *
 * Les contrôles faits ici (taille, extension, signature `%PDF`) sont des
 * contrôles de CONFORT : ils évitent un aller-retour inutile. Ils ne
 * remplacent pas ceux du serveur, qui restent l'autorité — §27 exige la
 * signature en plus du type MIME, et un client choisit ce qu'il envoie.
 *
 * La colonne de droite dit ce qui va se passer AVANT que cela se passe.
 *
 * ──────────────────────────────────────────────────────────────────────────
 * LA ZONE DE DÉPÔT EST UN `<label>`, ET CE N'EST PAS UN DÉTAIL.
 *
 * Cliquer n'importe où dans la zone doit ouvrir le sélecteur de fichiers. Un
 * `<div onClick>` l'aurait fait aussi — au prix d'un élément cliquable que le
 * clavier ignore, ou d'un `role="button"` et d'un gestionnaire de touches à
 * écrire à la main. Un `<label htmlFor>` l'obtient du navigateur : le clic
 * ouvre le sélecteur, et le vrai `<input type="file">` reste la commande
 * atteignable au clavier. Il est `sr-only` et non `display: none`, qui le
 * retirerait de l'ordre de tabulation ; comme un élément `sr-only` ne montre
 * aucun anneau de focus, c'est la ZONE qui le porte, par `peer-focus-visible`.
 *
 * Conséquence de forme : aucun `<button>` ne vit dans la zone. Un bouton
 * placé dans un label déclencherait le sélecteur de fichiers à chaque clic.
 * Les deux actions — retirer le fichier, lancer l'analyse — sont donc SOUS la
 * zone, ce qui est aussi le bon découpage : la zone choisit, les boutons
 * agissent.
 *
 * ──────────────────────────────────────────────────────────────────────────
 * AUCUN POURCENTAGE D'AVANCEMENT, ET C'EST UNE MESURE QUI LE DIT.
 *
 * `POST /api/cvs` est une requête unique : le serveur ne renvoie aucun état
 * d'avancement, et il n'y en a pas à renvoyer. Mesuré le 2026-12-15 sur la
 * pile réelle, dépôt complet par l'interface : **0,059 s** et **0,129 s**, et
 * **0,158 s** pour le premier dépôt suivant un redémarrage du service `ai` —
 * le modèle étant chargé au démarrage du conteneur, il n'y a pas de « premier
 * appel lent ». Afficher « 40 % » serait donc inventer une mesure, ce que
 * §0.2 interdit et ce que D-047 a déjà coûté une fois. La barre est
 * **indéterminée** : elle dit qu'un travail est en cours, pas où il en est.
 *
 * Conséquence assumée : sur cette machine, les états « envoi » et « réussi »
 * défilent vite. Ils ne sont pas décoratifs pour autant — §29 autorise jusqu'à
 * 30 s, et un PDF plus lourd, une machine plus lente ou un réseau plus long
 * les rendent visibles. L'état « réussi » est d'ailleurs tenu volontairement
 * (`delaiConfirmation`) parce qu'il porte une INFORMATION et non une
 * décoration : le nombre de compétences réellement reconnues.
 */

/** La signature d'un PDF, lue sur les quatre premiers octets. */
async function estUnPdf(fichier: File): Promise<boolean> {
  const debut = new Uint8Array(await fichier.slice(0, 4).arrayBuffer())
  return (
    debut.length === 4 &&
    debut[0] === 0x25 && // %
    debut[1] === 0x50 && // P
    debut[2] === 0x44 && // D
    debut[3] === 0x46 //// F
  )
}

/** La taille du fichier, en français. Jamais au-delà du dixième : §27 plafonne
 *  à 5 Mo, donc trois chiffres significatifs suffisent toujours. */
function tailleLisible(octets: number): string {
  const ko = octets / 1024
  const valeur = ko < 1024 ? ko : ko / 1024
  const unite = ko < 1024 ? 'Ko' : 'Mo'
  return `${valeur.toFixed(1).replace('.', ',')} ${unite}`
}

type Etat =
  | { phase: 'attente' }
  | { phase: 'envoi' }
  | { phase: 'reussi'; cv: Cv }
  | { phase: 'erreur'; erreur: unknown }

export function DepotCv({
  configuration,
  onDepose,
  /**
   * Durée pendant laquelle la confirmation reste à l'écran avant de passer à
   * « Mon CV », en millisecondes. Paramétrable pour la même raison que le
   * compteur de l'illustration : un test ne peut pas attendre une seconde par
   * assertion, et un test qui dépend d'une horloge réelle devient instable.
   */
  delaiConfirmation = 900,
}: {
  configuration: ConfigurationGelee | null
  onDepose: (cv: Cv) => void
  delaiConfirmation?: number
}) {
  const [libelle, setLibelle] = useState('CV-01')
  const [fichier, setFichier] = useState<File | null>(null)
  const [survol, setSurvol] = useState(false)
  const [etat, setEtat] = useState<Etat>({ phase: 'attente' })
  const champFichier = useRef<HTMLInputElement>(null)

  const libelleValide = MOTIF_LIBELLE.test(libelle)
  const enCours = etat.phase === 'envoi'
  const reussi = etat.phase === 'reussi'
  const verrouille = enCours || reussi

  /*
    LA NAVIGATION EST UN EFFET DE L'ÉTAT, et non un `setTimeout` posé dans le
    gestionnaire d'envoi. La différence compte : si l'écran est démonté
    pendant la confirmation — la barre de navigation reste cliquable —, le
    nettoyage annule le minuteur. Appeler `onDepose` sur un composant démonté
    ferait naviguer quelqu'un qui est déjà parti ailleurs.
  */
  useEffect(() => {
    if (etat.phase !== 'reussi') return
    const minuteur = setTimeout(() => onDepose(etat.cv), delaiConfirmation)
    return () => clearTimeout(minuteur)
  }, [etat, onDepose, delaiConfirmation])

  async function choisir(candidat: File | undefined) {
    if (!candidat) return
    if (candidat.size === 0) {
      return refuser(400, 'Ce fichier est vide.')
    }
    if (candidat.size > TAILLE_MAX_PDF) {
      return refuser(413, 'Ce fichier dépasse la taille maximale de 5 Mo.')
    }
    if (!(await estUnPdf(candidat))) {
      return refuser(415, "Ce fichier n'est pas un PDF.")
    }
    setFichier(candidat)
    setEtat({ phase: 'attente' })
  }

  function refuser(statut: number, message: string) {
    setFichier(null)
    setEtat({ phase: 'erreur', erreur: new ErreurApi(statut, message) })
  }

  function retirer() {
    setFichier(null)
    setEtat({ phase: 'attente' })
    // Sans cette ligne, redéposer DEUX FOIS DE SUITE le même fichier ne
    // déclenche aucun `change` : la valeur du champ n'aurait pas bougé.
    if (champFichier.current) champFichier.current.value = ''
  }

  async function envoyer() {
    if (!fichier || !libelleValide) return
    setEtat({ phase: 'envoi' })
    try {
      setEtat({ phase: 'reussi', cv: await deposerCv(fichier, libelle) })
    } catch (erreur) {
      setEtat({ phase: 'erreur', erreur })
    }
  }

  /*
    LES CINQ ÉTAPES, DÉRIVÉES DE LA RÉPONSE ET DE RIEN D'AUTRE.

    `POST /api/cvs` couvre les trois premières et ne dit pas laquelle tourne :
    elles passent donc « en cours » ensemble, puis « terminées » ensemble, avec
    les nombres LUS dans la réponse. Les deux dernières appartiennent à
    `POST /api/matches`, qui n'a pas encore été appelé : elles restent en
    attente, et aucune coche ne les précède.
  */
  const etapes: Record<CleEtape, DetailEtape> = {
    lecture: {
      etat: enCours ? 'en-cours' : reussi ? 'fait' : 'attente',
      confirmation: reussi ? 'Texte extrait du PDF.' : undefined,
    },
    competences: {
      etat: enCours ? 'en-cours' : reussi ? 'fait' : 'attente',
      confirmation: reussi ? `${accord(nombreDeCompetences(etat), 'compétence reconnue', 'compétences reconnues')}.` : undefined,
    },
    sections: {
      etat: enCours ? 'en-cours' : reussi ? 'fait' : 'attente',
      confirmation: reussi ? resumeDesSections(etat) : undefined,
    },
    similarites: { etat: 'attente' },
    classement: { etat: 'attente' },
  }

  return (
    <div className="space-y-8">
      <EnTetePage
        eyebrow="Parcours candidate · étape 1"
        titre="Déposer mon CV"
        introduction="Un PDF textuel, en français ou en anglais. Le moteur en extrait les compétences, les projets et la formation, puis vous montre ce qu’il a compris avant de le comparer à la moindre offre."
      />

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="space-y-5">
          <div
            onDragOver={(evenement) => {
              evenement.preventDefault()
              if (!verrouille) setSurvol(true)
            }}
            onDragLeave={(evenement) => {
              /*
                `dragleave` se déclenche AUSSI en passant d'un enfant à un
                autre à l'intérieur de la zone. Sans ce test, le fond jaune
                clignoterait pendant tout le survol.
              */
              if (!evenement.currentTarget.contains(evenement.relatedTarget as Node)) {
                setSurvol(false)
              }
            }}
            onDrop={(evenement) => {
              evenement.preventDefault()
              setSurvol(false)
              if (!verrouille) void choisir(evenement.dataTransfer.files[0])
            }}
          >
            {/*
              Le champ précède la zone : `peer-*` ne porte que vers l'avant,
              donc l'anneau de focus de la zone en dépend.
            */}
            <input
              ref={champFichier}
              type="file"
              accept="application/pdf,.pdf"
              className="peer sr-only"
              id="champ-cv"
              disabled={verrouille}
              onChange={(evenement) => void choisir(evenement.target.files?.[0])}
            />

            <label
              htmlFor="champ-cv"
              className={cn(
                'group flex cursor-pointer flex-col items-center gap-4 rounded-2xl border-2 border-dashed border-input bg-card px-6 py-12 text-center transition-colors duration-200',
                'hover:border-ring hover:bg-accent/15',
                'peer-focus-visible:ring-ring peer-focus-visible:ring-2 peer-focus-visible:ring-offset-2',
                survol && 'border-ring bg-accent/30',
                verrouille && 'pointer-events-none border-ring',
              )}
            >
              <span
                className={cn(
                  'flex size-14 shrink-0 items-center justify-center rounded-2xl transition-transform duration-200',
                  'group-hover:-translate-y-1 group-hover:rotate-3',
                  survol && '-translate-y-1 scale-105',
                  reussi
                    ? 'bg-exact-soft text-exact'
                    : 'bg-accent text-accent-foreground',
                )}
              >
                {reussi ? (
                  <Check aria-hidden="true" className="anime-coche size-7" />
                ) : enCours ? (
                  <Loader2 aria-hidden="true" className="size-6 animate-spin" />
                ) : fichier ? (
                  <FileText aria-hidden="true" className="size-6" />
                ) : (
                  <FileUp aria-hidden="true" className="size-6" />
                )}
              </span>

              <div className="w-full max-w-sm">
                <p className="font-display text-lg font-semibold text-balance">
                  {reussi
                    ? 'CV analysé'
                    : enCours
                      ? 'Analyse en cours'
                      : survol
                        ? 'Déposez votre fichier ici'
                        : fichier
                          ? fichier.name
                          : 'Glissez votre CV ici'}
                </p>

                {/* Le format et la taille, dès qu'un fichier est choisi. */}
                <p className="mt-1 text-sm text-muted-foreground">
                  {fichier && !reussi
                    ? `PDF · ${tailleLisible(fichier.size)}${
                        enCours ? '' : ' · cliquez pour changer de fichier'
                      }`
                    : reussi
                      ? 'Vous allez voir ce que le moteur a compris.'
                      : 'PDF · 5 Mo maximum · une ou deux colonnes'}
                </p>

                {/*
                  LA BARRE INDÉTERMINÉE. Pas de `role="progressbar"` : ce rôle
                  attend une valeur, et il n'y en a aucune à donner. L'attente
                  est annoncée par la région `role="status"` plus bas, qui dit
                  ce qui se passe au lieu de prétendre dire où on en est.
                */}
                {enCours && (
                  <span
                    aria-hidden="true"
                    className="mt-4 block h-1.5 overflow-hidden rounded-full bg-muted"
                  >
                    <span className="anime-indetermine block h-full rounded-full bg-primary" />
                  </span>
                )}
              </div>
            </label>
          </div>

          {/* Les deux actions, HORS du label : un bouton à l'intérieur
              rouvrirait le sélecteur de fichiers à chaque clic. */}
          <div className="flex flex-wrap items-center gap-3">
            <Button
              type="button"
              disabled={!fichier || !libelleValide || verrouille}
              onClick={() => void envoyer()}
            >
              {enCours ? (
                <>
                  <Loader2 aria-hidden="true" className="animate-spin" />
                  Analyse en cours…
                </>
              ) : (
                'Analyser mon CV'
              )}
            </Button>
            {fichier && !verrouille && (
              <Button type="button" variant="ghost" onClick={retirer}>
                <X aria-hidden="true" />
                Retirer le fichier
              </Button>
            )}
          </div>

          <div className="rounded-2xl bg-card p-5 ring-1 ring-foreground/10">
            <ChampTexte
              label="Libellé du CV"
              value={libelle}
              disabled={verrouille}
              aria-invalid={!libelleValide || undefined}
              onChange={(evenement) => setLibelle(evenement.target.value)}
              className="max-w-sm"
              aide="Lettres, chiffres, tirets. Pas de nom ni prénom : le libellé reste anonyme, et le serveur applique le même motif (§27)."
            />
          </div>

          {/*
            L'attente est reelle : extraction du PDF puis encodage par le
            modele. Le texte nomme les deux etapes sans pretendre savoir ou en
            est le serveur -- et SANS annoncer de duree : la mesure du
            2026-12-15 donne moins de deux dixiemes de seconde sur cette
            machine, donc « cela prend quelques secondes » etait faux ici.
          */}
          {(enCours || reussi) && (
            <p
              role="status"
              aria-live="polite"
              className="rounded-xl bg-accent/30 px-4 py-3 text-sm"
            >
              {enCours
                ? 'Extraction du texte, puis reconnaissance des compétences.'
                : `Analyse terminée : ${nombreDeCompetences(etat)} compétence${
                    nombreDeCompetences(etat) === 1 ? '' : 's'
                  } reconnue${nombreDeCompetences(etat) === 1 ? '' : 's'}.`}
            </p>
          )}

          {(enCours || reussi) && (
            <EtapesTraitement
              etats={etapes}
              note="Les trois premières étapes se font en un seul appel : le serveur ne dit pas laquelle est en cours, et les nombres affichés sont ceux de sa réponse. Les deux dernières appartiennent au classement, qui n’a pas encore été demandé."
            />
          )}

          {etat.phase === 'erreur' && <EtatErreur erreur={etat.erreur} />}
        </div>

        <aside className="space-y-4">
          <CarteExplication
            ton="encre"
            titre="En toute transparence"
            points={[
              {
                titre: 'Lecture du document',
                detail:
                  'Le texte du PDF est lu, découpé en sections, et les compétences sont reconnues à partir d’un dictionnaire figé.',
              },
              {
                titre: 'Comparaison avec les offres',
                detail:
                  'Le score combine compétences, projets, formation et profil global. Chaque part est affichée séparément.',
              },
              {
                titre: 'Vous gardez la main',
                detail:
                  'Votre CV n’est envoyé à aucun service externe et aucune candidature n’est transmise. Le score vous informe, il ne décide pas.',
              },
            ]}
          />
          <CommentLeScoreEstCalcule configuration={configuration} />
        </aside>
      </div>
    </div>
  )
}

/** Ce que la segmentation a trouvé, et les réserves qu'elle a émises. Les
 *  avertissements viennent du moteur (§31 : 6 CV de test sur 12 en portent) ;
 *  les taire ferait passer un découpage douteux pour un découpage sûr. */
function resumeDesSections(etat: Etat): string | undefined {
  if (etat.phase !== 'reussi') return undefined
  const { projects, education, warnings } = etat.cv
  const parties = [
    accord(projects?.length ?? 0, 'projet', 'projets'),
    accord(education?.length ?? 0, 'formation', 'formations'),
  ]
  const reserve = (warnings?.length ?? 0) > 0 ? ' · section incertaine signalée' : ''
  return `${parties.join(', ')}.${reserve}`
}

/** Le nombre de compétences RÉELLEMENT reconnues, lu dans la réponse. Aucune
 *  valeur par défaut plausible : zéro compétence est un résultat possible. */
function nombreDeCompetences(etat: Etat): number {
  return etat.phase === 'reussi' ? (etat.cv.skills ?? []).length : 0
}

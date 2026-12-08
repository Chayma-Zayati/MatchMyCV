import { useRef, useState } from 'react'
import { FileUp, Loader2 } from 'lucide-react'
import { cn } from 'cn'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { CommentLeScoreEstCalcule } from '@/composants/CommentLeScoreEstCalcule'
import { EtatErreur } from '@/composants/EtatErreur'
import { ErreurApi } from '@/api/client'
import { MOTIF_LIBELLE, TAILLE_MAX_PDF, deposerCv } from '@/api/matchmycv'
import type { ConfigurationGelee, Cv } from '@/api/types'

/**
 * Écran 1 — dépôt du CV.
 *
 * Les contrôles faits ici (taille, extension, signature `%PDF`) sont des
 * contrôles de CONFORT : ils évitent un aller-retour inutile. Ils ne
 * remplacent pas ceux du serveur, qui restent l'autorité — §27 exige la
 * signature en plus du type MIME, et un client choisit ce qu'il envoie.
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

type Etat =
  | { phase: 'attente' }
  | { phase: 'envoi' }
  | { phase: 'erreur'; erreur: unknown }

export function DepotCv({
  configuration,
  onDepose,
}: {
  configuration: ConfigurationGelee | null
  onDepose: (cv: Cv) => void
}) {
  const [libelle, setLibelle] = useState('CV-01')
  const [fichier, setFichier] = useState<File | null>(null)
  const [survol, setSurvol] = useState(false)
  const [etat, setEtat] = useState<Etat>({ phase: 'attente' })
  const champFichier = useRef<HTMLInputElement>(null)

  const libelleValide = MOTIF_LIBELLE.test(libelle)
  const enCours = etat.phase === 'envoi'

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

  async function envoyer() {
    if (!fichier || !libelleValide) return
    setEtat({ phase: 'envoi' })
    try {
      onDepose(await deposerCv(fichier, libelle))
    } catch (erreur) {
      setEtat({ phase: 'erreur', erreur })
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div className="space-y-6">
        <header>
          <p className="text-sm text-muted-foreground">MatchMyCV / Déposer un CV</p>
          <h1 className="text-xl font-semibold">Espace candidate</h1>
        </header>

        <Card className="overflow-hidden">
          <CardContent className="space-y-3 pt-6">
            <p className="inline-flex rounded-full border px-3 py-1 text-xs font-medium text-primary">
              Stages et emplois tech
            </p>
            <h2 className="text-3xl font-bold tracking-tight">
              Votre CV, lu et expliqué.
              <span className="block text-primary">Chaque score a sa preuve.</span>
            </h2>
            <p className="max-w-xl text-muted-foreground">
              MatchMyCV repère vos compétences, classe toutes les offres du catalogue et
              montre, compétence par compétence, ce qui correspond et ce qui manque.
            </p>
          </CardContent>
        </Card>

        <Card
          className={cn(
            'border-2 border-dashed transition-colors',
            survol && 'border-primary bg-accent/40',
          )}
          onDragOver={(evenement) => {
            evenement.preventDefault()
            setSurvol(true)
          }}
          onDragLeave={() => setSurvol(false)}
          onDrop={(evenement) => {
            evenement.preventDefault()
            setSurvol(false)
            void choisir(evenement.dataTransfer.files[0])
          }}
        >
          <CardContent className="flex flex-col items-center gap-4 py-12 text-center">
            <span className="flex size-14 items-center justify-center rounded-xl bg-accent text-primary">
              <FileUp aria-hidden="true" className="size-6" />
            </span>

            <div>
              <p className="font-semibold">
                {fichier ? fichier.name : 'Glissez votre CV ici'}
              </p>
              <p className="text-sm text-muted-foreground">
                PDF · 5 Mo maximum · une ou deux colonnes
              </p>
            </div>

            {/*
              Le glisser-deposer n'est PAS accessible au clavier : il lui faut
              un vrai champ fichier derriere un bouton. Le champ est masque
              visuellement, jamais par `display: none`, qui le retirerait de
              l'ordre de tabulation.
            */}
            <input
              ref={champFichier}
              type="file"
              accept="application/pdf,.pdf"
              className="sr-only"
              id="champ-cv"
              disabled={enCours}
              onChange={(evenement) => void choisir(evenement.target.files?.[0])}
            />

            <div className="flex flex-wrap items-center justify-center gap-3">
              <Button
                type="button"
                disabled={enCours}
                onClick={() => champFichier.current?.click()}
              >
                Choisir un fichier
              </Button>
              <Button
                type="button"
                variant="outline"
                disabled={!fichier || !libelleValide || enCours}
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
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-wrap items-center gap-4 pt-6">
            <label htmlFor="champ-libelle" className="text-sm font-medium">
              Libellé du CV
            </label>
            <input
              id="champ-libelle"
              value={libelle}
              disabled={enCours}
              aria-invalid={!libelleValide || undefined}
              aria-describedby="aide-libelle"
              onChange={(evenement) => setLibelle(evenement.target.value)}
              // `border-input` et non `border` : c'est un champ, donc sa bordure
              // est le seul indice visuel qui dit où écrire (WCAG 1.4.11, 3:1).
              // Voir la mesure dans `src/index.css`.
              className="h-10 w-40 rounded-lg border border-input bg-background px-3 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none aria-invalid:border-destructive"
            />
            <p id="aide-libelle" className="max-w-xs text-xs text-muted-foreground">
              Lettres, chiffres, tirets. Pas de nom ni prénom : le libellé reste anonyme.
            </p>
          </CardContent>
        </Card>

        {/*
          L'attente est reelle : extraction du PDF puis encodage par le modele.
          Le critere de la section 29 est « moins de 30 s », donc plusieurs
          secondes sont normales et une interface muette ferait croire a une
          panne. Le texte nomme les deux etapes sans pretendre savoir ou en est
          le serveur -- une barre de progression inventee serait une mesure
          fausse.
        */}
        {enCours && (
          <p role="status" aria-live="polite" className="text-sm text-muted-foreground">
            Extraction du texte, puis reconnaissance des compétences. Cela prend quelques
            secondes.
          </p>
        )}

        {etat.phase === 'erreur' && <EtatErreur erreur={etat.erreur} />}
      </div>

      <aside className="space-y-4">
        <CommentLeScoreEstCalcule configuration={configuration} />
      </aside>
    </div>
  )
}

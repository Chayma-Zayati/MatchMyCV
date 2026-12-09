import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Textarea } from '@/components/ui/textarea'
import { BarresSousScores } from '@/composants/BarresSousScores'
import { CompetenceExpliquee } from '@/composants/CompetenceExpliquee'
import { EtatErreur } from '@/composants/EtatErreur'
import { DOMAINES, LONGUEUR_MAX_OFFRE, analyser } from '@/api/matchmycv'
import type { Cv, Match } from '@/api/types'

/**
 * Écran 4 — « J'ai trouvé une offre ailleurs » (§17.1, parcours 3).
 *
 * TROIS RÈGLES, et aucune n'est cosmétique.
 *
 * 1. **Rien n'est enregistré** (§17.1). Ce n'est pas une promesse de
 *    l'interface : `AnalyseService` ne reçoit aucun dépôt d'écriture, donc
 *    c'est structurel côté serveur. La phrase à l'écran décrit ce qui est, elle
 *    ne l'assure pas.
 * 2. **Le domaine est FACULTATIF** (D-043), et son absence n'est pas un zéro.
 *    Sans domaine, `S_education` vaut 0, mais ce 0 n'est pas une mesure :
 *    l'interface écrit « non évaluable : domaine non précisé ». Confondre une
 *    absence d'information avec une mesure ferait passer ce cas et le vrai zéro
 *    du domaine `autre` (D-042) pour la même chose.
 * 3. **Aucune URL** (§28, hors périmètre M1). Il n'y a pas de champ d'adresse
 *    ici, et il n'y en aura pas : l'application ne visite jamais une page.
 *    C'est le texte de l'offre qu'on colle.
 *
 * Le domaine se choisit dans une **liste déroulante native**, et non dans le
 * composant `Select` de shadcn : un `<select>` est navigable au clavier et
 * annoncé par un lecteur d'écran sans qu'on ait rien à écrire, et il reste
 * pilotable dans les tests. Pour un champ à douze valeurs fixes, la version
 * stylée n'apporte rien et ajoute deux comportements à vérifier.
 */

interface Proprietes {
  cv: Cv | null
}

/** Valeur du choix « je ne sais pas » : surtout pas `autre`, qui est un domaine. */
const NON_PRECISE = ''

export function AnalyseOffre({ cv }: Proprietes) {
  const [texte, setTexte] = useState('')
  const [domaine, setDomaine] = useState<string>(NON_PRECISE)
  const [resultat, setResultat] = useState<Match | null>(null)
  const [erreur, setErreur] = useState<unknown>(null)
  const [enCours, setEnCours] = useState(false)

  if (cv === null) return <Navigate to="/" replace />

  // Capture apres la garde : TypeScript ne restreint pas un parametre a
  // l'interieur d'une fonction imbriquee, et `cv!` masquerait la raison.
  const cvId = cv.id

  const trop_long = texte.length > LONGUEUR_MAX_OFFRE
  const vide = texte.trim().length === 0

  function envoyer(evenement: React.FormEvent) {
    evenement.preventDefault()
    if (vide || trop_long || enCours) return
    setEnCours(true)
    setErreur(null)
    setResultat(null)
    analyser(cvId, texte, domaine === NON_PRECISE ? undefined : domaine)
      .then(setResultat)
      .catch(setErreur)
      .finally(() => setEnCours(false))
  }

  const requises = resultat?.competences.filter((c) => c.poids === 2) ?? []
  const souhaitees = resultat?.competences.filter((c) => c.poids !== 2) ?? []

  return (
    <section className="max-w-3xl">
      <h1 className="text-2xl font-semibold">Analyser une offre</h1>
      <p className="mt-1 text-sm text-muted-foreground">
        Collez le texte d'une offre trouvée ailleurs. <strong>Rien n'est enregistré</strong> :
        ni l'offre, ni le résultat. Il n'y a pas de champ d'adresse — l'application ne
        visite jamais une page web.
      </p>

      <form onSubmit={envoyer} className="mt-6 space-y-4">
        <div>
          <label htmlFor="texte-offre" className="block text-sm font-medium">
            Texte de l'offre
          </label>
          <Textarea
            id="texte-offre"
            value={texte}
            onChange={(evenement) => setTexte(evenement.target.value)}
            rows={12}
            className="mt-1 font-mono text-sm"
            placeholder="Intitulé du poste, puis la description complète…"
            aria-describedby="compteur-offre"
          />
          <p
            id="compteur-offre"
            className={
              'mt-1 text-xs ' + (trop_long ? 'font-medium text-destructive' : 'text-muted-foreground')
            }
          >
            {texte.length.toLocaleString('fr-FR')} / {LONGUEUR_MAX_OFFRE.toLocaleString('fr-FR')}{' '}
            caractères
            {trop_long && ' — au-delà, le serveur refuse la demande.'}
          </p>
        </div>

        <div>
          <label htmlFor="domaine-offre" className="block text-sm font-medium">
            Domaine de l'offre <span className="font-normal text-muted-foreground">(facultatif)</span>
          </label>
          <select
            id="domaine-offre"
            value={domaine}
            onChange={(evenement) => setDomaine(evenement.target.value)}
            className="mt-1 h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm shadow-xs focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:outline-none"
            aria-describedby="aide-domaine"
          >
            <option value={NON_PRECISE}>Non précisé</option>
            {DOMAINES.map(({ valeur, libelle }) => (
              <option key={valeur} value={valeur}>
                {libelle}
              </option>
            ))}
          </select>
          <p id="aide-domaine" className="mt-1 text-xs text-muted-foreground">
            Avec le domaine, le score est <strong>exactement</strong> celui qu'on obtiendrait
            si l'offre était au catalogue. Sans lui, le sous-score Formation n'est pas
            évaluable — il n'est pas compté comme un zéro.
          </p>
        </div>

        <Button type="submit" disabled={vide || trop_long || enCours}>
          {enCours ? 'Analyse en cours…' : 'Analyser cette offre'}
        </Button>
      </form>

      {/*
        Le résultat s'insère plus bas dans la page, sans déplacer le focus — le
        bouton reste sous les doigts. Une personne qui utilise un lecteur d'écran
        n'entendrait donc rien du tout. Cette région annonce la transition, et
        elle le fait en une phrase : le détail reste à lire dans la carte, et
        faire relire les quatre sous-scores par une région `live` serait pénible.
        Visuellement masquée (`sr-only`) parce que le résultat est déjà visible.
      */}
      <p role="status" aria-live="polite" className="sr-only">
        {enCours
          ? 'Analyse en cours.'
          : resultat
            ? `Analyse terminée : ${resultat.pourcentage} % de correspondance. Le détail suit.`
            : ''}
      </p>

      {erreur !== null && (
        <div className="mt-6">
          <EtatErreur erreur={erreur} />
        </div>
      )}

      {resultat && (
        <Card className="mt-8">
          <CardContent className="space-y-6 pt-6">
            <div>
              <h2 className="text-sm font-semibold">Score de correspondance</h2>
              {/*
                Un pourcentage, et le dire pour ce qu'il est. Le score SERT A
                CLASSER des offres pour un CV : ce n'est ni une probabilite
                d'embauche ni une note sur 100. Et aucune offre n'est comparee
                ici, puisqu'il n'y en a qu'une.
              */}
              <p className="mt-1 text-3xl font-semibold tabular-nums">
                {resultat.pourcentage} %
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                Ce score mesure l'adéquation de votre profil au contenu de l'offre. Il ne
                dit rien de vos chances d'être retenue, et vous restez seule juge de
                l'opportunité de postuler.
              </p>
            </div>

            <div>
              <h3 className="text-sm font-semibold">Les quatre sous-scores</h3>
              <div className="mt-2">
                <BarresSousScores
                  sousScores={resultat.sousScores}
                  educationEvaluable={resultat.educationEvaluable}
                  nommerPlafond
                />
              </div>
            </div>

            {resultat.avertissements.length > 0 && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                <h3 className="text-sm font-semibold text-amber-900">
                  Ce que le moteur signale
                </h3>
                <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-amber-900">
                  {resultat.avertissements.map((avertissement, index) => (
                    <li key={index}>{avertissement}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* Requises AVANT souhaitees (section 13), comme dans le panneau. */}
            <div>
              <h3 className="text-sm font-semibold">
                Compétences requises ({requises.length})
              </h3>
              <ul className="mt-1">
                {requises.map((competence) => (
                  <CompetenceExpliquee
                    key={competence.competenceOffre}
                    resultat={competence}
                  />
                ))}
              </ul>
            </div>

            {souhaitees.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold">
                  Compétences souhaitées ({souhaitees.length})
                </h3>
                <ul className="mt-1">
                  {souhaitees.map((competence) => (
                    <CompetenceExpliquee
                      key={competence.competenceOffre}
                      resultat={competence}
                    />
                  ))}
                </ul>
              </div>
            )}

            <p className="border-t pt-3 text-xs text-muted-foreground">
              Configuration <span className="font-medium">{resultat.versionConfiguration}</span>.
              Cette analyse n'a créé aucune ligne en base.
            </p>
          </CardContent>
        </Card>
      )}
    </section>
  )
}

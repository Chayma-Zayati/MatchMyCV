import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { BarresSousScores } from '@/composants/BarresSousScores'
import { CompetenceExpliquee } from '@/composants/CompetenceExpliquee'
import { grouperParPoids } from '@/composants/etiquettes'
import { useCompteur } from '@/composants/useCompteur'
import { EnTetePage } from '@/composants/EnTetePage'
import {
  EtapesTraitement,
  accord,
  type CleEtape,
  type DetailEtape,
} from '@/composants/EtapesTraitement'
import { EtatErreur } from '@/composants/EtatErreur'
import { ChampSelect, ChampZoneTexte } from '@/composants/champs'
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

  /*
    APPELÉ AVANT LA SORTIE ANTICIPÉE, et ce n'est pas un détail de style : un
    hook placé après `if (cv === null) return` ne serait pas appelé dans le
    même ordre à tous les rendus. `?? 0` ne sert qu'à cela — la valeur n'est
    affichée que lorsqu'un résultat existe.
  */
  const pourcentage = useCompteur(resultat?.pourcentage ?? 0, 900)

  if (cv === null) return <Navigate to="/depot" replace />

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

  /*
    MÊME DÉCOUPAGE QUE LE CLASSEMENT, pour la même raison. Les trois premières
    étapes portent sur LE CV, déjà déposé : leur état vient de la réponse de
    `POST /api/cvs`, qui est en main. Les deux dernières sont celles de
    `POST /api/analyses` — qui extrait aussi les compétences du texte collé,
    et ne le dit qu'à la fin.
  */
  const etapes: Record<CleEtape, DetailEtape> = {
    lecture: { etat: 'fait', confirmation: `CV ${cv.label} déposé.` },
    competences: {
      etat: 'fait',
      confirmation: `${accord(cv.skills?.length ?? 0, 'compétence reconnue', 'compétences reconnues')} dans votre CV.`,
    },
    sections: {
      etat: 'fait',
      confirmation: `${accord(cv.projects?.length ?? 0, 'projet', 'projets')}, ${accord(cv.education?.length ?? 0, 'formation', 'formations')}.`,
    },
    similarites: {
      etat: enCours ? 'en-cours' : resultat ? 'fait' : 'attente',
      confirmation: resultat
        ? `${accord(resultat.competences.length, 'compétence comparée', 'compétences comparées')}.`
        : undefined,
    },
    classement: {
      etat: enCours ? 'en-cours' : resultat ? 'fait' : 'attente',
      // Une seule offre : il n'y a rien a classer, et le dire vaut mieux que
      // laisser croire a un rang qui n'existe pas.
      confirmation: resultat ? 'Une seule offre : aucun rang à établir.' : undefined,
    },
  }

  const { requises, souhaitees } = grouperParPoids(resultat?.competences ?? [])


  return (
    <div className="space-y-8">
      <EnTetePage
        eyebrow="Outil libre · comparateur"
        titre="Analyser une offre"
        introduction={
          <>
            Collez le texte d'une offre trouvée ailleurs.{' '}
            <strong className="text-foreground">Rien n'est enregistré</strong> : ni
            l'offre, ni le résultat. Il n'y a pas de champ d'adresse — l'application
            ne visite jamais une page web.
          </>
        }
      />

      {/*
        DEUX COLONNES : l'annonce a gauche, ce que le moteur en fait a droite.
        La disposition vient de la seconde maquette, et elle sert le propos --
        on lit le texte colle et son analyse cote a cote, au lieu de faire
        defiler l'un pour voir l'autre. Sous `lg`, l'un sous l'autre.
      */}
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <form
          onSubmit={envoyer}
          className="space-y-4 rounded-2xl bg-card p-6 ring-1 ring-foreground/10"
        >
          <p className="eyebrow">01 · Annonce à comparer</p>

          <ChampZoneTexte
            label="Texte de l'offre"
            value={texte}
            onChange={(evenement) => setTexte(evenement.target.value)}
            rows={14}
            className="[&_textarea]:min-h-64"
            placeholder="Intitulé du poste, puis la description complète…"
            compteur={{ longueur: texte.length, maximum: LONGUEUR_MAX_OFFRE }}
          />

          <ChampSelect
            label="Domaine de l'offre (facultatif)"
            value={domaine}
            onChange={(evenement) => setDomaine(evenement.target.value)}
            premiere={{ valeur: NON_PRECISE, libelle: 'Non précisé' }}
            options={DOMAINES}
            aide={
              <>
                Avec le domaine, le score est <strong>exactement</strong> celui qu'on
                obtiendrait si l'offre était au catalogue. Sans lui, le sous-score
                Formation n'est pas évaluable — il n'est pas compté comme un zéro.
              </>
            }
          />

          <Button type="submit" disabled={vide || trop_long || enCours}>
            {enCours ? 'Analyse en cours…' : 'Analyser cette offre'}
          </Button>
        </form>

        <div className="space-y-4">
          <p className="eyebrow">02 · Compatibilité avec votre CV</p>

          {/*
            Le résultat s'insère sans déplacer le focus — le bouton reste sous
            les doigts. Une personne qui utilise un lecteur d'écran n'entendrait
            donc rien du tout. Cette région annonce la transition, et elle le
            fait en une phrase : faire relire les quatre sous-scores par une
            région `live` serait pénible.
          */}
          <p role="status" aria-live="polite" className="sr-only">
            {enCours
              ? 'Analyse en cours.'
              : resultat
                ? `Analyse terminée : ${resultat.pourcentage} % de correspondance. Le détail suit.`
                : ''}
          </p>

          {erreur !== null && <EtatErreur erreur={erreur} />}

          {erreur === null && !resultat && enCours && (
            <EtapesTraitement
              etats={etapes}
              note="L’extraction du texte collé, le calcul et la comparaison se font en un seul appel : aucun avancement intermédiaire n’est transmis."
            />
          )}

          {erreur === null && !resultat && !enCours && (
            <p className="rounded-2xl border border-dashed border-input px-5 py-10 text-center text-sm text-muted-foreground">
              Le résultat apparaîtra ici, compétence par compétence.
            </p>
          )}

          {resultat && (
            <div className="space-y-6 rounded-2xl bg-card p-6 ring-1 ring-foreground/10">
              <div>
                <h2 className="text-sm font-semibold">Score de correspondance</h2>
                {/*
                  Un pourcentage, et le dire pour ce qu'il est. Le score SERT A
                  CLASSER des offres pour un CV : ce n'est ni une probabilite
                  d'embauche ni une note sur 100. Et aucune offre n'est comparee
                  ici, puisqu'il n'y en a qu'une.
                */}
                <p className="mt-1 font-display text-5xl font-bold tabular-nums">
                  {pourcentage}
                  <span className="text-2xl text-muted-foreground"> %</span>
                </p>
                <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                  Ce score mesure l'adéquation de votre profil au contenu de l'offre. Il
                  ne dit rien de vos chances d'être retenue, et vous restez seule juge de
                  l'opportunité de postuler.
                </p>
              </div>

              <div>
                <h3 className="text-sm font-semibold">Les quatre sous-scores</h3>
                <div className="mt-3">
                  <BarresSousScores
                    sousScores={resultat.sousScores}
                    educationEvaluable={resultat.educationEvaluable}
                    nommerPlafond
                  />
                </div>
              </div>

              {resultat.avertissements.length > 0 && (
                <div className="rounded-xl border border-semantic/40 bg-semantic-soft p-4">
                  <h3 className="text-sm font-semibold text-semantic">
                    Ce que le moteur signale
                  </h3>
                  <ul className="mt-1 list-disc space-y-1 pl-5 text-xs">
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
                  {requises.map((competence, index) => (
                    <CompetenceExpliquee
                      key={competence.competenceOffre}
                      resultat={competence}
                      index={index}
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
                    {souhaitees.map((competence, index) => (
                      <CompetenceExpliquee
                        key={competence.competenceOffre}
                        resultat={competence}
                        index={index}
                      />
                    ))}
                  </ul>
                </div>
              )}

              <p className="border-t pt-3 text-xs text-muted-foreground">
                Configuration{' '}
                <span className="font-medium">{resultat.versionConfiguration}</span>.
                Cette analyse n'a créé aucune ligne en base.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

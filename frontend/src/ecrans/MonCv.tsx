import { AlertTriangle } from 'lucide-react'
import { Link, Navigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { BadgeSectionIncertaine } from '@/composants/BadgeSectionIncertaine'
import { EnTetePage } from '@/composants/EnTetePage'
import type { CompetenceCv, Cv, Preuve } from '@/api/types'

/**
 * « Mon CV » — ce que l'extraction a compris, SANS AUCUNE OFFRE.
 *
 * §18 : « Plus une vue "Mon CV" : ce que l'extraction a compris, sans aucune
 * offre. » L'absence d'offre est la propriété de cet écran, pas un manque :
 * c'est le seul endroit où l'on voit le CV tel que le moteur l'a lu, sans
 * qu'aucun score ne vienne colorer la lecture. Un terme mal extrait se repère
 * ici, pas dans un classement.
 *
 * **LE BADGE PAR COMPÉTENCE EST COMPLET ICI, et seulement ici.** `GET /api/cvs/{id}`
 * rend les preuves STRUCTURÉES, chacune avec sa section et son `sectionReliable`
 * (D-028). Sur le trajet du matching, le moteur gelé aplatit les preuves en
 * chaînes de caractères : l'enveloppe y reconduit la réserve au niveau de la
 * compétence (champ `sectionFiable`), mais pas la section d'où vient chaque
 * preuve. D'où cet écran, qui montre la réserve PREUVE PAR PREUVE.
 *
 * **Aucun appel réseau.** Le CV vient de `POST /api/cvs`, qui rend déjà la vue
 * complète — la même que `GET /api/cvs/{id}`. Le redemander ne changerait rien
 * et ouvrirait la possibilité que les deux réponses diffèrent.
 *
 * §13 interdit tout niveau de maîtrise : une compétence est présente, avec ses
 * écritures et ses preuves. Il n'y a pas de pourcentage dans cet écran.
 */

interface Proprietes {
  cv: Cv | null
}

/** Pessimiste, comme l'enveloppe : une seule preuve douteuse suffit. */
function reserveDeDecoupage(preuves: Preuve[]): boolean {
  return preuves.some((preuve) => !preuve.sectionReliable)
}

export function MonCv({ cv }: Proprietes) {
  // Sans CV, il n'y a rien à montrer. Retour au dépôt plutôt qu'un écran vide.
  if (cv === null) return <Navigate to="/depot" replace />

  const competences = [...cv.skills].sort((a, b) => a.skillId.localeCompare(b.skillId))

  return (
    <div className="space-y-8">
      <EnTetePage
        eyebrow="Parcours candidate · ce que le moteur a lu"
        titre="Mon CV"
        introduction={
          <>
            Ce que l’extraction a compris de{' '}
            <span className="font-medium text-foreground">{cv.label}</span>, sans
            aucune offre. C’est le seul écran où votre CV est montré tel que le
            moteur l’a lu : un terme mal extrait se repère ici, pas dans un
            classement.
          </>
        }
        actions={
          <Button asChild>
            <Link to="/classement">Voir le classement</Link>
          </Button>
        }
      />

      {/* Trois nombres, parce que ce sont les trois entrees du score qui
          viennent du CV (§9.1, §9.2, §9.3). */}
      <dl className="grid gap-3 sm:grid-cols-3">
        {[
          { cle: 'Compétences extraites', valeur: cv.skills.length },
          { cle: 'Projets détectés', valeur: cv.projects.length },
          { cle: 'Formations', valeur: cv.education.length },
        ].map(({ cle, valeur }) => (
          <div key={cle} className="rounded-2xl bg-card p-5 ring-1 ring-foreground/10">
            <dt className="eyebrow">{cle}</dt>
            <dd className="mt-1 font-display text-3xl font-bold tabular-nums">
              {valeur}
            </dd>
          </div>
        ))}
      </dl>

      {/*
        Les avertissements du moteur, VISIBLES SANS RIEN DEPLIER. Six CV de test
        sur douze sont signales non fiables (section 31) : masquer la reserve
        donnerait une fausse impression de surete.
      */}
      {cv.warnings.length > 0 && (
        <div className="rounded-2xl border border-semantic/40 bg-semantic-soft p-5">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-semantic">
            <AlertTriangle aria-hidden="true" className="size-4 shrink-0" />
            Ce que le moteur signale sur ce CV
          </h2>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
            {cv.warnings.map((avertissement, index) => (
              <li key={index}>{avertissement}</li>
            ))}
          </ul>
        </div>
      )}

      <Section titre={`Compétences extraites (${competences.length})`}>
        {competences.length === 0 ? (
          <Vide>
            Aucune compétence n'a été reconnue. Le dictionnaire est figé avec la
            configuration gelée : un terme qu'il ignore n'est pas extrait, et c'est une
            limite déclarée, pas une erreur de lecture.
          </Vide>
        ) : (
          <ul className="divide-y">
            {competences.map((competence) => (
              <CompetenceDuCv key={competence.skillId} competence={competence} />
            ))}
          </ul>
        )}
      </Section>

      <Section titre={`Projets détectés (${cv.projects.length})`}>
        {cv.projects.length === 0 ? (
          <Vide>
            Aucun projet détecté. <code>S_projects</code> vaut alors 0, ce qui est le
            comportement prévu par §9.2 et non une panne — un CV sans section Projets
            existe.
          </Vide>
        ) : (
          <ol className="list-decimal space-y-1 pl-5 text-sm">
            {cv.projects.map((projet, index) => (
              <li key={index}>{projet}</li>
            ))}
          </ol>
        )}
      </Section>

      <Section titre={`Formation (${cv.education.length})`}>
        {cv.education.length === 0 ? (
          <Vide>Aucune formation détectée.</Vide>
        ) : (
          <ul className="space-y-2 text-sm">
            {cv.education.map((formation, index) => (
              <li key={index}>
                <span className="font-medium">{formation.degree}</span>
                {formation.fieldDomain ? (
                  <span className="text-muted-foreground">
                    {' '}
                    — domaine de formation retenu :{' '}
                    <span className="font-mono text-xs">{formation.fieldDomain}</span>
                  </span>
                ) : (
                  <span className="text-muted-foreground">
                    {' '}
                    — aucun domaine de formation rattaché
                  </span>
                )}
              </li>
            ))}
          </ul>
        )}
        <p className="mt-4 text-xs text-muted-foreground">
          Le <strong>niveau</strong> du diplôme (Licence, Master, ingénieur) n'entre pas
          dans le sous-score Formation : seul le <strong>domaine</strong> compte, comparé
          à celui de l'offre.
        </p>
      </Section>

      <p className="text-xs text-muted-foreground">
        {cv.synthetic
          ? 'Ce CV est déclaré synthétique.'
          : 'Ce CV est déclaré non synthétique.'}{' '}
        Déposé le {new Date(cv.createdAt).toLocaleString('fr-FR')}.
      </p>
    </div>
  )
}

/** Une compétence, ses écritures, et ses preuves avec leur section. */
function CompetenceDuCv({ competence }: { competence: CompetenceCv }) {
  const douteuse = reserveDeDecoupage(competence.evidence)

  return (
    <li className="py-3">
      <div className="flex flex-wrap items-baseline gap-2">
        <span className="font-medium">{competence.label}</span>
        <span className="font-mono text-xs text-muted-foreground">
          {competence.skillId}
        </span>
        {competence.category && (
          <span className="rounded bg-muted px-1.5 py-0.5 text-xs text-muted-foreground">
            {competence.category}
          </span>
        )}
      </div>

      {/*
        Les ECRITURES trouvees dans le CV, face a l'identifiant canonique : c'est
        la normalisation de la section 7.4 rendue visible (« Postgres » ->
        `postgresql`). C'est aussi ce que l'ablation `- normalization` retire.
      */}
      {competence.terms.length > 0 && (
        <p className="mt-1 text-xs text-muted-foreground">
          Écrit dans votre CV :{' '}
          {competence.terms.map((terme, index) => (
            <span key={terme}>
              {index > 0 && ', '}« {terme} »
            </span>
          ))}
        </p>
      )}

      {douteuse && <BadgeSectionIncertaine className="mt-1" />}

      {competence.evidence.length > 0 && (
        <ul className="mt-2 space-y-1">
          {competence.evidence.map((preuve, index) => (
            <li
              key={index}
              className="border-l-2 border-muted pl-3 text-xs text-muted-foreground"
            >
              <span className="font-medium not-italic">
                {preuve.sectionTitle ?? preuve.section}
              </span>
              {!preuve.sectionReliable && (
                <span className="font-medium text-semantic"> (découpage incertain)</span>
              )}
              <span className="block italic">« {preuve.excerpt} »</span>
            </li>
          ))}
        </ul>
      )}
    </li>
  )
}

function Section({ titre, children }: { titre: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl bg-card p-6 ring-1 ring-foreground/10">
      <h2 className="font-display text-base font-semibold">{titre}</h2>
      <div className="mt-4">{children}</div>
    </section>
  )
}

function Vide({ children }: { children: React.ReactNode }) {
  return <p className="text-sm text-muted-foreground">{children}</p>
}

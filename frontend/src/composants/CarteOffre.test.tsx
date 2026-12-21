import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { CarteOffre } from './CarteOffre'
import type { CompetenceResultat, Match } from '@/api/types'

function competence(partiel: Partial<CompetenceResultat>): CompetenceResultat {
  return {
    competenceOffre: 'java',
    poids: 2,
    etiquette: 'EXACT',
    competenceCv: null,
    termeCv: null,
    similarite: null,
    sectionFiable: true,
    preuves: [],
    ...partiel,
  }
}

function offre(partiel: Partial<Match> = {}): Match {
  return {
    id: 1,
    offreId: 'JOB-102',
    offreTitre: 'Ingénieur AI',
    offreEntreprise: 'Entreprise',
    offreType: 'job',
    offreDomaine: 'ia',
    /*
      SCORE ET POURCENTAGE VOLONTAIREMENT DÉSACCORDÉS.
      `0,4938` arrondi donnerait 49, mais c'est le serveur qui fournit
      `pourcentage`, et c'est lui qui doit s'afficher. Les deux valeurs sont
      écartées exprès pour qu'un recalcul côté front se voie.
    */
    score: 0.4938,
    pourcentage: 42,
    sousScores: { skills: 0.4286, projects: 0.4879, education: 1, global: 0.7047 },
    competences: [
      competence({ competenceOffre: 'docker' }),
      competence({ competenceOffre: 'python', poids: 1 }),
      competence({ competenceOffre: 'kubernetes', etiquette: 'MISSING' }),
    ],
    avertissements: [],
    versionConfiguration: 'frozen-v1',
    educationEvaluable: true,
    calculeLe: '2026-12-15T10:00:00Z',
    ...partiel,
  }
}

function rendre(resultat: Match, rang = 1) {
  return render(
    <MemoryRouter>
      <CarteOffre resultat={resultat} rang={rang} />
    </MemoryRouter>,
  )
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('la carte du classement', () => {
  /*
    LE CHIFFRE AFFICHÉ EST CELUI DU SERVEUR, animation ou pas.

    `useCompteur` parcourt 0 → `pourcentage` et sa dernière image porte
    exactement cette valeur ; en test, les animations sont éteintes
    (`src/test/setup.ts`) donc elle s'affiche d'emblée. Ce que ce test
    garantit, c'est que l'animation n'a pas introduit un SECOND calcul : le
    score brut vaut 0,4938, et c'est bien 42 — la valeur du serveur — qui est
    rendue.
  */
  it('affiche le pourcentage DU SERVEUR, jamais un recalcul du score', () => {
    rendre(offre())

    expect(screen.getByText('42')).toBeInTheDocument()
    for (const recalcule of ['49', '50', '0.4938', '0,4938']) {
      expect(screen.queryByText(recalcule)).not.toBeInTheDocument()
    }
  })

  it('garde les compétences repliées, et les déplie sans rien demander au réseau', async () => {
    const appel = vi.fn()
    vi.stubGlobal('fetch', appel)
    rendre(offre())

    const bouton = screen.getByRole('button', { name: /voir les 3 compétences/i })
    expect(bouton).toHaveAttribute('aria-expanded', 'false')

    await userEvent.click(bouton)

    expect(bouton).toHaveAttribute('aria-expanded', 'true')
    const region = document.getElementById(bouton.getAttribute('aria-controls')!)!
    expect(within(region).getByText('docker')).toBeInTheDocument()
    expect(within(region).getByText('kubernetes')).toBeInTheDocument()

    // D-044 : tout est déjà dans la réponse du classement. Déplier ne peut pas
    // déclencher un second appel, qui rendrait des valeurs à 1e-6 près des
    // premières et afficherait deux nombres pour la même offre.
    expect(appel).not.toHaveBeenCalled()

    await userEvent.click(bouton)
    expect(bouton).toHaveAttribute('aria-expanded', 'false')
  })

  it('range les requises AVANT les souhaitées (§13, D-018)', async () => {
    rendre(offre())
    await userEvent.click(screen.getByRole('button', { name: /voir les 3/i }))

    const region = document.getElementById(
      screen.getByRole('button', { name: /masquer/i }).getAttribute('aria-controls')!,
    )!
    const titres = within(region)
      .getAllByText(/^(Requises|Souhaitées) \(\d\)$/)
      .map((n) => n.textContent)

    expect(titres).toEqual(['Requises (2)', 'Souhaitées (1)'])
  })

  /*
    UNE COMPÉTENCE ABSENTE SE DISTINGUE AUTREMENT QUE PAR SA COULEUR.
    §8 fixe quatre étiquettes, et WCAG 1.4.1 interdit que la couleur en soit le
    seul porteur : la pastille garde son icône et son MOT. Le pointillé n'est
    qu'un appui supplémentaire.
  */
  it('distingue une compétence absente par un mot, pas seulement par un style', async () => {
    rendre(offre())
    await userEvent.click(screen.getByRole('button', { name: /voir les 3/i }))

    const ligne = screen.getByText('kubernetes').closest('li')!
    expect(ligne).toHaveTextContent('Absente')
    expect(ligne.className).toContain('border-dashed')

    // Et une présente ne le porte pas : sinon le style ne distinguerait rien.
    expect(screen.getByText('docker').closest('li')!.className).not.toContain(
      'border-dashed',
    )
  })

  it('n’affiche aucun dépliant quand l’offre n’a aucune compétence', () => {
    rendre(offre({ competences: [] }))

    expect(screen.queryByRole('button', { name: /compétences de l’offre/i })).toBeNull()
  })

  it('décale l’apparition selon le RANG, qui vient du moteur', () => {
    const { container } = rendre(offre(), 3)

    const carte = container.querySelector('article')!
    expect(carte.className).toContain('anime-apparition')
    expect(carte.getAttribute('style')).toContain('animation-delay: 120ms')
  })
})

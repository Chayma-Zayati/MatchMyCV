import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { RouterProvider, createMemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Classement } from '@/ecrans/Classement'
import type { Classement as ClassementVue, CompetenceResultat, Cv, Match } from '@/api/types'

const classer = vi.hoisted(() => vi.fn())
vi.mock('@/api/matchmycv', () => ({ classer }))

const CV: Cv = {
  id: 7,
  label: 'CV-07',
  synthetic: true,
  createdAt: '2026-12-06T10:00:00Z',
  skills: [],
  projects: [],
  education: [],
  warnings: [],
}

function competence(partiel: Partial<CompetenceResultat>): CompetenceResultat {
  return {
    competenceOffre: 'java',
    poids: 2,
    etiquette: 'EXACT',
    competenceCv: null,
    termeCv: null,
    similarite: null,
    preuves: [],
    sectionFiable: true,
    ...partiel,
  }
}

const RESULTAT: Match = {
  id: 1,
  offreId: 'JOB-103',
  offreTitre: 'QA automatisation',
  offreEntreprise: 'AVIDEA',
  offreType: 'job',
  offreDomaine: 'genie-logiciel',
  score: 0.7614,
  pourcentage: 76,
  sousScores: { skills: 0.79, projects: 0.66, education: 1, global: 0.58 },
  competences: [
    competence({
      competenceOffre: 'spring-boot',
      poids: 2,
      etiquette: 'EXACT',
      preuves: ['Projet : Gestion de stock avec Spring Boot'],
    }),
    competence({
      competenceOffre: 'postgresql',
      poids: 2,
      etiquette: 'ALIAS',
      termeCv: 'Postgres',
      preuves: ['Compétences : Postgres'],
      // La seule competence dont le decoupage etait douteux (D-028).
      sectionFiable: false,
    }),
    competence({
      competenceOffre: 'ci-cd',
      poids: 2,
      etiquette: 'MISSING',
      // Le moteur gele rend bien une similarite sous tau : c'est une mesure
      // reelle, trop basse pour accorder du credit (section 8, V6).
      similarite: 0.2973,
      // Aucune competence du CV en face, donc aucun decoupage a qualifier.
      sectionFiable: null,
    }),
    competence({
      competenceOffre: 'api-development',
      poids: 1,
      etiquette: 'SEMANTIC',
      competenceCv: 'rest-api',
      similarite: 0.87,
    }),
  ],
  avertissements: ['Découpage des sections incertain (mise en page sur deux colonnes)'],
  versionConfiguration: 'frozen-v1',
  educationEvaluable: true,
  calculeLe: '2026-12-06T10:00:00Z',
}

const REPONSE: ClassementVue = {
  cvId: CV.id,
  cvLibelle: CV.label,
  versionConfiguration: 'frozen-v1',
  resultats: [RESULTAT],
}

function monter(entrees = ['/classement', '/classement/JOB-103'], index = 1) {
  const routeur = createMemoryRouter(
    [
      {
        path: '/classement',
        element: (
          <Classement
            cv={CV}
            configuration={null}
            classement={REPONSE}
            onClassement={vi.fn()}
          />
        ),
      },
      {
        path: '/classement/:offreId',
        element: (
          <Classement
            cv={CV}
            configuration={null}
            classement={REPONSE}
            onClassement={vi.fn()}
          />
        ),
      },
    ],
    { initialEntries: entrees, initialIndex: index },
  )
  render(<RouterProvider router={routeur} />)
  return routeur
}

function panneau() {
  return screen.getByRole('dialog')
}

afterEach(() => {
  classer.mockReset()
})

describe("le panneau d'explication", () => {
  it("n'appelle jamais le moteur : il lit le classement déjà chargé", () => {
    monter()
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    expect(classer).not.toHaveBeenCalled()
  })

  it('écrit la preuve en clair, sans survol ni dépliage', () => {
    monter()
    // Presente DANS LE DOCUMENT, sans aucune interaction prealable : c'est la
    // difference avec un popover, et la raison du choix (D-044).
    expect(
      within(panneau()).getByText(/Projet : Gestion de stock avec Spring Boot/),
    ).toBeInTheDocument()
    expect(within(panneau()).getByText(/Compétences : Postgres/)).toBeInTheDocument()
  })

  it('groupe les requises avant les souhaitées', () => {
    monter()
    const titres = within(panneau())
      .getAllByRole('heading', { level: 3 })
      .map((n) => n.textContent)
    expect(titres).toEqual(['Compétences requises (3)', 'Compétences souhaitées (1)'])
  })

  it("qualifie la similarité d'un MISSING au lieu de la laisser passer pour un crédit", () => {
    monter()
    expect(
      within(panneau()).getByText(/Similarité mesurée sous le seuil \(0,30\)/),
    ).toBeInTheDocument()
    expect(within(panneau()).getByText(/aucun crédit/)).toBeInTheDocument()
  })

  it('nomme chaque étiquette en mots, pas seulement par une couleur', () => {
    monter()
    const corps = panneau()
    expect(within(corps).getByText('Présente')).toBeInTheDocument()
    expect(within(corps).getByText('Présente, écrite autrement')).toBeInTheDocument()
    expect(within(corps).getByText('Proche')).toBeInTheDocument()
    expect(within(corps).getByText('Absente')).toBeInTheDocument()
  })

  it('pose le badge « section incertaine » sur la compétence concernée', () => {
    monter()
    const badges = within(panneau()).getAllByText(/section incertaine/)
    // Une seule competence est douteuse dans la fixture : `postgresql`. Si le
    // badge apparaissait partout, il ne voudrait plus rien dire.
    expect(badges).toHaveLength(1)
  })

  it("ne pose aucun badge sur un MISSING, dont la réserve est INCONNUE", () => {
    monter()
    // `sectionFiable` vaut `null` : il n'y a aucune preuve a qualifier.
    // Afficher un doute non mesure serait la meme faute que presenter une
    // similarite sous le seuil comme un credit partiel.
    const ligne = within(panneau()).getByText('ci-cd').closest('li')
    expect(ligne).not.toBeNull()
    expect(within(ligne as HTMLElement).queryByText(/section incertaine/)).toBeNull()
  })

  it('montre les réserves du moteur sans rien déplier', () => {
    monter()
    expect(
      within(panneau()).getByText(/mise en page sur deux colonnes/),
    ).toBeInTheDocument()
  })

  it("n'affiche aucun niveau de maîtrise par compétence (§13)", () => {
    monter()
    // Un seul pourcentage par sous-score et un pour le total ; aucun en face
    // d'une competence. Le chiffre interdit serait « Java : 95 % ».
    const pourcentages = within(panneau()).getAllByText(/^\d+ %$/)
    expect(pourcentages).toHaveLength(4) // les quatre sous-scores
  })

  it('place le focus dans le panneau à son ouverture', async () => {
    monter()
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'QA automatisation' })).toHaveFocus(),
    )
  })

  it('se ferme par Échap et rend le focus à la carte d’origine', async () => {
    const utilisateur = userEvent.setup()
    monter()
    await waitFor(() => expect(screen.getByRole('dialog')).toBeInTheDocument())

    await utilisateur.keyboard('{Escape}')

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    // Sans ce retour, le focus repartirait du debut du document et il faudrait
    // retraverser la page au clavier pour retrouver l'offre qu'on vient de lire.
    await waitFor(() =>
      expect(document.querySelector('[data-offre="JOB-103"]')).toHaveFocus(),
    )
  })

  it('se ferme aussi par le bouton « retour » du navigateur', async () => {
    // Le panneau est une ROUTE : si « retour » ne le fermait pas, l'URL et
    // l'ecran se contrediraient.
    const routeur = monter()
    await waitFor(() => expect(screen.getByRole('dialog')).toBeInTheDocument())

    await act(async () => {
      await routeur.navigate(-1)
    })

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    await waitFor(() =>
      expect(document.querySelector('[data-offre="JOB-103"]')).toHaveFocus(),
    )
  })

  it('ouvert directement par un lien, il reste fermable', async () => {
    const utilisateur = userEvent.setup()
    monter(['/classement/JOB-103'], 0)
    await waitFor(() => expect(screen.getByRole('dialog')).toBeInTheDocument())

    await utilisateur.keyboard('{Escape}')
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    // On est bien revenu SUR le classement, et non sur une page vide : le
    // titre de l'ecran est le repere. (Il a change a la refonte du
    // 2026-12-15 ; ce qui est verifie, c'est le retour, pas le libelle.)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      /tout le catalogue/i,
    )
  })
})

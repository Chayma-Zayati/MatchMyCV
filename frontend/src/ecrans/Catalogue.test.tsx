import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { Catalogue } from '@/ecrans/Catalogue'
import { ErreurApi } from '@/api/client'
import type { Offre } from '@/api/types'

/*
  L'ecran Catalogue (D-048). Deux proprietes comptent plus que l'affichage :

  1. AUCUN SCORE. Un score n'existe qu'au regard d'un CV (§9), et cet ecran
     s'ouvre sans CV. En afficher un -- meme un « 0 % » -- serait inventer une
     valeur que le moteur n'a pas calculee.
  2. L'ORDRE DE L'API EST RESPECTE. Retrier ici serait une seconde
     implementation du classement, que §15 interdit. Le test fournit donc une
     liste qu'un tri alphabetique changerait.
*/

vi.mock('@/api/matchmycv', async () => {
  const vrai = await vi.importActual<typeof import('@/api/matchmycv')>('@/api/matchmycv')
  return { ...vrai, lireOffres: vi.fn() }
})

const { lireOffres } = await import('@/api/matchmycv')
const lire = vi.mocked(lireOffres)

function offre(partiel: Partial<Offre> & { id: number; titre: string }): Offre {
  return {
    offreId: `JOB-1${partiel.id.toString().padStart(2, '0')}`,
    entreprise: 'Entreprise',
    type: 'job',
    domaine: 'fullstack',
    localisation: null,
    description: 'Description de l’offre.',
    competences: [],
    ...partiel,
  }
}

const OFFRES: Offre[] = [
  offre({
    id: 3,
    titre: 'Ingénieur QA - Automatisation',
    entreprise: 'AVIDEA',
    domaine: 'genie-logiciel',
    localisation: 'Tunis',
    competences: [
      { competenceId: 'selenium', libelle: 'Selenium', termeOffre: 'Selenium', exigence: 'REQUIRED' },
      { competenceId: 'java', libelle: 'Java', termeOffre: 'Java', exigence: 'REQUIRED' },
      { competenceId: 'docker', libelle: 'Docker', termeOffre: 'Docker', exigence: 'PREFERRED' },
    ],
  }),
  offre({
    id: 1,
    titre: 'Agents de Support Technique',
    entreprise: 'Oxahost',
    domaine: 'autre',
    type: 'internship',
  }),
  offre({
    id: 2,
    titre: 'Ingénieur AI - Agentic AI',
    type: 'internship',
    competences: [
      { competenceId: 'python', libelle: 'Python', termeOffre: 'Python', exigence: 'REQUIRED' },
    ],
  }),
]

afterEach(() => {
  lire.mockReset()
})

describe("l'écran Catalogue", () => {
  it('affiche toutes les offres rendues par l’API', async () => {
    lire.mockResolvedValue(OFFRES)
    render(<Catalogue cvCharge={false} />)

    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())

    for (const attendu of [
      'Ingénieur QA - Automatisation',
      'Agents de Support Technique',
      'Ingénieur AI - Agentic AI',
    ]) {
      expect(screen.getByRole('heading', { name: attendu })).toBeInTheDocument()
    }
  })

  it('garde l’ORDRE de l’API et ne retrie pas', async () => {
    // La liste est volontairement ni alphabetique ni triee par identifiant :
    // avec des donnees deja ordonnees, ce test passerait quoi qu'il arrive.
    lire.mockResolvedValue(OFFRES)
    const { container } = render(<Catalogue cvCharge={false} />)

    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())

    const titres = [...container.querySelectorAll('h2')].map((h) => h.textContent)
    expect(titres).toEqual([
      'Ingénieur QA - Automatisation',
      'Agents de Support Technique',
      'Ingénieur AI - Agentic AI',
    ])
  })

  it('n’affiche AUCUN score et AUCUN pourcentage', async () => {
    lire.mockResolvedValue(OFFRES)
    const { container } = render(<Catalogue cvCharge={false} />)

    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())

    // Le signe « % » ne doit apparaitre nulle part : sans CV, il n'y a pas de
    // score, et en montrer un serait une valeur inventee.
    expect(container.textContent).not.toContain('%')
  })

  it('sépare les compétences requises des souhaitées (§13)', async () => {
    lire.mockResolvedValue(OFFRES)
    render(<Catalogue cvCharge={false} />)

    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())

    expect(screen.getByText('Requises (2)')).toBeInTheDocument()
    expect(screen.getByText('Souhaitées (1)')).toBeInTheDocument()
    // L'ECRITURE DE L'OFFRE est affichee, pas l'identifiant canonique.
    expect(screen.getByText('Selenium')).toBeInTheDocument()
  })

  it('le dit quand une offre n’a aucune compétence extraite', async () => {
    lire.mockResolvedValue(OFFRES)
    render(<Catalogue cvCharge={false} />)

    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())

    expect(screen.getByText(/aucune compétence extraite/i)).toBeInTheDocument()
  })

  it('n’affiche aucun lien externe ni aucune URL (§28)', async () => {
    lire.mockResolvedValue(OFFRES)
    const { container } = render(<Catalogue cvCharge={false} />)

    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())

    expect(container.querySelector('a[href^="http"]')).toBeNull()
    expect(container.textContent).not.toContain('http')
  })

  it('annonce le chargement dans une région vocalisée', async () => {
    lire.mockReturnValue(new Promise(() => {}))
    render(<Catalogue cvCharge={false} />)

    const region = screen.getByRole('status')
    expect(region).toHaveAttribute('aria-live', 'polite')
    expect(region).toHaveTextContent(/chargement du catalogue/i)
  })

  it('invite à déposer un CV, ou renvoie au classement s’il y en a un', async () => {
    lire.mockResolvedValue(OFFRES)
    const { unmount } = render(<Catalogue cvCharge={false} />)
    await waitFor(() => expect(screen.getByText(/déposez un cv/i)).toBeInTheDocument())
    unmount()

    lire.mockResolvedValue(OFFRES)
    render(<Catalogue cvCharge />)
    await waitFor(() =>
      expect(screen.getByText(/votre classement est dans/i)).toBeInTheDocument(),
    )
  })

  it('montre le message du serveur et permet de réessayer', async () => {
    lire.mockRejectedValueOnce(new ErreurApi(503, 'Le moteur est momentanément indisponible.'))
    render(<Catalogue cvCharge={false} />)

    await waitFor(() =>
      expect(screen.getByText(/momentanément indisponible/i)).toBeInTheDocument(),
    )

    lire.mockResolvedValue(OFFRES)
    await userEvent.click(screen.getByRole('button', { name: /réessayer/i }))

    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())
  })

  /*
    LE FILTRE (D-049). Il porte sur le Catalogue et sur lui seul : le
    classement montre le catalogue ENTIER (D-040) et n'en recoit aucun.

    Le test qui compte n'est pas « le filtre filtre » mais celui qui verifie
    que le filtre ne REORDONNE pas : filtrer sur un type ne doit laisser
    passer que les offres de ce type, DANS L'ORDRE DE L'API. Un filtre ecrit
    avec un tri serait le second classement que §15 interdit.
  */
  it('filtre par type sans changer l’ordre rendu par l’API', async () => {
    lire.mockResolvedValue(OFFRES)
    render(<Catalogue cvCharge={false} />)
    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())

    await userEvent.selectOptions(screen.getByLabelText(/^type$/i), 'internship')

    await waitFor(() => expect(screen.getByText(/2 offres sur 3/i)).toBeInTheDocument())
    const titres = screen.getAllByRole('heading', { level: 2 }).map((n) => n.textContent)
    expect(titres).toEqual(['Agents de Support Technique', 'Ingénieur AI - Agentic AI'])
  })

  it('filtre par domaine', async () => {
    lire.mockResolvedValue(OFFRES)
    render(<Catalogue cvCharge={false} />)
    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())

    await userEvent.selectOptions(screen.getByLabelText(/^domaine$/i), 'autre')

    await waitFor(() => expect(screen.getByText(/1 offre sur 3/i)).toBeInTheDocument())
    expect(
      screen.getByRole('heading', { name: 'Agents de Support Technique' }),
    ).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: /Ingénieur AI/ })).toBeNull()
  })

  it('cherche dans le titre, l’entreprise ET les compétences', async () => {
    lire.mockResolvedValue(OFFRES)
    render(<Catalogue cvCharge={false} />)
    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())
    const champ = screen.getByLabelText(/rechercher/i)

    // une competence, pas un mot du titre : c'est ce qui rend la recherche utile
    await userEvent.type(champ, 'selenium')
    await waitFor(() => expect(screen.getByText(/1 offre sur 3/i)).toBeInTheDocument())
    expect(screen.getByRole('heading', { name: /Ingénieur QA/ })).toBeInTheDocument()

    await userEvent.clear(champ)
    await userEvent.type(champ, 'oxahost')
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Agents de Support Technique' })).toBeInTheDocument(),
    )
  })

  it('dit quand le filtre ne laisse rien passer, et rappelle l’effectif réel', async () => {
    lire.mockResolvedValue(OFFRES)
    render(<Catalogue cvCharge={false} />)
    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())

    await userEvent.type(screen.getByLabelText(/rechercher/i), 'kubernetes')

    await waitFor(() =>
      expect(screen.getByText(/aucune offre ne correspond à ce filtre/i)).toBeInTheDocument(),
    )
    expect(screen.getByText(/le catalogue en compte 3/i)).toBeInTheDocument()
    expect(screen.queryAllByRole('heading', { level: 2 })).toHaveLength(0)
  })

  it('« Tout afficher » n’apparaît qu’avec un filtre actif, et le lève', async () => {
    lire.mockResolvedValue(OFFRES)
    render(<Catalogue cvCharge={false} />)
    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())
    expect(screen.queryByRole('button', { name: /tout afficher/i })).toBeNull()

    await userEvent.selectOptions(screen.getByLabelText(/^domaine$/i), 'autre')
    await waitFor(() => expect(screen.getByText(/1 offre sur 3/i)).toBeInTheDocument())

    await userEvent.click(screen.getByRole('button', { name: /tout afficher/i }))
    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())
    expect(screen.queryByRole('button', { name: /tout afficher/i })).toBeNull()
  })

  it('le filtre n’introduit AUCUN pourcentage', async () => {
    lire.mockResolvedValue(OFFRES)
    const { container } = render(<Catalogue cvCharge={false} />)
    await waitFor(() => expect(screen.getByText(/3 offres publiées/i)).toBeInTheDocument())

    await userEvent.selectOptions(screen.getByLabelText(/^type$/i), 'internship')
    await waitFor(() => expect(screen.getByText(/2 offres sur 3/i)).toBeInTheDocument())
    expect(container.textContent).not.toContain('%')
  })
})

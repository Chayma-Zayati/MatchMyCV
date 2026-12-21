import { render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { IllustrationHero } from '@/composants/IllustrationHero'

/*
  L'illustration animee de l'accueil. Ce que ces tests gardent n'est pas
  l'animation -- elle changera -- mais les deux proprietes qui ont une moitie
  fonctionnelle : le nombre affiche est celui de l'exemple de §13 et il est
  annonce comme un exemple ; et une personne qui a demande moins d'animations
  voit le contenu COMPLET, tout de suite.
*/

function reglerPreference(reduites: boolean) {
  vi.stubGlobal(
    'matchMedia',
    vi.fn().mockImplementation((requete: string) => ({
      matches: reduites && requete.includes('prefers-reduced-motion'),
      media: requete,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      addListener: vi.fn(),
      removeListener: vi.fn(),
      onchange: null,
      dispatchEvent: vi.fn(),
    })),
  )
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('l’illustration de l’accueil', () => {
  it('compte jusqu’à la valeur de l’exemple de §13, et pas au-delà', async () => {
    reglerPreference(false)
    render(<IllustrationHero dureeCompteur={30} />)

    // 76 %, les sous-scores 79 / 66 / 100 / 58 : les valeurs de §13, recopiees
    // et non calculees.
    await waitFor(() => expect(screen.getByText('76')).toBeInTheDocument())
    expect(screen.getByText('79 %')).toBeInTheDocument()
    expect(screen.getByText('100 %')).toBeInTheDocument()
  })

  it('affiche la valeur finale D’EMBLÉE si les animations sont réduites', () => {
    // Pas de `waitFor` : la valeur doit etre la au premier rendu. Une
    // animation raccourcie reste une animation, et les personnes qui reglent
    // cette preference le font souvent pour des raisons vestibulaires.
    reglerPreference(true)
    render(<IllustrationHero dureeCompteur={30} />)

    expect(screen.getByText('76')).toBeInTheDocument()
  })

  it('ne tombe pas si `matchMedia` n’existe pas', async () => {
    vi.stubGlobal('matchMedia', undefined)
    render(<IllustrationHero dureeCompteur={30} />)

    await waitFor(() => expect(screen.getByText('76')).toBeInTheDocument())
  })

  it('porte la mention « exemple » et dit d’où viennent les chiffres', () => {
    reglerPreference(true)
    render(<IllustrationHero dureeCompteur={30} />)

    const figure = screen.getByRole('figure')
    expect(within(figure).getByText(/^exemple$/i)).toBeInTheDocument()
    expect(within(figure).getByText(/cahier des charges/i)).toBeInTheDocument()
    expect(within(figure).getByText(/rien n’est calculé sur cette page/i)).toBeInTheDocument()
  })

  it('montre les quatre étiquettes de §8, avec leur mot français', () => {
    reglerPreference(true)
    render(<IllustrationHero dureeCompteur={30} />)

    expect(screen.getByText('Présente')).toBeInTheDocument()
    expect(screen.getByText('Présente, écrite autrement')).toBeInTheDocument()
    expect(screen.getByText('Proche')).toBeInTheDocument()
    expect(screen.getByText('Absente')).toBeInTheDocument()
  })

  it('n’affiche aucun niveau de maîtrise par compétence (§13)', () => {
    reglerPreference(true)
    const { container } = render(<IllustrationHero dureeCompteur={30} />)

    // Les seuls pourcentages sont le score global et les quatre sous-scores :
    // cinq, et aucun accole a une competence.
    const pourcentages = container.textContent!.match(/\d+\s*%/g) ?? []
    expect(pourcentages).toHaveLength(5)
  })
})

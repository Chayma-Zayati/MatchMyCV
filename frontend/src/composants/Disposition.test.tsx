import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { Disposition } from '@/composants/Disposition'

/*
  Les deux comportements demandes le 2026-12-09 : la barre ne defile pas, et on
  peut la masquer. Ce sont des changements de presentation, mais le second a une
  moitie fonctionnelle -- une barre qu'on masque sans pouvoir la rouvrir au
  clavier serait un piege. C'est cette moitie que les tests gardent.
*/

function rendre(cvCharge = true) {
  return render(
    <MemoryRouter initialEntries={['/classement']}>
      <Routes>
        <Route
          element={
            <Disposition
              cvCharge={cvCharge}
              nombreOffres={7}
              versionConfiguration="frozen-v1"
            />
          }
        >
          <Route path="/classement" element={<h1>Contenu de l’écran</h1>} />
        </Route>
      </Routes>
    </MemoryRouter>,
  )
}

function navigation() {
  return screen.getByRole('navigation', { name: /navigation principale/i })
}

describe('la barre latérale ne défile pas avec le contenu', () => {
  it('est collée en haut et haute d’un écran', () => {
    rendre()

    // `sticky top-0 h-screen` : la barre reste dans le flux -- donc le contenu
    // n'a pas besoin d'une marge gauche ecrite a la main, qui se
    // desynchroniserait de sa largeur le jour ou elle change.
    const classes = navigation().className
    expect(classes).toContain('sticky')
    expect(classes).toContain('top-0')
    expect(classes).toContain('h-screen')
  })

  it('défile en interne si elle dépasse la hauteur de l’écran', () => {
    rendre()

    expect(navigation().className).toContain('overflow-y-auto')
  })
})

describe('on peut masquer la barre, et la retrouver', () => {
  it('la masque et affiche un bouton pour la rouvrir', async () => {
    rendre()
    expect(navigation()).toBeVisible()

    await userEvent.click(screen.getByRole('button', { name: /masquer la navigation/i }))

    expect(screen.queryByRole('navigation', { name: /navigation principale/i })).toBeNull()
    expect(
      screen.getByRole('button', { name: /afficher la navigation/i }),
    ).toBeInTheDocument()
  })

  it('la ramène, et l’état est annoncé par aria-expanded', async () => {
    rendre()

    const masquer = screen.getByRole('button', { name: /masquer la navigation/i })
    expect(masquer).toHaveAttribute('aria-expanded', 'true')
    expect(masquer).toHaveAttribute('aria-controls', 'navigation-principale')

    await userEvent.click(masquer)
    const afficher = screen.getByRole('button', { name: /afficher la navigation/i })
    expect(afficher).toHaveAttribute('aria-expanded', 'false')
    expect(afficher).toHaveAttribute('aria-controls', 'navigation-principale')

    await userEvent.click(afficher)
    expect(navigation()).toBeVisible()
  })

  it('reste atteignable AU CLAVIER une fois masquée', async () => {
    // Le test qui compte. Un bouton de reouverture qui ne serait pas dans
    // l'ordre de tabulation enfermerait une personne au clavier dans un
    // ecran sans navigation.
    rendre()

    await userEvent.click(screen.getByRole('button', { name: /masquer la navigation/i }))
    await userEvent.tab()

    expect(screen.getByRole('button', { name: /afficher la navigation/i })).toHaveFocus()
  })

  it('n’empêche pas le contenu de s’afficher', async () => {
    rendre()

    await userEvent.click(screen.getByRole('button', { name: /masquer la navigation/i }))

    expect(screen.getByRole('heading', { name: /contenu de l’écran/i })).toBeVisible()
  })
})

describe('la barre dit où on en est', () => {
  it('affiche la version de configuration REÇUE', () => {
    rendre()

    expect(screen.getByText(/configuration frozen-v1/i)).toBeInTheDocument()
  })

  it('désactive les écrans qui exigent un CV, sans les cacher', () => {
    rendre(false)

    // Masquer les entrees ferait disparaitre la structure de l'application
    // pour un lecteur d'ecran : elles restent, et annoncent leur etat.
    expect(screen.getByRole('link', { name: /classement/i })).toHaveAttribute(
      'aria-disabled',
      'true',
    )
    expect(screen.getByRole('link', { name: /déposer un cv/i })).not.toHaveAttribute(
      'aria-disabled',
    )
  })
})

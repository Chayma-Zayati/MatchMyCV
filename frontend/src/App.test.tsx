import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import App from '@/App'

/*
  UN RAFRAICHISSEMENT NE RECONNECTE PAS (demande de l'etudiante du 2026-12-26).

  Le cookie de session est HttpOnly et survit a un rechargement : avant, la page
  retrouvait donc le compte en interrogeant GET /api/companies/me. Desormais
  App DETRUIT la session au demarrage.

  Les deux moities sont testees, et la seconde est celle qui compte :

  1. DELETE /api/sessions est bien appele au chargement ;
  2. GET /api/companies/me ne l'est PLUS -- sinon l'etat connecte serait
     restaure et la demande ne serait pas tenue.

  Et surtout, le test verifie qu'on DETRUIT au lieu d'IGNORER. Ne plus appeler
  me suffirait a AFFICHER « non connectee », mais la session resterait vivante
  cote serveur et POST /api/jobs continuerait a reussir : l'interface mentirait
  sur ce que l'application fait, c'est-a-dire le defaut de D-047.
*/

/*
  vi.hoisted est OBLIGATOIRE ici, et l'oublier coute cher : vi.mock est hisse
  au-dessus du fichier, donc une fabrique qui refermerait sur des constantes
  ordinaires les lirait avant leur initialisation. Le lanceur tombe alors
  pendant la COLLECTE, sur un message qui ne nomme pas la cause (« Cannot read
  properties of undefined (reading 'config') ») et qui ressemble trait pour
  trait a l'alea d'outillage decrit dans frontend/README.md -- ce qui envoie
  chercher au mauvais endroit. Constate le 2026-12-26 : six executions
  perdues, cache de Vite vide compris.
*/
const espions = vi.hoisted(() => ({
  deconnecter: vi.fn(() => Promise.resolve()),
  lireCompte: vi.fn(() => Promise.reject(new Error('ne doit pas etre appele'))),
}))

vi.mock('@/api/matchmycv', async () => {
  const vrai = await vi.importActual<typeof import('@/api/matchmycv')>('@/api/matchmycv')
  return {
    ...vrai,
    // La configuration n'est pas le sujet : elle n'explique le score que sur
    // les ecrans de resultat, et son absence est deja un cas prevu.
    lireConfiguration: () => Promise.reject(new Error('hors sujet')),
    deconnecterEntreprise: espions.deconnecter,
    lireEntrepriseCourante: espions.lireCompte,
  }
})

describe('au chargement de la page', () => {
  beforeEach(() => {
    espions.deconnecter.mockClear()
    espions.lireCompte.mockClear()
  })

  it('détruit la session au lieu de la relire', async () => {
    render(
      <MemoryRouter initialEntries={['/publier']}>
        <App />
      </MemoryRouter>,
    )

    await waitFor(() => expect(espions.deconnecter).toHaveBeenCalledTimes(1))
    expect(espions.lireCompte).not.toHaveBeenCalled()
  })

  it('présente donc l’application comme déconnectée', async () => {
    render(
      <MemoryRouter initialEntries={['/publier']}>
        <App />
      </MemoryRouter>,
    )

    /*
      « Se connecter » dans la barre est la consequence VISIBLE de la regle.
      L'attendre plutot que l'asserter tout de suite laisse passer
      l'aller-retour du DELETE : tant qu'il n'a pas repondu, l'ecran de
      publication n'annonce rien -- dire « connectez-vous » a quelqu'un qui
      l'est encore serait une information fausse (D-052).
    */
    await waitFor(() =>
      expect(
        screen.getAllByRole('link', { name: /se connecter/i }).length,
      ).toBeGreaterThan(0),
    )

    // Et le parcours candidate reste entier : la regle du 2026-12-26 ne retire
    // la navigation candidate que lorsqu'une entreprise EST connectee.
    expect(
      screen.getAllByRole('link', { name: /déposer mon cv/i }).length,
    ).toBeGreaterThan(0)
  })
})

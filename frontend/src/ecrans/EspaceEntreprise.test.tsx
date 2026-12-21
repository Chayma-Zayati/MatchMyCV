import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { EspaceEntreprise } from '@/ecrans/EspaceEntreprise'
import { ErreurApi } from '@/api/client'
import type { Entreprise } from '@/api/types'

/*
  CONNEXION ET INSCRIPTION D'UNE ENTREPRISE (D-052).

  Quatre proprietes comptent plus que l'affichage des deux formulaires :

  1. LE MESSAGE D'ECHEC EST RENDU TEL QUEL. Le serveur repond la meme chose
     pour une adresse inconnue et pour un mot de passe faux ; deviner lequel
     des deux champs est en cause rouvrirait la fuite que ce message ferme.
  2. LE MOT DE PASSE N'EST JAMAIS AFFICHE NI CONSERVE PAR LA PAGE : champ de
     type `password`, et aucune trace apres l'envoi.
  3. L'ECRAN DIT CE QU'UN COMPTE PROUVE -- la propriete d'une offre, pas
     l'identite d'une societe. §31 porte « publication sans verification de
     l'entreprise », et l'interface ne doit pas affirmer le contraire (D-047).
  4. AUCUN COMPTE POUR LES CANDIDATES, et c'est ecrit a l'ecran.
*/

vi.mock('@/api/matchmycv', async () => {
  const vrai = await vi.importActual<typeof import('@/api/matchmycv')>('@/api/matchmycv')
  // LONGUEUR_MINIMALE_MOT_DE_PASSE vient du VRAI module : la simuler ferait
  // passer le test meme si elle divergeait de la regle du serveur.
  return { ...vrai, connecterEntreprise: vi.fn(), inscrireEntreprise: vi.fn() }
})

const { connecterEntreprise, inscrireEntreprise } = await import('@/api/matchmycv')
const connecter = vi.mocked(connecterEntreprise)
const inscrire = vi.mocked(inscrireEntreprise)

const COMPTE: Entreprise = { id: 42, email: 'contact@entreprise.tn', nom: 'Entreprise' }

afterEach(() => {
  vi.clearAllMocks()
})

function afficher(mode: 'connexion' | 'inscription', onConnexion = vi.fn()) {
  render(
    <MemoryRouter>
      <EspaceEntreprise mode={mode} onConnexion={onConnexion} />
    </MemoryRouter>,
  )
  return onConnexion
}

describe('l’espace entreprise', () => {
  it('le mot de passe est un champ de type password, jamais affiché', async () => {
    const { container } = render(
      <MemoryRouter>
        <EspaceEntreprise mode="connexion" onConnexion={vi.fn()} />
      </MemoryRouter>,
    )

    const champ = container.querySelector('input[type="password"]')
    expect(champ).not.toBeNull()
    await userEvent.type(champ as HTMLInputElement, 'motdepasse123')

    // Le mot de passe saisi n'apparait NULLE PART dans le texte rendu.
    expect(document.body.textContent).not.toContain('motdepasse123')
  })

  it('la connexion envoie l’adresse et le mot de passe, puis remonte le compte', async () => {
    connecter.mockResolvedValue(COMPTE)
    const onConnexion = afficher('connexion')

    await userEvent.type(screen.getByLabelText(/adresse électronique/i), 'contact@entreprise.tn')
    await userEvent.type(screen.getByLabelText(/mot de passe/i), 'motdepasse123')
    await userEvent.click(screen.getByRole('button', { name: /se connecter/i }))

    await waitFor(() => expect(onConnexion).toHaveBeenCalledWith(COMPTE))
    expect(connecter).toHaveBeenCalledWith({
      email: 'contact@entreprise.tn',
      motDePasse: 'motdepasse123',
    })
    // Et SURTOUT : la connexion n'envoie pas le nom. Il n'existe pas sur cet
    // ecran, et le serveur ne le demande pas.
    expect(inscrire).not.toHaveBeenCalled()
  })

  it('l’inscription demande le nom, la connexion ne le demande PAS', async () => {
    afficher('connexion')
    expect(screen.queryByLabelText(/nom de l’entreprise/i)).toBeNull()
  })

  it('l’inscription envoie les trois champs', async () => {
    inscrire.mockResolvedValue(COMPTE)
    const onConnexion = afficher('inscription')

    await userEvent.type(screen.getByLabelText(/nom de l’entreprise/i), 'Entreprise')
    await userEvent.type(screen.getByLabelText(/adresse électronique/i), 'contact@entreprise.tn')
    await userEvent.type(screen.getByLabelText(/mot de passe/i), 'motdepasse123')
    await userEvent.click(screen.getByRole('button', { name: /créer le compte/i }))

    await waitFor(() => expect(onConnexion).toHaveBeenCalledWith(COMPTE))
    expect(inscrire).toHaveBeenCalledWith({
      email: 'contact@entreprise.tn',
      motDePasse: 'motdepasse123',
      nom: 'Entreprise',
    })
  })

  /*
    LE TEST QUI COMPTE.

    Le serveur rend 401 avec un message INDIFFERENCIE. L'ecran l'affiche tel
    quel, et il ne doit surtout pas le completer : « adresse inconnue » ou
    « mot de passe incorrect » diraient ce que le serveur refuse de dire, et il
    suffirait d'essayer une adresse pour savoir si elle a un compte.
  */
  it('affiche le message de refus TEL QUEL, sans nommer le champ fautif', async () => {
    connecter.mockRejectedValue(new ErreurApi(401, 'Adresse ou mot de passe incorrect.'))
    afficher('connexion')

    await userEvent.type(screen.getByLabelText(/adresse électronique/i), 'inconnue@x.tn')
    await userEvent.type(screen.getByLabelText(/mot de passe/i), 'motdepasse123')
    await userEvent.click(screen.getByRole('button', { name: /se connecter/i }))

    expect(await screen.findByText(/adresse ou mot de passe incorrect/i)).toBeInTheDocument()
    // Le bloc d'erreur, et LUI SEUL : ailleurs sur la page, « aucun compte »
    // parle des candidates et n'a rien d'un aveu. C'est dans le message
    // d'echec qu'une precision serait une fuite.
    const alerte = within(screen.getByRole('alert'))
    expect(alerte.queryByText(/inconnue?|n’existe|introuvable|incorrecte? seulement/i)).toBeNull()
  })

  it('dit qu’un compte prouve la propriété et NON l’identité de l’entreprise', () => {
    afficher('inscription')

    // §31 : « publication sans verification de l'entreprise ». L'ecran ne doit
    // pas laisser croire a une verification qui n'a pas lieu (lecon de D-047).
    expect(document.body.textContent).toContain('pas une offre vérifiée')
    expect(document.body.textContent).toContain('empreinte BCrypt')
  })

  it('dit qu’aucun compte n’est demandé aux candidates', () => {
    afficher('connexion')

    // `textContent` plutot que `getByText` : la phrase vit dans un `<span>`
    // imbrique, donc plusieurs noeuds la contiennent et `getByText` refuse de
    // choisir. Ce qu'on verifie est que la page le DIT, pas ou elle le dit.
    expect(document.body.textContent).toContain('ne demandent aucun compte')
  })

  it('n’affiche AUCUN pourcentage : il n’y a pas de score sur cet écran', () => {
    afficher('inscription')

    expect(document.body.textContent).not.toContain('%')
  })
})

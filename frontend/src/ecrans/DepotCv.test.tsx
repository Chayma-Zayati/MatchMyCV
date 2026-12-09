import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { DepotCv } from './DepotCv'
import type { ConfigurationGelee } from '@/api/types'

/**
 * Les poids de ce fichier sont VOLONTAIREMENT faux.
 *
 * C'est tout l'intérêt : si l'interface affichait les vrais poids avec cette
 * configuration en entrée, c'est qu'elle les aurait écrits en dur quelque part
 * — le défaut que `GET /api/config` existe pour empêcher.
 */
const CONFIGURATION: ConfigurationGelee = {
  configVersion: 'configuration-de-test',
  seuilSemantique: 0.42,
  poids: { skills: 0.4, projects: 0.3, education: 0.2, global: 0.1 },
  modele: { nom: 'modele-de-test', revision: 'abc123' },
}

function pdf(nom: string, octets: number): File {
  const contenu = new Uint8Array(octets)
  contenu.set([0x25, 0x50, 0x44, 0x46]) // %PDF
  return new File([contenu], nom, { type: 'application/pdf' })
}

function pasUnPdf(nom: string): File {
  // Signature PNG : le nom et le type declares disent « PDF », seul le CONTENU
  // trahit le fichier. C'est pourquoi §27 veut la signature EN PLUS du type.
  const contenu = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0, 0, 0, 0])
  return new File([contenu], nom, { type: 'application/pdf' })
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe("l'écran de dépôt", () => {
  it('offre un vrai champ fichier, atteignable au clavier', () => {
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')
    expect(champ).not.toBeNull()
    // `sr-only` le masque visuellement ; `display: none` le retirerait de
    // l'ordre de tabulation, et le glisser-deposer seul n'est pas accessible.
    expect(champ).toHaveClass('sr-only')
    expect(champ).not.toHaveAttribute('hidden')
  })

  it('refuse un fichier de plus de 5 Mo sans appeler le serveur', async () => {
    const appel = vi.fn()
    vi.stubGlobal('fetch', appel)
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')!
    await userEvent.upload(champ, pdf('gros.pdf', 5 * 1024 * 1024 + 1))

    expect(await screen.findByRole('alert')).toHaveTextContent('5 Mo')
    expect(appel).not.toHaveBeenCalled()
  })

  it('refuse un fichier qui n’est pas un PDF, sur sa signature', async () => {
    const appel = vi.fn()
    vi.stubGlobal('fetch', appel)
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')!
    await userEvent.upload(champ, pasUnPdf('piege.pdf'))

    expect(await screen.findByRole('alert')).toHaveTextContent('PDF')
    expect(appel).not.toHaveBeenCalled()
  })

  it('n’envoie rien tant que le libellé n’est pas anonyme', async () => {
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')!
    await userEvent.upload(champ, pdf('cv.pdf', 1024))
    const bouton = screen.getByRole('button', { name: /analyser mon cv/i })
    expect(bouton).toBeEnabled()

    // §27 : le motif n'accepte ni espace ni accent, donc « Prenom Nom » est
    // refuse avant meme d'atteindre le serveur.
    const libelle = screen.getByLabelText(/libellé du cv/i)
    await userEvent.clear(libelle)
    await userEvent.type(libelle, 'Prenom Nom')

    expect(bouton).toBeDisabled()
    expect(libelle).toHaveAttribute('aria-invalid', 'true')
  })

  it('téléverse en multipart et rend le CV reçu', async () => {
    const recu = { id: 7, label: 'CV-01' }
    const appel = vi.fn().mockResolvedValue({
      ok: true,
      status: 201,
      json: async () => recu,
    })
    vi.stubGlobal('fetch', appel)
    const onDepose = vi.fn()
    render(<DepotCv configuration={CONFIGURATION} onDepose={onDepose} />)

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')!
    await userEvent.upload(champ, pdf('cv.pdf', 1024))
    await userEvent.click(screen.getByRole('button', { name: /analyser mon cv/i }))

    await waitFor(() => expect(onDepose).toHaveBeenCalledWith(recu))
    const [url, options] = appel.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/api/cvs')
    expect(options.body).toBeInstanceOf(FormData)
    // Le navigateur doit poser lui-meme la frontiere multipart.
    expect(options.headers).toBeUndefined()
  })

  it('affiche le message du serveur sur un refus du moteur', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 422,
        json: async () => ({
          status: 422,
          message: 'document probablement scanné ou inexploitable',
        }),
      }),
    )
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')!
    await userEvent.upload(champ, pdf('scanne.pdf', 1024))
    await userEvent.click(screen.getByRole('button', { name: /analyser mon cv/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'document probablement scanné ou inexploitable',
    )
  })
})

describe('la fenêtre « Comment le score est calculé »', () => {
  it('affiche les poids REÇUS, donc n’en écrit aucun en dur', () => {
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)

    // Les poids de la configuration de test, pas ceux du jeu B.
    expect(screen.getByText('40 %')).toBeInTheDocument()
    expect(screen.getByText('30 %')).toBeInTheDocument()
    expect(screen.getByText('20 %')).toBeInTheDocument()
    expect(screen.getByText('10 %')).toBeInTheDocument()

    // Si l'un de ces nombres apparaissait, c'est qu'un poids du jeu B serait
    // ecrit en dur quelque part dans le front.
    for (const enDur of ['70 %', '15 %', '5 %', '0,85']) {
      expect(screen.queryByText(enDur)).not.toBeInTheDocument()
    }
  })

  /*
    LE TEST QUI MANQUAIT, et il est ne d'une phrase fausse.

    « votre CV entier compare a l'offre entiere » s'est affichee dans cette
    fenetre jusqu'au 2026-12-09. §31 mesure depuis le 2026-12-05 que le modele
    tronque a 128 tokens : l'interface disait donc au jury le contraire de ce
    que le rapport ecrit, et aucun test ne tombait.

    Le controle porte sur le MOT, pas sur la phrase entiere : une reformulation
    future reste permise, mais pas celle qui reaffirmerait la comparaison
    complete.
  */
  it('ne pretend PAS comparer les textes entiers (§31 : 128 tokens)', () => {
    const { container } = render(
      <DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />,
    )
    const texte = container.textContent!.toLowerCase()

    for (const faux of ['cv entier', 'offre entiere', 'offre entière', 'textes entiers']) {
      expect(texte).not.toContain(faux)
    }

    // Et la phrase vraie est bien la : le nombre de mots lus est dit.
    expect(texte).toContain('128 premiers mots')
  })

  it('explique qu’un sous-score calibre peut PLAFONNER a 100 %', () => {
    const { container } = render(
      <DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />,
    )
    const texte = container.textContent!.toLowerCase()

    // Sans cette phrase, « 100 % » se lit « textes identiques ».
    expect(texte).toContain('haut de l’échelle observée')
  })

  it('n’affiche rien tant que la configuration n’est pas lue', () => {
    render(<DepotCv configuration={null} onDepose={vi.fn()} />)

    expect(screen.queryByText(/comment le score est calculé/i)).not.toBeInTheDocument()
  })

  it('n’affiche aucun niveau de maîtrise et aucun mot interdit', () => {
    const { container } = render(
      <DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />,
    )
    const texte = container.textContent!.toLowerCase()

    for (const interdit of [
      'non eligible',
      'non éligible',
      'candidature impossible',
      'vous ne pouvez pas postuler',
      'rejet',
    ]) {
      expect(texte).not.toContain(interdit)
    }
    // §13 : jamais « Java : 95 % ».
    expect(texte).toContain('aucun niveau de maîtrise')
  })
})

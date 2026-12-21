import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { DepotCv } from './DepotCv'
import type { ConfigurationGelee, Cv } from '@/api/types'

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

/** Une reponse de `POST /api/cvs` ayant la forme du DTO reel. */
function cvRecu(competences = 3): Cv {
  return {
    id: 7,
    label: 'CV-01',
    synthetic: false,
    createdAt: '2026-12-15T10:00:00Z',
    skills: Array.from({ length: competences }, (_, index) => ({
      canonicalId: `competence-${index}`,
      label: `Competence ${index}`,
      rawTerm: `Competence ${index}`,
      evidence: [],
    })),
    projects: [],
    education: [],
    warnings: [],
  } as unknown as Cv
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
    const recu = cvRecu()
    const appel = vi.fn().mockResolvedValue({
      ok: true,
      status: 201,
      json: async () => recu,
    })
    vi.stubGlobal('fetch', appel)
    const onDepose = vi.fn()
    render(
      <DepotCv
        configuration={CONFIGURATION}
        onDepose={onDepose}
        delaiConfirmation={0}
      />,
    )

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

describe('les états de la zone de dépôt', () => {
  /*
    LE CLIC SUR LA ZONE DOIT OUVRIR LE SÉLECTEUR DE FICHIERS.

    Ce test ne simule pas le clic : `jsdom` n'ouvre aucun sélecteur, et un
    `onClick` factice le satisferait. Il vérifie le MÉCANISME — la zone est un
    `<label>` dont le `for` désigne le vrai champ fichier, donc c'est le
    navigateur qui ouvre le sélecteur, et le clavier atteint la même commande.
    Un `<div onClick>` passerait un test de clic et échouerait ici, à juste
    titre.
  */
  it('est un label qui désigne le vrai champ fichier', () => {
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')!
    const zone = screen.getByText('Glissez votre CV ici').closest('label')
    expect(zone).not.toBeNull()
    expect(zone).toHaveAttribute('for', champ.id)
    expect(champ.id).not.toBe('')

    // Un element `sr-only` ne montre aucun anneau de focus : c'est la ZONE qui
    // le porte, et elle ne le peut que si le champ est son `peer`.
    expect(champ).toHaveClass('peer')
    expect(zone!.className).toContain('peer-focus-visible:')
  })

  /**
   * `fireEvent.dragLeave(zone, { relatedTarget })` NE TRANSPORTE PAS la cible :
   * `jsdom` n'implémente pas `DragEvent`, et l'init d'un `Event` ignore
   * `relatedTarget`. Sans cette construction, les deux tests de survol
   * passeraient pour la mauvaise raison — `contains(null)` étant faux, la
   * branche « sortie vers l'extérieur » serait prise dans les deux cas.
   */
  function sortirVers(zone: HTMLElement, cible: Node | null) {
    const evenement = new Event('dragleave', { bubbles: true })
    Object.defineProperty(evenement, 'relatedTarget', { value: cible })
    fireEvent(zone, evenement)
  }

  it('annonce « déposez votre fichier ici » pendant le survol, puis l’oublie', () => {
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)
    const zone = screen.getByText('Glissez votre CV ici').closest('label')!

    fireEvent.dragOver(zone)
    expect(screen.getByText(/déposez votre fichier ici/i)).toBeInTheDocument()

    // Sortir vers l'exterieur de la zone, et non vers l'un de ses enfants.
    sortirVers(zone, document.body)
    expect(screen.queryByText(/déposez votre fichier ici/i)).not.toBeInTheDocument()
  })

  it('passer d’un enfant à l’autre ne fait PAS clignoter le survol', () => {
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)
    const zone = screen.getByText('Glissez votre CV ici').closest('label')!

    fireEvent.dragOver(zone)
    const interieur = screen.getByText(/déposez votre fichier ici/i)
    // `dragleave` se declenche aussi vers un enfant : l'etat doit tenir.
    sortirVers(zone, interieur)

    expect(screen.getByText(/déposez votre fichier ici/i)).toBeInTheDocument()
  })

  it('le glisser-déposer est réellement fonctionnel', async () => {
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)
    const zone = screen.getByText('Glissez votre CV ici').closest('label')!

    fireEvent.drop(zone, { dataTransfer: { files: [pdf('depose.pdf', 2048)] } })

    // Le nom, le format et la taille : la carte du fichier choisi.
    expect(await screen.findByText('depose.pdf')).toBeInTheDocument()
    expect(screen.getByText(/pdf · 2,0 ko/i)).toBeInTheDocument()
  })

  it('un fichier refusé par glisser-déposer n’atteint pas le serveur', async () => {
    const appel = vi.fn()
    vi.stubGlobal('fetch', appel)
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)
    const zone = screen.getByText('Glissez votre CV ici').closest('label')!

    fireEvent.drop(zone, { dataTransfer: { files: [pasUnPdf('piege.pdf')] } })

    expect(await screen.findByRole('alert')).toHaveTextContent('PDF')
    expect(appel).not.toHaveBeenCalled()
  })

  it('« retirer le fichier » rend la zone à son état initial', async () => {
    render(<DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />)

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')!
    await userEvent.upload(champ, pdf('cv.pdf', 1024))
    expect(screen.getByText('cv.pdf')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /retirer le fichier/i }))

    expect(screen.getByText('Glissez votre CV ici')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /analyser mon cv/i })).toBeDisabled()
    // Sans la remise a zero, redeposer le MEME fichier ne declencherait aucun
    // `change` et la zone resterait vide.
    expect(champ.value).toBe('')
  })

  /*
    AUCUN POURCENTAGE PENDANT L'ENVOI, et c'est la moitié qui compte.

    `POST /api/cvs` ne renvoie aucun état d'avancement — mesuré le 2026-12-15 :
    0,059 s à 0,158 s pour un dépôt complet. Une barre graduée serait donc un
    nombre inventé (§0.2), la faute que D-047 a déjà coûté une fois. Le test
    vérifie qu'une barre existe ET qu'aucun chiffre ne l'accompagne.
  */
  it('montre une barre INDÉTERMINÉE, sans aucun pourcentage', async () => {
    let terminer: (valeur: unknown) => void = () => {}
    const attente = new Promise((resoudre) => {
      terminer = resoudre
    })
    vi.stubGlobal('fetch', vi.fn().mockReturnValue(attente))
    const { container } = render(
      <DepotCv configuration={CONFIGURATION} onDepose={vi.fn()} />,
    )

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')!
    await userEvent.upload(champ, pdf('cv.pdf', 1024))
    await userEvent.click(screen.getByRole('button', { name: /analyser mon cv/i }))

    const barre = await waitFor(() => {
      const trouvee = container.querySelector('.anime-indetermine')
      expect(trouvee).not.toBeNull()
      return trouvee!
    })
    // Une barre indeterminee n'a pas de valeur : lui donner `progressbar`
    // promettrait un avancement qu'aucune API ne fournit.
    expect(barre.closest('[role="progressbar"]')).toBeNull()

    const zone = screen.getByText('Analyse en cours').closest('label')!
    expect(zone.textContent).not.toMatch(/\d\s*%/)
    expect(screen.getByRole('status')).toHaveTextContent(/extraction du texte/i)
    // Et surtout : aucune duree promise, la mesure la dementirait.
    expect(zone.textContent).not.toMatch(/secondes?/i)

    terminer({ ok: true, status: 201, json: async () => cvRecu() })
  })

  /*
    LES ÉTAPES SUIVENT L'APPEL, PAS UNE HORLOGE.

    Les trois premières appartiennent à `POST /api/cvs` et passent « en cours »
    ensemble ; les deux dernières appartiennent au classement, qui n'a pas
    encore été demandé, donc elles restent en attente. Un `setTimeout` qui les
    ferait défiler l'une après l'autre donnerait le même dessin et
    affirmerait un avancement que le serveur ne transmet pas.
  */
  it('fait suivre aux étapes l’appel réel, sans en avancer aucune d’avance', async () => {
    let terminer: (valeur: unknown) => void = () => {}
    const attente = new Promise((resoudre) => {
      terminer = resoudre
    })
    vi.stubGlobal('fetch', vi.fn().mockReturnValue(attente))
    render(
      <DepotCv
        configuration={CONFIGURATION}
        onDepose={vi.fn()}
        delaiConfirmation={10_000}
      />,
    )

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')!
    await userEvent.upload(champ, pdf('cv.pdf', 1024))
    await userEvent.click(screen.getByRole('button', { name: /analyser mon cv/i }))

    const enVol = await screen.findByRole('list', { name: /étapes du traitement/i })
    const etapes = within(enVol).getAllByRole('listitem')
    expect(etapes[0]).toHaveTextContent('Lecture du document — en cours')
    expect(etapes[2]).toHaveTextContent('Projets et formation — en cours')
    // Le classement n'a meme pas ete demande.
    expect(etapes[3]).toHaveTextContent('Calcul des similarités — en attente')
    expect(etapes[4]).toHaveTextContent('Classement des résultats — en attente')

    terminer({ ok: true, status: 201, json: async () => cvRecu(19) })

    // Les trois se terminent ENSEMBLE, avec les nombres de la reponse.
    await waitFor(() =>
      expect(within(enVol).getAllByRole('listitem')[1]).toHaveTextContent(
        '19 compétences reconnues',
      ),
    )
    expect(within(enVol).getAllByRole('listitem')[0]).toHaveTextContent('terminée')
    expect(within(enVol).getAllByRole('listitem')[3]).toHaveTextContent('en attente')
  })

  it('confirme avec le NOMBRE RÉEL de compétences avant de passer à « Mon CV »', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        status: 201,
        json: async () => cvRecu(19),
      }),
    )
    const onDepose = vi.fn()
    render(
      <DepotCv
        configuration={CONFIGURATION}
        onDepose={onDepose}
        delaiConfirmation={10_000}
      />,
    )

    const champ = document.querySelector<HTMLInputElement>('input[type="file"]')!
    await userEvent.upload(champ, pdf('cv.pdf', 1024))
    await userEvent.click(screen.getByRole('button', { name: /analyser mon cv/i }))

    expect(await screen.findByText('CV analysé')).toBeInTheDocument()
    // Le nombre vient de la REPONSE, pas d'un reglage d'affichage.
    expect(screen.getByRole('status')).toHaveTextContent(
      '19 compétences reconnues',
    )
    // La confirmation tient : elle porte une information, donc elle se lit.
    expect(onDepose).not.toHaveBeenCalled()
  })
})

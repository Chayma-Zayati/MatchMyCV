import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import {
  ETAPES_PIPELINE,
  EtapesTraitement,
  accord,
  type CleEtape,
  type DetailEtape,
} from './EtapesTraitement'

/**
 * Ce composant n'a le droit d'affirmer que ce qu'une réponse du serveur a
 * confirmé. Les tests portent donc moins sur son apparence que sur ce qu'il
 * refuse de dire : aucun pourcentage, aucune coche sans confirmation, et
 * aucune désignation d'une étape active unique quand l'appel n'en distingue
 * pas.
 */

type Entree = Partial<Record<CleEtape, DetailEtape>>

function etats(entree: Entree): Record<CleEtape, DetailEtape> {
  const complet = {} as Record<CleEtape, DetailEtape>
  for (const { cle } of ETAPES_PIPELINE) {
    complet[cle] = entree[cle] ?? { etat: 'attente' }
  }
  return complet
}

/** L'état du dépôt en vol : trois étapes actives ensemble, deux en attente. */
const DEPOT_EN_VOL = etats({
  lecture: { etat: 'en-cours' },
  competences: { etat: 'en-cours' },
  sections: { etat: 'en-cours' },
})

/** L'état du classement en vol : le CV est confirmé, le calcul est en cours. */
const CLASSEMENT_EN_VOL = etats({
  lecture: { etat: 'fait', confirmation: 'CV CV-07 déposé.' },
  competences: { etat: 'fait', confirmation: '19 compétences reconnues.' },
  sections: { etat: 'fait', confirmation: '2 projets, 1 formation.' },
  similarites: { etat: 'en-cours' },
  classement: { etat: 'en-cours' },
})

describe('les étapes du traitement', () => {
  it('liste les cinq étapes de §7, dans l’ordre', () => {
    render(<EtapesTraitement etats={etats({})} />)

    const items = screen.getAllByRole('listitem')
    expect(items).toHaveLength(5)
    items.forEach((item, index) => {
      expect(item).toHaveTextContent(ETAPES_PIPELINE[index].titre)
    })
  })

  /*
    LA RÈGLE PRINCIPALE, ET ELLE EST TESTÉE DANS LES DEUX ÉTATS.

    Aucun des trois appels ne transmet d'avancement : ni `POST /api/cvs`, ni
    `POST /api/matches`, ni `POST /api/analyses`. Un pourcentage affiché ici
    serait donc inventé — §0.2, et la faute que D-047 a déjà coûté une fois.
  */
  it('n’affiche AUCUN pourcentage, dans aucun état', () => {
    for (const cas of [etats({}), DEPOT_EN_VOL, CLASSEMENT_EN_VOL]) {
      const { container, unmount } = render(<EtapesTraitement etats={cas} />)
      expect(container.textContent).not.toMatch(/%/)
      expect(container.textContent).not.toMatch(/\d+\s*(sur|\/)\s*5/)
      unmount()
    }
  })

  /*
    PLUSIEURS ÉTAPES PEUVENT ÊTRE ACTIVES EN MÊME TEMPS, et c'est exact.

    `POST /api/cvs` couvre les trois premières et ne dit pas laquelle tourne.
    En désigner une seule afficherait un ordre d'exécution qu'on ne mesure
    pas — c'est la version « étapes » du pourcentage inventé.
  */
  it('marque les trois étapes d’un même appel actives ENSEMBLE', () => {
    render(<EtapesTraitement etats={DEPOT_EN_VOL} />)

    const actives = screen
      .getAllByRole('listitem')
      .filter((item) => item.getAttribute('aria-current') === 'step')

    expect(actives).toHaveLength(3)
    expect(actives[0]).toHaveTextContent('Lecture du document')
    expect(actives[2]).toHaveTextContent('Projets et formation')
  })

  it('n’annonce une étape terminée QUE si l’appel a répondu', () => {
    render(<EtapesTraitement etats={DEPOT_EN_VOL} />)

    const items = screen.getAllByRole('listitem')
    // Les trois en vol ne sont pas terminees...
    for (const index of [0, 1, 2]) {
      expect(items[index]).toHaveTextContent('en cours')
      expect(items[index]).not.toHaveTextContent('terminée')
    }
    // ...et les deux du classement ne sont meme pas commencees.
    for (const index of [3, 4]) {
      expect(items[index]).toHaveTextContent('en attente')
      expect(items[index]).not.toHaveAttribute('aria-current')
    }
  })

  it('porte les confirmations REÇUES sous les étapes terminées', () => {
    render(<EtapesTraitement etats={CLASSEMENT_EN_VOL} />)

    const items = screen.getAllByRole('listitem')
    expect(items[1]).toHaveTextContent('19 compétences reconnues.')
    expect(items[2]).toHaveTextContent('2 projets, 1 formation.')
    // Une etape en cours n'a rien a confirmer.
    expect(items[3]).toHaveTextContent('Calcul des similarités — en cours')
  })

  /*
    LA LIGNE DE PROGRESSION NE SE REMPLIT QU'ENTRE DEUX FAITS.

    Elle n'a aucune valeur propre : chaque segment relit l'état de l'étape
    qu'il quitte. C'est ce qui l'empêche de mentir, et c'est cela qu'on
    vérifie — un segment coloré par étape terminée, pas un de plus.
  */
  it('ne colore un segment de la ligne qu’en sortie d’une étape terminée', () => {
    const { container } = render(<EtapesTraitement etats={CLASSEMENT_EN_VOL} />)

    const segments = container.querySelectorAll('li > span[aria-hidden="true"]')
    // Quatre segments pour cinq etapes : le dernier n'en porte pas.
    expect(segments).toHaveLength(4)

    const colores = [...segments].filter((s) => s.className.includes('bg-exact'))
    // Trois etapes terminees -> trois segments colores. Le quatrieme relie
    // deux etapes en cours : il reste neutre.
    expect(colores).toHaveLength(3)
    expect(segments[3].className).toContain('bg-border')
  })

  it('donne à chaque état un MOT, pas seulement une couleur', () => {
    render(<EtapesTraitement etats={CLASSEMENT_EN_VOL} />)

    const items = screen.getAllByRole('listitem')
    expect(items[0]).toHaveTextContent('terminée')
    expect(items[3]).toHaveTextContent('en cours')

    const attente = render(<EtapesTraitement etats={etats({})} />)
    expect(within(attente.container).getAllByRole('listitem')[0]).toHaveTextContent(
      'en attente',
    )
  })

  it('rend la note qui dit ce que le serveur NE transmet PAS', () => {
    render(
      <EtapesTraitement
        etats={DEPOT_EN_VOL}
        note="Le serveur ne dit pas laquelle est en cours."
      />,
    )

    expect(
      screen.getByText(/le serveur ne dit pas laquelle est en cours/i),
    ).toBeInTheDocument()
  })
})

describe("l'accord des libellés", () => {
  it('accorde au lieu d’écrire « (s) »', () => {
    expect(accord(0, 'projet', 'projets')).toBe('0 projets')
    expect(accord(1, 'projet', 'projets')).toBe('1 projet')
    expect(accord(19, 'projet', 'projets')).toBe('19 projets')
  })
})

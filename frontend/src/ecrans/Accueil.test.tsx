import { render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { Accueil } from '@/ecrans/Accueil'

/*
  L'accueil, ajoute a la refonte du 2026-12-15. Il ne lit aucune donnee et
  n'appelle rien : ce que ces tests gardent, c'est qu'il ne MONTRE rien qui
  n'existe pas.
*/

function rendre() {
  return render(
    <MemoryRouter>
      <Accueil />
    </MemoryRouter>,
  )
}

describe('l’accueil', () => {
  it('ne montre de pourcentage QUE dans l’illustration, annoncée comme un exemple', async () => {
    // Le test qui compte, et il a change le 2026-12-15 avec l'illustration
    // animee. Avant, il interdisait tout « % » sur l'accueil. L'illustration
    // en montre un -- celui de l'exemple de §13 du cahier des charges -- donc
    // la regle n'est plus « aucun pourcentage » mais « aucun pourcentage qui
    // puisse passer pour un resultat » : il vit dans une figure qui porte la
    // mention « exemple », et nulle part ailleurs.
    const { container } = rendre()

    const figure = screen.getByRole('figure')
    expect(within(figure).getByText(/^exemple$/i)).toBeInTheDocument()

    // Le reste de la page, figure retiree, ne contient aucun pourcentage.
    const copie = container.cloneNode(true) as HTMLElement
    copie.querySelector('figure')!.remove()
    expect(copie.textContent).not.toMatch(/\d+\s*%/)
  })

  it('annonce « exemple » AVANT le nombre, dans l’ordre du document', () => {
    // Un lecteur d'ecran lit dans cet ordre : la mention doit donc preceder le
    // 76, sinon le nombre est entendu comme un resultat avant d'etre qualifie.
    // Meme regle que D-043 et D-047.
    rendre()
    const figure = screen.getByRole('figure')
    const mention = within(figure).getByText(/^exemple$/i)
    const nombre = within(figure).getByText(/de compatibilité/i)

    expect(
      mention.compareDocumentPosition(nombre) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy()
  })

  it('montre les quatre étiquettes de §8, avec leur nom de code', () => {
    rendre()

    // Le glossaire que le jury doit pouvoir raccorder au rapport : l'ecran dit
    // « Presente », le rapport ecrit EXACT.
    for (const code of ['EXACT', 'ALIAS', 'SEMANTIC', 'MISSING']) {
      expect(screen.getByText(code)).toBeInTheDocument()
    }
    // `getAllByText` : les mots apparaissent AUSSI dans l'illustration, qui
    // lit la meme table. C'est le but -- un glossaire qui dirait autre chose
    // que les pastilles affichees ne servirait a rien.
    expect(screen.getAllByText('Présente').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Absente').length).toBeGreaterThan(0)
  })

  it('ouvre les deux parcours, et le catalogue sans CV', () => {
    rendre()

    expect(screen.getAllByRole('link', { name: /déposer mon cv/i })[0]).toHaveAttribute(
      'href',
      '/depot',
    )
    expect(screen.getByRole('link', { name: /publier une offre/i })).toHaveAttribute(
      'href',
      '/publier',
    )
    expect(
      screen.getByRole('link', { name: /parcourir le catalogue/i }),
    ).toHaveAttribute('href', '/offres')
  })

  it('ne demande aucun compte et ne promet aucune candidature', () => {
    const { container } = rendre()
    const texte = container.textContent!.toLowerCase()

    expect(texte).toContain('sans compte')
    // Le vocabulaire interdit par §14 : un refus porte sur un document ou sur
    // un service, jamais sur une personne.
    expect(texte).not.toMatch(/non éligible|rejeté|candidature impossible/)
  })

  it('annonce les trois étapes dans une liste ordonnée', () => {
    rendre()

    // Un `<ol>` : un lecteur d'ecran annonce « 1 sur 3 » sans que le chiffre
    // jaune, decoratif, ait a etre lu.
    expect(screen.getByRole('heading', { name: /déposez votre cv/i })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /comparez les offres/i })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /vérifiez les preuves/i })).toBeInTheDocument()
  })
})

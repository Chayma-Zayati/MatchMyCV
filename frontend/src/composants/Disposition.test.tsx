import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { Disposition } from '@/composants/Disposition'
import type { Entreprise } from '@/api/types'

/** Un compte entreprise connecté, tel que `GET /api/companies/me` le rend. */
const COMPTE: Entreprise = { id: 7, email: 'rh@societe.tn', nom: 'Société' }

/*
  Le cadre, apres la refonte du 2026-12-15 : barre HORIZONTALE en haut, pied de
  page d'encre. Les tests ne gardent pas la mise en page -- elle changera
  encore -- mais les quatre proprietes qui ont une moitie fonctionnelle :

  1. les deux publics sont separes (candidate / entreprise, D-050) ;
  2. une entree qui exige un CV est DESACTIVEE, jamais masquee ;
  3. sur petit ecran, le tiroir s'ouvre AU CLAVIER -- une navigation qu'on peut
     fermer sans pouvoir la rouvrir enfermerait une personne au clavier ;
  4. la version de configuration affichee est celle RECUE (§13).
*/

function rendre(cvCharge = true, entreprise: Entreprise | null = null) {
  return render(
    <MemoryRouter initialEntries={['/classement']}>
      <Routes>
        <Route
          element={
            <Disposition
              cvCharge={cvCharge}
              nombreOffres={7}
              versionConfiguration="frozen-v1"
              entreprise={entreprise}
              onDeconnexion={() => {}}
            />
          }
        >
          <Route path="/classement" element={<h1>Contenu de l’écran</h1>} />
          <Route path="/offres" element={<h1>Catalogue</h1>} />
        </Route>
      </Routes>
    </MemoryRouter>,
  )
}

const navigation = () => screen.getByRole('navigation', { name: /navigation principale/i })
const tiroir = () => screen.queryByRole('navigation', { name: /menu de navigation/i })

describe('la barre reste atteignable pendant qu’on défile', () => {
  it('est collée en haut de la fenêtre', () => {
    rendre()

    // `sticky top-0` : le classement fait sept cartes et le panneau de detail
    // est long, donc une barre qui defile disparait des qu'on descend.
    const classes = screen.getByRole('banner').className
    expect(classes).toContain('sticky')
    expect(classes).toContain('top-0')
  })
})

describe('les deux publics sont séparés', () => {
  it('ne mêle pas « Publier une offre » au parcours candidate', () => {
    rendre()

    // La separation n'est pas decorative : « Publier une offre » est le seul
    // ecran destine a une entreprise (D-050), et une liste unique le ferait
    // voisiner avec « Mon CV » sans qu'on voie qu'il s'agit d'un autre
    // parcours.
    expect(
      within(navigation()).queryByRole('link', { name: /publier une offre/i }),
    ).toBeNull()

    const entreprise = screen.getByRole('group', { name: /espace entreprise/i })
    expect(
      within(entreprise).getByRole('link', { name: /publier une offre/i }),
    ).toBeInTheDocument()
  })

  it('n’exige aucun CV pour le catalogue ni pour la publication', () => {
    rendre(false)

    expect(screen.getByRole('link', { name: /catalogue/i })).not.toHaveAttribute(
      'aria-disabled',
    )
    expect(
      screen.getByRole('link', { name: /publier une offre/i }),
    ).not.toHaveAttribute('aria-disabled')
  })
})

describe('le tiroir des petits écrans', () => {
  it('n’est pas monté tant qu’il est fermé', () => {
    rendre()

    // Monte-mais-masque-en-CSS, il garderait ses liens dans l'ordre de
    // tabulation : le clavier traverserait une navigation invisible.
    expect(tiroir()).toBeNull()
    expect(screen.getByRole('button', { name: /ouvrir le menu/i })).toHaveAttribute(
      'aria-expanded',
      'false',
    )
  })

  it('s’ouvre, annonce son état, et porte les deux parcours', async () => {
    rendre()

    await userEvent.click(screen.getByRole('button', { name: /ouvrir le menu/i }))

    const ouvert = tiroir()!
    expect(ouvert).toBeInTheDocument()
    expect(within(ouvert).getByRole('link', { name: 'Mon CV' })).toBeInTheDocument()
    expect(
      within(ouvert).getByRole('link', { name: /publier une offre/i }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /fermer le menu/i })).toHaveAttribute(
      'aria-expanded',
      'true',
    )
  })

  it('s’ouvre AU CLAVIER : le bouton suit le dernier lien de la barre', async () => {
    // Le test qui compte. Un bouton d'ouverture hors de l'ordre de tabulation
    // enfermerait une personne au clavier dans un ecran sans navigation.
    // On part du DERNIER element focusable de la barre et on tabule une fois :
    // balayer toute la page a coups de `tab()` prendrait des minutes.
    rendre()
    // Le DERNIER lien du groupe entreprise. Depuis D-052, « Publier une offre »
    // n'est plus le dernier : « Se connecter » le suit, et partir de l'ancien
    // ferait passer ce test pour la mauvaise raison -- il tabulerait vers un
    // lien, pas vers le bouton.
    screen.getByRole('link', { name: /se connecter/i }).focus()

    await userEvent.tab()

    const bouton = screen.getByRole('button', { name: /ouvrir le menu/i })
    expect(bouton).toHaveFocus()

    await userEvent.keyboard('{Enter}')
    expect(tiroir()).toBeInTheDocument()
  })

  it('se referme quand on navigue', async () => {
    rendre()
    await userEvent.click(screen.getByRole('button', { name: /ouvrir le menu/i }))

    await userEvent.click(within(tiroir()!).getByRole('link', { name: /catalogue/i }))

    // Sans cela, le tiroir resterait ouvert par-dessus l'ecran qu'on vient
    // d'ouvrir -- et sur telephone il couvre justement son titre.
    expect(tiroir()).toBeNull()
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
    expect(screen.getByRole('link', { name: /déposer mon cv/i })).not.toHaveAttribute(
      'aria-disabled',
    )
  })

  it('n’empêche pas le contenu de s’afficher', () => {
    rendre()

    expect(screen.getByRole('heading', { name: /contenu de l’écran/i })).toBeVisible()
  })
})

describe("l'entrée courante", () => {
  /*
    L'ÉTAT COURANT EST ANNONCÉ, PAS SEULEMENT DESSINÉ.

    Le fond jaune et la barre sous l'entrée ne disent rien à un lecteur
    d'écran. `NavLink` pose `aria-current="page"` sur l'entrée de la route
    affichée, et c'est ce signal-là qui doit exister — les deux autres
    l'appuient.
  */
  it('porte `aria-current` sur l’entrée de la route affichée, et sur elle seule', () => {
    rendre()

    const courantes = within(navigation())
      .getAllByRole('link')
      .filter((lien) => lien.getAttribute('aria-current') === 'page')

    expect(courantes).toHaveLength(1)
    expect(courantes[0]).toHaveTextContent('Classement')
  })

  /*
    L'INDICATEUR NE PEUT PAS RETARDER UNE NAVIGATION, et c'est sa forme qui le
    garantit. Un indicateur qui GLISSE d'une entrée à l'autre devrait mesurer
    la position des liens après chaque changement de route ; celui-ci est une
    barre propre à chaque entrée, ouverte par `scale-x` en CSS. Le test vérifie
    qu'il y en a exactement un d'actif : s'il était unique et déplacé, il
    faudrait du JavaScript pour le placer.
  */
  it('n’affiche son indicateur que sur l’entrée courante', () => {
    const { container } = rendre()

    expect(container.querySelectorAll('[data-indicateur="actif"]')).toHaveLength(1)
    const actif = container.querySelector('[data-indicateur="actif"]')!
    expect(actif.closest('a')).toHaveTextContent('Classement')
    // Decoratif : l'information est portee par `aria-current`.
    expect(actif).toHaveAttribute('aria-hidden', 'true')
  })

  it('suit la route quand on navigue, sans rien demander au réseau', async () => {
    const { container } = rendre()

    await userEvent.click(within(navigation()).getByRole('link', { name: /catalogue/i }))

    const actif = container.querySelector('[data-indicateur="actif"]')!
    expect(actif.closest('a')).toHaveTextContent('Catalogue')
    expect(container.querySelectorAll('[data-indicateur="actif"]')).toHaveLength(1)
  })

  it('ne marque pas comme courante une entrée désactivée', () => {
    // Sans CV, « Classement » est desactive : il ne doit porter ni indicateur
    // ni fond actif, meme si la route affichee est la sienne.
    const { container } = rendre(false)

    expect(container.querySelectorAll('[data-indicateur="actif"]')).toHaveLength(0)
  })
})

describe('les icônes de la navigation', () => {
  /*
    UNE ICÔNE N'EST JAMAIS SEULE. WCAG 1.4.1 vaut aussi pour les pictogrammes :
    chaque entrée écrit son libellé, et l'icône est `aria-hidden`. Une barre
    d'icônes seules serait illisible pour qui ne les connaît pas — et c'est
    souvent la première visite.
  */
  it('écrit toujours le libellé à côté de l’icône', () => {
    rendre()

    /*
      Le texte des cinq entrées, dans l'ordre. Comparé en bloc plutôt
      qu'entrée par entrée : « Mon CV » est contenu dans « Déposer mon CV », et
      « Classement » porte la pastille du nombre d'offres — deux pièges qu'un
      `getByRole` par nom traverse mal. Cette ligne pose aussi l'ordre du
      parcours, qui est celui dans lequel on le suit.
    */
    expect(within(navigation()).getAllByRole('link').map((l) => l.textContent)).toEqual([
      'Catalogue',
      'Déposer mon CV',
      'Classement7',
      'Mon CV',
      'Analyser une offre',
    ])

    // Et aucune icone n'est exposee aux outils d'assistance.
    for (const svg of navigation().querySelectorAll('svg')) {
      expect(svg.closest('[aria-hidden="true"]') ?? svg).toHaveAttribute(
        'aria-hidden',
        'true',
      )
    }
  })
})

/*
  CONNECTÉE EN TANT QU'ENTREPRISE, LA BARRE NE MONTRE PLUS LE PARCOURS
  CANDIDATE (demande de l'etudiante du 2026-12-26).

  La propriete testee n'est pas « il manque des liens » mais « il reste
  exactement ceux qui ont un sens pour ce public » : le catalogue, ou l'on
  verifie que son offre est bien publiee, et le groupe entreprise. Comparer la
  liste EN BLOC est ce qui rend le test utile -- verifier l'absence de
  « Classement » laisserait passer un depot de CV oublie dans la barre.
*/
describe('la barre s’adresse au public connecté', () => {
  it('retire le parcours candidate quand une entreprise est connectée', () => {
    rendre(true, COMPTE)

    expect(within(navigation()).getAllByRole('link').map((l) => l.textContent)).toEqual([
      'Catalogue',
    ])

    // Et ce qui sert a publier reste atteignable, compte compris.
    const entreprise = screen.getByRole('group', { name: /espace entreprise/i })
    expect(
      within(entreprise).getByRole('link', { name: /publier une offre/i }),
    ).toBeInTheDocument()
    expect(within(entreprise).getByText('Société')).toBeInTheDocument()
  })

  it('garde le parcours candidate entier tant qu’aucun compte n’est connecté', () => {
    // La moitie qui empeche la regle de deborder : sans session, rien ne
    // change, et le parcours candidate reste accessible SANS COMPTE (§17.2).
    rendre(true, null)

    expect(within(navigation()).getAllByRole('link')).toHaveLength(5)
  })
})

import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useCompteur } from './useCompteur'

/**
 * LE SEUL ENDROIT QUI EXERCICE LE CHEMIN ANIMÉ, et c'est voulu.
 *
 * `src/test/setup.ts` éteint les animations par défaut dans les tests : sans
 * cela, toute assertion sur un score dépendrait d'une horloge. Le revers est
 * qu'aucun test d'écran ne parcourt plus la boucle d'animation — or c'est
 * exactement elle qui portait le compteur à **−621 928** le 2026-12-15, et
 * c'est un test qui l'a trouvé. Ce fichier rend donc la préférence
 * **explicite**, dans les deux sens.
 *
 * Ce qu'il vérifie n'est pas que ça bouge joliment, mais que **le nombre du
 * moteur est celui qui reste affiché** : la dernière image porte exactement la
 * cible, jamais une valeur approchée, et aucune image intermédiaire ne la
 * dépasse.
 */

function reglerPreference(reduites: boolean) {
  vi.stubGlobal('matchMedia', (requete: string) => ({
    matches: reduites && requete.includes('prefers-reduced-motion'),
    media: requete,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => false,
  }))
}

/** Rend la valeur du compteur, et garde trace de toutes celles qu'il a prises. */
function Sonde({ cible, duree, vues }: { cible: number; duree: number; vues: number[] }) {
  const valeur = useCompteur(cible, duree)
  vues.push(valeur)
  return <output>{valeur}</output>
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('le compteur', () => {
  it('part de zéro et arrive EXACTEMENT sur la valeur du moteur', async () => {
    reglerPreference(false)
    const vues: number[] = []
    render(<Sonde cible={76} duree={30} vues={vues} />)

    // Premiere image : zero, et surtout pas la valeur finale.
    expect(vues[0]).toBe(0)

    await waitFor(() => expect(screen.getByText('76')).toBeInTheDocument())

    // La derniere valeur est la cible, au nombre pres -- pas « environ 76 ».
    expect(vues.at(-1)).toBe(76)
  })

  /*
    LA RÉGRESSION DU 2026-12-15, et elle ne se voit QUE dans ce genre de test.

    Le départ était pris avec `performance.now()` puis comparé à l'horodatage
    de `requestAnimationFrame`, dont l'origine peut différer. En `jsdom`
    l'écart donnait −621 928 ; dans un navigateur les deux horloges coïncident,
    donc le défaut y serait resté invisible.
  */
  it('ne descend jamais sous zéro ni au-dessus de la cible', async () => {
    reglerPreference(false)
    const vues: number[] = []
    render(<Sonde cible={49} duree={30} vues={vues} />)

    await waitFor(() => expect(screen.getByText('49')).toBeInTheDocument())

    for (const valeur of vues) {
      expect(valeur).toBeGreaterThanOrEqual(0)
      expect(valeur).toBeLessThanOrEqual(49)
    }
  })

  it('progresse, au lieu de sauter d’un coup à la fin', async () => {
    reglerPreference(false)
    const vues: number[] = []
    render(<Sonde cible={100} duree={60} vues={vues} />)

    await waitFor(() => expect(screen.getByText('100')).toBeInTheDocument())

    // Au moins une valeur strictement entre les deux bornes : sans cela, le
    // « compteur » ne serait qu'un affichage differe.
    expect(vues.some((v) => v > 0 && v < 100)).toBe(true)
  })

  it('affiche la valeur finale D’EMBLÉE quand les animations sont réduites', () => {
    reglerPreference(true)
    const vues: number[] = []
    render(<Sonde cible={76} duree={5_000} vues={vues} />)

    // Des la premiere image, et sans attendre : une animation raccourcie
    // resterait une animation.
    expect(vues[0]).toBe(76)
    expect(screen.getByText('76')).toBeInTheDocument()
  })

  it('suit une cible qui change, animations réduites comprises', () => {
    reglerPreference(true)
    const vues: number[] = []
    const { rerender } = render(<Sonde cible={48} duree={5_000} vues={vues} />)
    expect(screen.getByText('48')).toBeInTheDocument()

    // Cas reel : la meme offre collee analysee une seconde fois avec un
    // domaine, donc un autre score (D-043 : 43 % sans domaine, 48 % avec).
    rerender(<Sonde cible={43} duree={5_000} vues={vues} />)
    expect(screen.getByText('43')).toBeInTheDocument()
  })

  it('n’explose pas si `matchMedia` n’existe pas', () => {
    vi.stubGlobal('matchMedia', undefined)
    const vues: number[] = []
    expect(() => render(<Sonde cible={12} duree={30} vues={vues} />)).not.toThrow()
  })
})

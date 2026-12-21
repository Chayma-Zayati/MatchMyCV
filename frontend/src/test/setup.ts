import '@testing-library/jest-dom/vitest'

/**
 * LES ANIMATIONS SONT ÉTEINTES PAR DÉFAUT DANS LES TESTS, ET C'EST UN CHOIX.
 *
 * `jsdom` rend `matchMedia('(prefers-reduced-motion: reduce)').matches` faux :
 * sans cette ligne, tout compteur de score partirait de 0 dans chaque test, et
 * une assertion aussi simple que « la carte affiche 49 % » dépendrait d'une
 * horloge. Un test qui attend une animation est un test lent et instable, et
 * on en a déjà un d'instable (l'aléa Vitest de `frontend/README.md`).
 *
 * L'environnement de test se comporte donc comme une personne qui a demandé
 * qu'il ne se passe rien : les valeurs finales sont affichées d'emblée.
 *
 * **CE QUE CELA NE DOIT PAS DEVENIR** : une façon de ne jamais exercer le
 * chemin animé. C'est précisément ce chemin qui portait le compteur à
 * −621 928, trouvé par un test et par rien d'autre. Les tests qui s'en
 * occupent — `useCompteur.test.tsx`, `IllustrationHero.test.tsx` — rendent la
 * préférence explicite par `vi.stubGlobal`, dans les DEUX sens. C'est leur
 * travail, et ce n'est celui d'aucun test d'écran.
 *
 * Défini par `Object.defineProperty` et non par `vi.stubGlobal` : un
 * `vi.unstubAllGlobals()` dans un `afterEach` rétablit alors cette valeur-ci,
 * et non celle de `jsdom`.
 */
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  configurable: true,
  value: (requete: string) => ({
    matches: requete.includes('prefers-reduced-motion'),
    media: requete,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => false,
  }),
})

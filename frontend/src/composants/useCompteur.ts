import { useEffect, useRef, useState } from 'react'

/**
 * LE COMPTEUR, ET LA VALEUR QU'IL N'A PAS LE DROIT DE CHANGER.
 *
 * Il fait défiler l'affichage de 0 jusqu'à `cible`, et `cible` est la valeur
 * rendue par le moteur. Il n'arrondit pas, n'extrapole pas, ne lisse pas la
 * valeur finale : la dernière image porte exactement `cible`, et c'est la
 * seule garantie qui compte — le score affiché doit être celui du rapport.
 *
 * Il vivait dans `IllustrationHero.tsx`. Il en est sorti le 2026-12-15, quand
 * le score des cartes, du panneau de détail et de l'offre collée a dû compter
 * lui aussi : quatre copies d'une boucle d'animation finissent par diverger,
 * et celle-ci portait déjà un correctif qu'il aurait fallu recopier.
 *
 * ──────────────────────────────────────────────────────────────────────────
 * LE CORRECTIF EN QUESTION, et il n'aurait pas été vu dans un navigateur.
 *
 * La première version prenait son instant de départ avec `performance.now()`
 * puis le comparait à l'horodatage que `requestAnimationFrame` passe à sa
 * callback. **Les deux horloges n'ont pas forcément la même origine** : en
 * `jsdom` l'écart donnait un compteur à **−621 928**. Dans un navigateur elles
 * coïncident, donc l'erreur serait restée invisible jusqu'au jour où elle ne
 * l'aurait plus été. Le départ est donc pris sur la PREMIÈRE IMAGE, sur la
 * même horloge que les suivantes.
 */

/**
 * Vrai si la personne a demandé qu'il ne se passe rien. `matchMedia` peut
 * manquer en environnement de test : son absence ne doit pas faire tomber le
 * composant qui appelle.
 */
export function animationsReduites(): boolean {
  return (
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  )
}

/**
 * `requestAnimationFrame` plutôt qu'un `setInterval` : l'intervalle continue
 * de tourner quand l'onglet passe en arrière-plan et rend un nombre qui saute
 * au retour.
 *
 * @param cible la valeur du moteur, affichée telle quelle à la fin
 * @param duree la durée du comptage, en millisecondes
 */
export function useCompteur(cible: number, duree = 1100): number {
  /*
    La préférence est lue au rendu, et la valeur finale est alors RENDUE telle
    quelle — sans passer par l'état. C'est ce qui garantit qu'une cible qui
    change (une offre collée analysée deux fois de suite remonte un autre
    score) reste juste sans second rendu, et cela évite un `setState` dans un
    effet, qui n'aurait servi qu'à recopier une valeur déjà connue.
  */
  const reduites = animationsReduites()
  const [valeur, setValeur] = useState(0)
  const image = useRef(0)

  useEffect(() => {
    if (reduites) return

    let depart: number | null = null
    const avancer = (maintenant: number) => {
      depart ??= maintenant
      const part = Math.min(1, Math.max(0, (maintenant - depart) / duree))
      // Décélération : le nombre arrive sans à-coup sur sa valeur, au lieu de
      // s'arrêter net.
      const adouci = 1 - Math.pow(1 - part, 3)
      // `part === 1` rend EXACTEMENT la cible : pas d'arrondi de plus sur la
      // derniere image, et donc aucun ecart possible avec le chiffre du moteur.
      setValeur(part === 1 ? cible : Math.round(cible * adouci))
      if (part < 1) image.current = requestAnimationFrame(avancer)
    }
    image.current = requestAnimationFrame(avancer)

    return () => cancelAnimationFrame(image.current)
  }, [cible, duree, reduites])

  return reduites ? cible : valeur
}

/**
 * Les contrastes WCAG des jetons de couleur, MESURÉS et non supposés.
 *
 * Le plan du front end dit, au sujet du contraste : « les palettes Tailwind par
 * défaut ne le garantissent pas — à vérifier, pas à supposer ». Une
 * vérification faite une fois à la main se périme au premier ajustement de
 * teinte, et personne ne s'en aperçoit : c'est exactement la famille de silence
 * que le garde-fou d'image périmée a fermée côté Python.
 *
 * Ce test lit les valeurs dans `src/index.css` — il n'en recopie AUCUNE, sinon
 * il deviendrait une seconde source qui pourrait diverger de la feuille de
 * style, et il passerait en mesurant des couleurs qui ne sont plus affichées.
 *
 * Deux seuils, parce que WCAG en fixe deux :
 * - **1.4.3** : 4,5:1 pour du texte ;
 * - **1.4.11** : 3:1 pour ce qui délimite un composant d'interface.
 *
 * Ce que ce test NE fait pas : juger qu'un couple est effectivement affiché
 * ensemble. C'est la liste `PAIRES` qui le dit, et elle est écrite à la main.
 * Un couple oublié ici n'est pas mesuré — la limite est réelle et vaut d'être
 * sue.
 */

import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

// Depuis la racine du projet front : en environnement `jsdom`, `import.meta.url`
// n'est pas une URL `file:`, donc `fileURLToPath` y échoue.
const CSS = resolve(process.cwd(), 'src/index.css')

// oklch -> oklab -> LMS -> XYZ -> sRGB linéaire. Matrices de la spécification
// CSS Color 4 (Björn Ottosson). Seule la luminance relative nous intéresse
// ensuite, donc on s'arrête au sRGB linéaire : la transformation en sRGB
// « affiché » puis son inverse s'annuleraient.
const OKLAB_VERS_LMS = [
  [1, 0.3963377774, 0.2158037573],
  [1, -0.1055613458, -0.0638541728],
  [1, -0.0894841775, -1.291485548],
]
const LMS_VERS_XYZ = [
  [1.2268798758, -0.5578149944, 0.2813910456],
  [-0.0405757452, 1.11225687, -0.0717110653],
  [-0.0763729366, -0.4214933324, 1.5869240244],
]
const XYZ_VERS_RVB = [
  [3.2409699419, -1.5373831776, -0.4986107603],
  [-0.9692436363, 1.8759675015, 0.0415550574],
  [0.0556300797, -0.2039769589, 1.0569715142],
]

function produit(m: number[][], v: number[]): number[] {
  return m.map((ligne) => ligne[0] * v[0] + ligne[1] * v[1] + ligne[2] * v[2])
}

function oklchVersLineaire(l: number, c: number, hDegres: number): number[] {
  const h = (hDegres * Math.PI) / 180
  const lab = [l, c * Math.cos(h), c * Math.sin(h)]
  const lms = produit(OKLAB_VERS_LMS, lab).map((v) => v ** 3)
  return produit(XYZ_VERS_RVB, produit(LMS_VERS_XYZ, lms)).map((v) => Math.min(1, Math.max(0, v)))
}

function luminance(lineaire: number[]): number {
  return 0.2126 * lineaire[0] + 0.7152 * lineaire[1] + 0.0722 * lineaire[2]
}

function contraste(a: number[], b: number[]): number {
  const la = luminance(a)
  const lb = luminance(b)
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)
}

function jetons(): Map<string, number[]> {
  const feuille = readFileSync(CSS, 'utf8')
  const trouves = new Map<string, number[]>()
  const motif = /--color-([a-z-]+):\s*oklch\(([^)]+)\)/g
  for (const [, nom, args] of feuille.matchAll(motif)) {
    const nombres = args.trim().split(/\s+/).map(Number)
    trouves.set(nom, oklchVersLineaire(nombres[0], nombres[1] ?? 0, nombres[2] ?? 0))
  }
  return trouves
}

/** `[texte, fond, seuil]`. Le seuil dit de quelle règle WCAG il s'agit. */
const PAIRES: [string, string, number][] = [
  // Texte (1.4.3)
  ['foreground', 'background', 4.5],
  ['foreground', 'card', 4.5],
  ['muted-foreground', 'background', 4.5],
  ['muted-foreground', 'card', 4.5],
  ['muted-foreground', 'muted', 4.5],
  ['secondary-foreground', 'secondary', 4.5],
  ['primary-foreground', 'primary', 4.5],
  ['destructive-foreground', 'destructive', 4.5],
  ['destructive', 'card', 4.5],
  ['primary', 'card', 4.5],
  // La surface d'encre : pied de page et tiroir de navigation sur telephone.
  ['encre-foreground', 'encre', 4.5],
  ['encre-muted', 'encre', 4.5],
  ['encre-accent-foreground', 'encre-accent', 4.5],
  ['encre-accent', 'encre', 4.5],
  // Le jaune ne porte JAMAIS de texte : il est toujours un fond, et c'est
  // l'encre qu'on ecrit dessus. Ces deux couples le verifient.
  ['accent-foreground', 'accent', 4.5],
  ['surligne-foreground', 'surligne', 4.5],
  // Les quatre étiquettes de §8, sur leur pastille et sur une carte
  ['exact', 'exact-soft', 4.5],
  ['alias', 'alias-soft', 4.5],
  ['semantic', 'semantic-soft', 4.5],
  ['missing', 'missing-soft', 4.5],
  ['exact', 'card', 4.5],
  ['alias', 'card', 4.5],
  ['semantic', 'card', 4.5],
  ['missing', 'card', 4.5],
  // Délimitation d'un composant (1.4.11)
  ['input', 'background', 3],
  ['input', 'card', 3],
  ['ring', 'background', 3],
]

describe('contrastes des jetons de couleur', () => {
  const palette = jetons()

  it.each(PAIRES)('%s sur %s atteint %s:1', (texte, fond, seuil) => {
    const a = palette.get(texte)
    const b = palette.get(fond)
    expect(a, `--color-${texte} est absent de index.css`).toBeDefined()
    expect(b, `--color-${fond} est absent de index.css`).toBeDefined()

    const mesure = contraste(a!, b!)
    expect(
      mesure,
      `--color-${texte} sur --color-${fond} : ${mesure.toFixed(2)}:1, il faut ${seuil}:1`,
    ).toBeGreaterThanOrEqual(seuil)
  })

  /**
   * `border` est DÉLIBÉRÉMENT en dessous de 3:1 (1,20 contre le fond), et ce
   * test l'affirme pour que ce choix ne passe pas pour un oubli. Il délimite
   * des cartes et des séparateurs, qui sont décoratifs : rien ne dépend de leur
   * perception, donc 1.4.11 ne s'y applique pas. Ce qui délimite un CHAMP est
   * `input`, mesuré au-dessus — et les deux ont été séparés pour cette raison
   * le 2026-12-08.
   */
  it('border reste clair, et input est plus foncé que border', () => {
    const palette2 = jetons()
    const bordure = palette2.get('border')!
    const champ = palette2.get('input')!
    const fond = palette2.get('background')!

    expect(contraste(bordure, fond)).toBeLessThan(3)
    expect(luminance(champ)).toBeLessThan(luminance(bordure))
  })
})

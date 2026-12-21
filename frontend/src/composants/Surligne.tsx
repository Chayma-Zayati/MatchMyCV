/**
 * Le trait de surligneur jaune derrière un mot.
 *
 * C'est la signature visuelle de l'application, et elle tient en un composant
 * parce qu'elle doit être IDENTIQUE partout : un dégradé recopié d'un écran à
 * l'autre finirait par ne plus couvrir la même hauteur de lettre. Le dessin
 * lui-même est dans `.surligneur` (`src/index.css`), avec les autres couleurs.
 *
 * Le texte garde la couleur de l'encre : le jaune est un FOND, jamais une
 * couleur de texte. C'est ce qui lui permet d'être franchement jaune — assez
 * clair pour qu'on écrive dessus — au lieu d'un ocre foncé qui atteindrait
 * 4,5:1 mais ne serait plus un surligneur.
 */
export function Surligne({ children }: { children: React.ReactNode }) {
  return <span className="surligneur">{children}</span>
}

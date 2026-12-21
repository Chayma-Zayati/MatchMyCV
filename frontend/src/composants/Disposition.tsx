import { Outlet } from 'react-router-dom'
import { BarreNavigation } from '@/composants/BarreNavigation'
import { PiedDePage } from '@/composants/PiedDePage'
import type { Entreprise } from '@/api/types'

/**
 * Le cadre commun aux écrans : barre de navigation en haut, contenu au
 * centre, pied de page d'encre.
 *
 * Ce fichier ne fait plus que composer — la navigation est dans
 * `BarreNavigation`, le bas de page dans `PiedDePage`. Il portait les deux
 * avant la refonte, et il grossissait à chaque ajout : c'est le genre de
 * composant « cadre + navigation + état replié + pied de page » qu'on ne peut
 * plus modifier sans relire cent lignes.
 *
 * La largeur maximale est fixée ICI et une seule fois. Chaque écran la posait
 * lui-même avant (`max-w-3xl` ici, rien là), donc deux pages voisines ne
 * s'alignaient pas sur la même marge. Un écran qui a besoin de toute la
 * largeur — le classement avec son panneau — la prend à l'intérieur de cette
 * limite, il ne la redéfinit pas.
 */
export function Disposition({
  nombreOffres,
  versionConfiguration,
  cvCharge,
  entreprise,
  onDeconnexion,
}: {
  /** Nombre d'offres classées, affiché en pastille. Null tant qu'aucun CV. */
  nombreOffres: number | null
  /**
   * `versionConfiguration` TELLE QUE L'API LA REND, jamais écrite en dur.
   * §13 : un score sans l'identifiant de la configuration qui l'a produit
   * n'est pas interprétable.
   */
  versionConfiguration: string | null
  /** Le compte entreprise connecté, ou `null` (D-052). */
  entreprise: Entreprise | null
  onDeconnexion: () => void
  /** Faux tant qu'aucun CV n'est déposé : trois écrans attendent. */
  cvCharge: boolean
}) {
  return (
    <div className="flex min-h-screen flex-col">
      <BarreNavigation
        cvCharge={cvCharge}
        nombreOffres={nombreOffres}
        entreprise={entreprise}
        onDeconnexion={onDeconnexion}
      />

      <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-10">
        <Outlet />
      </main>

      <PiedDePage versionConfiguration={versionConfiguration} />
    </div>
  )
}

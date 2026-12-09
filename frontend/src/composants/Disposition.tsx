import { useState } from 'react'
import {
  FileText,
  ClipboardList,
  LayoutList,
  Megaphone,
  Store,
  PanelLeftClose,
  PanelLeftOpen,
  Upload,
} from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'
import { cn } from 'cn'

/**
 * Le cadre commun aux écrans : barre latérale sombre à gauche, contenu à
 * droite. Mise en page reprise de la maquette du 2026-12-06.
 *
 * DEUX COMPORTEMENTS AJOUTÉS LE 2026-12-09, à la demande de l'étudiante.
 *
 * 1. La barre est `sticky` et haute d'un écran : elle ne défile plus avec le
 *    contenu. Le classement fait sept cartes et le panneau de détail est long,
 *    donc la navigation disparaissait dès qu'on descendait.
 * 2. Elle se replie. Le bouton porte `aria-expanded` et `aria-controls`, et le
 *    bouton de réouverture reste ATTEINT AU CLAVIER — une barre qu'on peut
 *    cacher sans pouvoir la rouvrir au clavier serait un piège, pas un confort.
 *
 * L'état n'est pas conservé entre deux chargements : un `localStorage` serait
 * une seconde source d'état pour un seul booléen d'affichage.
 */

interface ProprietesDisposition {
  /** Nombre d'offres classées, affiché en pastille. Null tant qu'aucun CV. */
  nombreOffres: number | null
  /**
   * `versionConfiguration` TELLE QUE L'API LA REND, jamais écrite en dur.
   * §13 : un score sans l'identifiant de la configuration qui l'a produit
   * n'est pas interprétable, et la recopier ici créerait une seconde source
   * qui pourrait diverger du moteur.
   */
  versionConfiguration: string | null
  /** Faux tant qu'aucun CV n'est déposé : les trois autres écrans attendent. */
  cvCharge: boolean
}

const ENTREES = [
  { vers: '/', libelle: 'Déposer un CV', icone: Upload, exigeCv: false },
  // `exigeCv: false` -- le catalogue s'ouvre sans CV (D-048), c'est le seul
  // ecran avec le depot dans ce cas.
  { vers: '/offres', libelle: 'Catalogue', icone: Store, exigeCv: false },
  // `exigeCv: false` -- c'est le parcours d'une entreprise (D-050), qui ne
  // depose aucun CV. Sans compte : §28 garde l'authentification hors perimetre.
  { vers: '/publier', libelle: 'Publier une offre', icone: Megaphone, exigeCv: false },
  { vers: '/classement', libelle: 'Classement', icone: LayoutList, exigeCv: true },
  { vers: '/cv', libelle: 'Mon CV', icone: FileText, exigeCv: true },
  { vers: '/analyse', libelle: 'Analyser une offre', icone: ClipboardList, exigeCv: true },
] as const

export function Disposition({
  nombreOffres,
  versionConfiguration,
  cvCharge,
}: ProprietesDisposition) {
  const [depliee, setDepliee] = useState(true)

  return (
    <div className="flex min-h-screen">
      {/*
        `sticky top-0 h-screen` plutot que `fixed` : la barre reste dans le flux,
        donc le contenu n'a pas besoin d'une marge gauche calculee a la main qui
        se desynchroniserait de sa largeur. `overflow-y-auto` pour qu'une barre
        plus haute que l'ecran reste atteignable.
      */}
      <nav
        id="navigation-principale"
        aria-label="Navigation principale"
        hidden={!depliee}
        className={cn(
          'sticky top-0 flex h-screen w-64 shrink-0 flex-col overflow-y-auto',
          'bg-sidebar px-4 py-6 text-sidebar-foreground',
        )}
      >
        <div className="mb-8 flex items-center gap-3 px-2">
          <span
            aria-hidden="true"
            className="flex size-10 items-center justify-center rounded-xl bg-sidebar-accent text-lg font-bold text-sidebar-accent-foreground"
          >
            M
          </span>
          <span className="flex-1">
            <span className="block text-base font-semibold text-white">MatchMyCV</span>
            <span className="block text-xs text-sidebar-muted">Matching explicable</span>
          </span>
          <button
            type="button"
            onClick={() => setDepliee(false)}
            aria-expanded={true}
            aria-controls="navigation-principale"
            className="rounded-lg p-1.5 text-sidebar-muted hover:bg-white/5 hover:text-white focus-visible:ring-2 focus-visible:ring-white/60 focus-visible:outline-none"
          >
            <PanelLeftClose aria-hidden="true" className="size-4" />
            <span className="sr-only">Masquer la navigation</span>
          </button>
        </div>

        <ul className="flex flex-col gap-1">
          {ENTREES.map(({ vers, libelle, icone: Icone, exigeCv }) => {
            const inactif = exigeCv && !cvCharge
            return (
              <li key={vers}>
                <NavLink
                  to={vers}
                  end={vers === '/'}
                  aria-disabled={inactif || undefined}
                  // Un lien desactive reste dans l'ordre de tabulation mais
                  // annonce son etat : le masquer ferait disparaitre la
                  // structure de l'application pour un lecteur d'ecran.
                  onClick={(evenement) => {
                    if (inactif) evenement.preventDefault()
                  }}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                      'focus-visible:ring-2 focus-visible:ring-white/60 focus-visible:outline-none',
                      isActive && !inactif
                        ? 'bg-sidebar-accent text-sidebar-accent-foreground'
                        : 'text-sidebar-foreground hover:bg-white/5',
                      inactif && 'cursor-not-allowed text-sidebar-muted hover:bg-transparent',
                    )
                  }
                >
                  <Icone aria-hidden="true" className="size-4" />
                  <span className="flex-1">{libelle}</span>
                  {vers === '/classement' && nombreOffres !== null && (
                    <span className="rounded-md bg-white/10 px-2 py-0.5 text-xs tabular-nums">
                      {nombreOffres}
                    </span>
                  )}
                </NavLink>
              </li>
            )
          })}
        </ul>

        <p className="mt-auto px-2 pt-6 text-xs text-sidebar-muted">
          {versionConfiguration
            ? `Configuration ${versionConfiguration}`
            : 'Configuration non encore lue'}
        </p>
      </nav>

      <main className="min-w-0 flex-1 px-8 py-8">
        {/*
          Le bouton de reouverture est DANS le flux, en haut du contenu, et non
          flottant par-dessus : flottant, il recouvrirait le titre de l'ecran a
          la projection. Il garde sa place dans l'ordre de tabulation.
        */}
        {!depliee && (
          <button
            type="button"
            onClick={() => setDepliee(true)}
            aria-expanded={false}
            aria-controls="navigation-principale"
            className="mb-6 inline-flex items-center gap-2 rounded-lg border border-input px-3 py-2 text-sm font-medium hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            <PanelLeftOpen aria-hidden="true" className="size-4" />
            Afficher la navigation
          </button>
        )}
        <Outlet />
      </main>
    </div>
  )
}

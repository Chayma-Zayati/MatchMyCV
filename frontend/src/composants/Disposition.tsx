import { FileText, ClipboardList, LayoutList, Upload } from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'
import { cn } from 'cn'

/**
 * Le cadre commun aux écrans : barre latérale sombre à gauche, contenu à
 * droite. Mise en page reprise de la maquette du 2026-12-06.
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
  { vers: '/classement', libelle: 'Classement', icone: LayoutList, exigeCv: true },
  { vers: '/cv', libelle: 'Mon CV', icone: FileText, exigeCv: true },
  { vers: '/analyse', libelle: 'Analyser une offre', icone: ClipboardList, exigeCv: true },
] as const

export function Disposition({
  nombreOffres,
  versionConfiguration,
  cvCharge,
}: ProprietesDisposition) {
  return (
    <div className="flex min-h-screen">
      <nav
        aria-label="Navigation principale"
        className="flex w-64 shrink-0 flex-col bg-sidebar px-4 py-6 text-sidebar-foreground"
      >
        <div className="mb-8 flex items-center gap-3 px-2">
          <span
            aria-hidden="true"
            className="flex size-10 items-center justify-center rounded-xl bg-sidebar-accent text-lg font-bold text-sidebar-accent-foreground"
          >
            M
          </span>
          <span>
            <span className="block text-base font-semibold text-white">MatchMyCV</span>
            <span className="block text-xs text-sidebar-muted">Matching explicable</span>
          </span>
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
        <Outlet />
      </main>
    </div>
  )
}

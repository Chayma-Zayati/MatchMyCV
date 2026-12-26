import { useState } from 'react'
import {
  ArrowUpRight,
  Briefcase,
  FileText,
  FileUp,
  ListOrdered,
  Menu,
  ScanSearch,
  X,
  type LucideIcon,
} from 'lucide-react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { cn } from 'cn'
import { MarqueMatchMyCV } from '@/composants/MarqueMatchMyCV'
import type { Entreprise } from '@/api/types'

/**
 * La navigation principale : une barre HORIZONTALE, en haut.
 *
 * Elle remplace la barre latérale sombre du 2026-12-06. Le changement vient
 * de la seconde maquette, dont l'organisation a été préférée, et il n'est pas
 * seulement esthétique : la barre latérale prenait 16 rem sur toute la hauteur
 * pour six liens, c'est-à-dire la place que le panneau de détail et les
 * preuves réclament. Ici, le contenu d'un écran dispose de la largeur entière.
 *
 * DEUX GROUPES, ET LA SÉPARATION EST LE POINT. À gauche, le parcours de la
 * candidate ; à droite, détachée par un filet, la seule entrée destinée à une
 * entreprise (D-050). Les deux publics ne se mélangent pas dans une liste
 * unique où « Publier une offre » voisinerait avec « Mon CV » — c'est ce que
 * faisait la barre latérale, et on ne voyait pas qu'il s'agissait de deux
 * parcours.
 *
 * CE QUI NE CHANGE PAS AVEC LA REFONTE :
 * - les entrées qui exigent un CV restent VISIBLES et annoncent `aria-disabled`.
 *   Les masquer ferait disparaître la structure de l'application pour un
 *   lecteur d'écran, qui n'apprendrait jamais qu'un classement existe ;
 * - sous `lg`, les liens passent dans un tiroir, et le bouton qui l'ouvre est
 *   ATTEINT AU CLAVIER. Une navigation qu'on peut fermer sans pouvoir la
 *   rouvrir au clavier serait un piège, pas un confort. C'est la moitié
 *   fonctionnelle que les tests gardent, et elle survit au changement de
 *   mise en page.
 */

export interface EntreeNavigation {
  vers: string
  libelle: string
  /** Faux pour les écrans qui s'ouvrent sans CV : accueil, catalogue, dépôt. */
  exigeCv: boolean
  /**
   * L'icône de l'entrée. **Jamais seule porteuse de l'information** : le
   * libellé est toujours écrit à côté (WCAG 1.4.1 vaut aussi pour les
   * pictogrammes), et elle est `aria-hidden`. Elle sert au repérage rapide et
   * donne prise à la micro-animation de survol.
   */
  icone: LucideIcon
}

/**
 * Le parcours candidate, dans l'ordre où on le suit. « Publier une offre »
 * n'y figure pas : c'est l'autre public, et il a sa place à part.
 */
export const ENTREES: EntreeNavigation[] = [
  { vers: '/offres', libelle: 'Catalogue', exigeCv: false, icone: Briefcase },
  { vers: '/depot', libelle: 'Déposer mon CV', exigeCv: false, icone: FileUp },
  { vers: '/classement', libelle: 'Classement', exigeCv: true, icone: ListOrdered },
  { vers: '/cv', libelle: 'Mon CV', exigeCv: true, icone: FileText },
  { vers: '/analyse', libelle: 'Analyser une offre', exigeCv: true, icone: ScanSearch },
]

/**
 * Les entrees VISIBLES, selon qu'une entreprise est connectee ou non
 * (demande de l'etudiante du 2026-12-26).
 *
 * Connectee en tant qu'entreprise, on ne voit plus le parcours candidate :
 * ni depot de CV, ni classement, ni « Mon CV », ni analyse d'une offre collee.
 * Reste le catalogue -- c'est la qu'une entreprise verifie que son offre est
 * bien publiee -- et le groupe « espace entreprise ».
 *
 * POURQUOI MASQUER ICI, ALORS QUE LE RESTE DU FICHIER NE MASQUE JAMAIS RIEN.
 * Une entree desactivee annonce « pas encore disponible » : c'est juste pour
 * « Classement » sans CV, qui s'ouvrira des qu'un CV sera depose. Pour une
 * entreprise connectee, ces ecrans ne sont pas indisponibles, ils s'adressent
 * a QUELQU'UN D'AUTRE -- les laisser en `aria-disabled` promettrait un ecran
 * qui ne s'ouvrira jamais pour cette visiteuse.
 *
 * MASQUER N'EST PAS INTERDIRE, et la nuance compte. Les routes restent
 * servies et le serveur ne refuse rien : un compte entreprise n'est pas un
 * ROLE, et §28 maintient les roles hors perimetre. Quelqu'un qui se connecte
 * pour publier puis veut deposer son propre CV y arrive encore par l'accueil
 * ou par l'adresse directe. Ce n'est donc pas un cloisonnement, c'est une
 * barre de navigation qui parle au public qu'elle a devant elle.
 */
function entreesVisibles(entreprise: Entreprise | null): EntreeNavigation[] {
  if (entreprise === null) return ENTREES
  // `/depot` est nomme explicitement : il n'exige pas de CV (c'est l'ecran qui
  // en depose un), donc le filtre sur `exigeCv` ne suffirait pas a l'ecarter.
  return ENTREES.filter((entree) => !entree.exigeCv && entree.vers !== '/depot')
}

function classesLien(actif: boolean, inactif: boolean): string {
  return cn(
    'group/lien relative flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors duration-200',
    'focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none',
    actif && !inactif && 'bg-accent text-accent-foreground',
    !actif && !inactif && 'text-muted-foreground hover:bg-muted hover:text-foreground',
    inactif && 'cursor-not-allowed text-muted-foreground/60 hover:bg-transparent',
  )
}

function Lien({
  entree,
  cvCharge,
  nombreOffres,
  onNavigation,
}: {
  entree: EntreeNavigation
  cvCharge: boolean
  nombreOffres: number | null
  onNavigation?: () => void
}) {
  const inactif = entree.exigeCv && !cvCharge

  return (
    <NavLink
      to={entree.vers}
      aria-disabled={inactif || undefined}
      onClick={(evenement) => {
        if (inactif) {
          evenement.preventDefault()
          return
        }
        onNavigation?.()
      }}
      className={({ isActive }) => classesLien(isActive, inactif)}
    >
      {({ isActive }) => (
        <>
          {/*
            MICRO-ANIMATION DE L'ICÔNE AU SURVOL : deux pixels et un dixième
            d'échelle, pas davantage. Elle est `aria-hidden` et le libellé est
            toujours écrit à côté — l'icône ne porte jamais l'information.
          */}
          <entree.icone
            aria-hidden="true"
            className={cn(
              'size-4 transition-transform duration-200',
              !inactif && 'group-hover/lien:-translate-y-px group-hover/lien:scale-110',
            )}
          />
          <span>{entree.libelle}</span>
          {entree.vers === '/classement' && nombreOffres !== null && (
            <span className="rounded-md bg-foreground/10 px-1.5 py-0.5 text-xs tabular-nums">
              {nombreOffres}
            </span>
          )}

          {/*
            L'INDICATEUR DE L'ENTRÉE COURANTE, ET IL NE RETARDE AUCUNE
            NAVIGATION.

            Un indicateur qui GLISSE d'une entrée à l'autre demanderait de
            mesurer les positions des liens en JavaScript, donc de lire la mise
            en page après chaque changement de route. Celui-ci est une barre
            propre à chaque entrée, qui s'ouvre depuis son centre par
            `scale-x` : du CSS seul, aucune mesure, et la route est déjà
            affichée quand l'animation commence.

            Il est décoratif (`aria-hidden`) : l'état courant est annoncé par
            l'`aria-current="page"` que `NavLink` pose lui-même, et il est déjà
            visible par le fond jaune. Trois signaux pour l'entrée courante,
            c'est voulu — c'est la seule qui doive être reconnue sans hésiter.
          */}
          <span
            aria-hidden="true"
            data-indicateur={isActive && !inactif ? 'actif' : undefined}
            className={cn(
              'absolute inset-x-2 -bottom-px h-0.5 origin-center rounded-full bg-foreground/70 transition-transform duration-300',
              isActive && !inactif ? 'scale-x-100' : 'scale-x-0',
            )}
          />
        </>
      )}
    </NavLink>
  )
}

function LienPublier({ onNavigation }: { onNavigation?: () => void }) {
  return (
    <NavLink
      to="/publier"
      onClick={() => onNavigation?.()}
      className={({ isActive }) =>
        cn(
          'inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-sm font-medium transition-colors',
          'focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none',
          isActive
            ? 'border-transparent bg-primary text-primary-foreground'
            : 'border-input hover:bg-muted',
        )
      }
    >
      Publier une offre
      <ArrowUpRight aria-hidden="true" className="size-4" />
    </NavLink>
  )
}

/**
 * Le groupe « espace entreprise » : publier, et qui est connecte (D-052).
 *
 * LE LIEN « PUBLIER » RESTE VISIBLE MEME SANS COMPTE, et c'est le meme choix
 * que pour les entrees qui exigent un CV : masquer une entree fait disparaitre
 * la structure de l'application, et un lecteur d'ecran n'apprendrait jamais
 * qu'on peut publier. L'ecran de publication explique alors qu'un compte est
 * necessaire, au lieu de laisser une absence muette.
 *
 * L'ADRESSE DU COMPTE N'EST PAS AFFICHEE, le nom suffit : la barre est visible
 * a la projection et pendant la video de soutenance.
 */
function BlocEntreprise({
  entreprise,
  onDeconnexion,
  onNavigation,
}: {
  entreprise: Entreprise | null
  onDeconnexion: () => void
  onNavigation?: () => void
}) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <LienPublier onNavigation={onNavigation} />
      {entreprise === null ? (
        <NavLink
          to="/connexion"
          onClick={() => onNavigation?.()}
          className={({ isActive }) =>
            cn(
              'rounded-lg px-3 py-2 text-sm font-medium transition-colors',
              'focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none',
              isActive ? 'bg-accent text-accent-foreground' : 'text-muted-foreground hover:bg-muted hover:text-foreground',
            )
          }
        >
          Se connecter
        </NavLink>
      ) : (
        <>
          <span className="max-w-[12rem] truncate text-sm text-muted-foreground">
            {entreprise.nom}
          </span>
          <button
            type="button"
            onClick={() => {
              onDeconnexion()
              onNavigation?.()
            }}
            className="rounded-lg px-3 py-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-muted hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            Se déconnecter
          </button>
        </>
      )}
    </div>
  )
}

export function BarreNavigation({
  cvCharge,
  nombreOffres,
  entreprise,
  onDeconnexion,
}: {
  cvCharge: boolean
  nombreOffres: number | null
  /** Le compte connecté, ou `null`. Vient de `GET /api/companies/me` (D-052). */
  entreprise: Entreprise | null
  onDeconnexion: () => void
}) {
  const { pathname } = useLocation()
  /*
    Le tiroir se referme quand la route change, et c'est DERIVE plutot que
    pose par un effet : on retient la route sur laquelle il a ete ouvert, et
    il n'est ouvert que tant qu'on y est. Un `useEffect` qui appellerait
    `setMenuOuvert(false)` a chaque changement de route provoquerait un second
    rendu en cascade pour un etat qu'on peut calculer. Le « retour » du
    navigateur est couvert de la meme facon, sans code supplementaire.

    Sans cette fermeture, le tiroir resterait ouvert par-dessus l'ecran qu'on
    vient d'ouvrir -- et sur telephone il couvre precisement son titre.
  */
  const [ouvertDepuis, setOuvertDepuis] = useState<string | null>(null)
  const menuOuvert = ouvertDepuis === pathname
  const setMenuOuvert = (ouvert: boolean) => setOuvertDepuis(ouvert ? pathname : null)

  /* Les memes entrees pour la barre et pour le tiroir : deux listes
     differentes selon la taille de l'ecran serait une divergence certaine. */
  const entrees = entreesVisibles(entreprise)

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-background/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-4 px-6 py-3">
        <Link
          to="/"
          className="rounded-lg focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
        >
          <MarqueMatchMyCV />
          <span className="sr-only">Accueil</span>
        </Link>

        <nav
          aria-label="Navigation principale"
          className="ml-4 hidden flex-1 items-center gap-1 lg:flex"
        >
          {entrees.map((entree) => (
            <Lien
              key={entree.vers}
              entree={entree}
              cvCharge={cvCharge}
              nombreOffres={nombreOffres}
            />
          ))}
        </nav>

        {/* Le filet qui sépare les deux publics. Décoratif : la séparation est
            aussi portée par l'`aria-label` du groupe ci-dessous. */}
        <div
          aria-hidden="true"
          className="ml-auto hidden h-6 w-px bg-border lg:block"
        />
        <div
          role="group"
          aria-label="Espace entreprise"
          className="hidden lg:block"
        >
          <BlocEntreprise entreprise={entreprise} onDeconnexion={onDeconnexion} />
        </div>

        <button
          type="button"
          onClick={() => setMenuOuvert(!menuOuvert)}
          aria-expanded={menuOuvert}
          aria-controls="menu-navigation"
          className="ml-auto inline-flex items-center gap-2 rounded-lg border border-input px-3 py-2 text-sm font-medium hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none lg:hidden"
        >
          {menuOuvert ? (
            <X aria-hidden="true" className="size-4" />
          ) : (
            <Menu aria-hidden="true" className="size-4" />
          )}
          {menuOuvert ? 'Fermer le menu' : 'Ouvrir le menu'}
        </button>
      </div>

      {/*
        Le tiroir est MONTÉ ou DÉMONTÉ, il n'est pas seulement masqué par une
        classe : un menu caché en CSS garde ses liens dans l'ordre de
        tabulation, donc le clavier traverserait une navigation invisible.
      */}
      {menuOuvert && (
        <nav
          id="menu-navigation"
          aria-label="Menu de navigation"
          className="anime-apparition border-t border-border bg-card px-6 py-4 lg:hidden"
        >
          <ul className="flex flex-col gap-1">
            {entrees.map((entree) => (
              <li key={entree.vers}>
                <Lien
                  entree={entree}
                  cvCharge={cvCharge}
                  nombreOffres={nombreOffres}
                  onNavigation={() => setMenuOuvert(false)}
                />
              </li>
            ))}
          </ul>
          <div className="mt-4 border-t border-border pt-4">
            <p className="eyebrow mb-2">Espace entreprise</p>
            <BlocEntreprise
              entreprise={entreprise}
              onDeconnexion={onDeconnexion}
              onNavigation={() => setMenuOuvert(false)}
            />
          </div>
        </nav>
      )}
    </header>
  )
}

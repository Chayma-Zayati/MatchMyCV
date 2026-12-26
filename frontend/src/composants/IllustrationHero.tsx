import { FileText } from 'lucide-react'
import { useCompteur } from '@/composants/useCompteur'
import { ETIQUETTES } from '@/composants/etiquettes'
import type { Etiquette } from '@/api/types'

/**
 * L'ILLUSTRATION ANIMÉE DE L'ACCUEIL.
 *
 * ELLE NE CALCULE RIEN, ET LE NOMBRE QU'ELLE MONTRE N'EST PAS INVENTÉ.
 * Un score n'existe qu'au regard d'un CV (§9), et l'accueil n'en a aucun : une
 * carte de résultat y est donc forcément un exemple. Plutôt que d'inventer des
 * chiffres plausibles — ce que §0.2 interdit —, elle reprend **l'exemple
 * chiffré de §13 du cahier des charges**, celui qui illustre déjà le format
 * d'explication : 0,76 de score, les sous-scores 0,79 / 0,66 / 1,00 / 0,58, et
 * les quatre compétences `spring-boot` EXACT, `postgresql` ALIAS,
 * `api-development` SEMANTIC, `kafka` MISSING. Les mêmes valeurs sont dans
 * la spécification du projet et dans le rapport ; aucune n'est produite ici.
 *
 * La carte porte la mention « exemple » AVANT le nombre, dans l'ordre du
 * document, pour qu'un lecteur d'écran l'annonce en premier. C'est la même
 * règle que D-043 et D-047 : une valeur qui n'est pas une mesure doit être
 * nommée comme telle, sinon l'interface affirme autre chose que ce qu'elle
 * fait.
 *
 * ACCESSIBILITÉ DES ANIMATIONS. Les trois animations sont déclarées en CSS
 * (`src/index.css`), donc neutralisées par `prefers-reduced-motion` : le
 * contenu apparaît alors d'un coup, complet et lisible. Le compteur, lui, est
 * en JavaScript et vérifie la même préférence — il affiche directement la
 * valeur finale. Une animation réduite reste une animation.
 */

/** L'exemple de §13, recopié tel quel. Aucun de ces nombres n'est calculé. */
const EXEMPLE = {
  pourcentage: 76,
  offre: 'Stage développeur back end',
  cv: 'CV_exemple.pdf',
  sousScores: [
    { libelle: 'Compétences', valeur: 79 },
    { libelle: 'Projets', valeur: 66 },
    { libelle: 'Formation', valeur: 100 },
    { libelle: 'Profil global', valeur: 58 },
  ],
  competences: [
    { nom: 'Spring Boot', etiquette: 'EXACT' as Etiquette },
    { nom: 'PostgreSQL', etiquette: 'ALIAS' as Etiquette },
    { nom: 'API REST', etiquette: 'SEMANTIC' as Etiquette },
    { nom: 'Kafka', etiquette: 'MISSING' as Etiquette },
  ],
}

/** Une compétence de l'exemple, sa pastille, et son décalage d'apparition. */
function Ligne({
  nom,
  etiquette,
  retard,
}: {
  nom: string
  etiquette: Etiquette
  retard: number
}) {
  const { texte, icone: Icone, classe } = ETIQUETTES[etiquette]

  return (
    <li
      className="anime-apparition flex items-center justify-between gap-3 rounded-lg bg-background px-3 py-2"
      style={{ animationDelay: `${retard}ms` }}
    >
      <span className="truncate text-sm font-medium">{nom}</span>
      <span
        className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-[0.7rem] font-medium ${classe}`}
      >
        <Icone aria-hidden="true" className="size-3" />
        {texte}
      </span>
    </li>
  )
}

export function IllustrationHero({
  /**
   * Durée du comptage, en millisecondes. Paramétrable parce qu'un test ne
   * peut pas attendre une seconde et demie par assertion : en `jsdom`,
   * `requestAnimationFrame` est cadencé par des minuteurs et une animation
   * de 1,4 s y prend plusieurs secondes de temps réel.
   */
  dureeCompteur = 1400,
}: {
  dureeCompteur?: number
} = {}) {
  const pourcentage = useCompteur(EXEMPLE.pourcentage, dureeCompteur)

  return (
    <figure className="mx-auto w-full max-w-lg">
      {/*
        LE CADRE DES DECORATIONS NE CONTIENT QUE LA CARTE.
        Les cartes du fond sont positionnees en absolu : si leur reference
        englobait la legende, elles la recouvriraient -- c'est exactement ce
        qui arrivait, un rectangle blanc vide posant sur les premiers mots de
        `figcaption`. Elles sont donc enfermees ici, derriere la carte
        (`-z-10` dans le contexte d'empilement cree par `isolate`), et la
        legende est hors de leur portee.
      */}
      <div className="relative isolate">
        {/*
          Les deux cartes flottantes du fond. Purement decoratives -- elles ne
          portent aucun texte, donc rien a annoncer : `aria-hidden`.
        */}
        <div
          aria-hidden="true"
          className="anime-flottement absolute -top-6 -right-4 -z-10 hidden h-24 w-36 rotate-6 rounded-2xl bg-accent/40 sm:block"
          style={{ animationDelay: '600ms' }}
        />
        <div
          aria-hidden="true"
          className="anime-flottement absolute -bottom-7 -left-5 -z-10 hidden h-20 w-28 -rotate-6 rounded-2xl bg-card ring-1 ring-foreground/10 sm:block"
          style={{ animationDelay: '1200ms' }}
        />

        {/* La carte centrale, en leger mouvement continu. L'ombre est portee
            ici, et non sur les cartes du fond, pour que la profondeur se lise. */}
        <div className="anime-flottement relative rounded-2xl bg-card p-6 shadow-[0_2px_4px_rgba(24,20,10,0.04),0_24px_48px_-24px_rgba(24,20,10,0.35)] ring-1 ring-foreground/10">
          {/*
            LA MENTION « EXEMPLE » VIENT AVANT LE NOMBRE, dans l'ordre du
            document : un lecteur d'ecran l'annonce donc en premier, et le 76 %
            n'est jamais entendu comme un resultat.
          */}
          <div className="flex items-center justify-between gap-3">
            <span className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <FileText aria-hidden="true" className="size-4" />
              {EXEMPLE.cv}
            </span>
            <span className="rounded-full bg-accent px-2.5 py-1 text-[0.7rem] font-semibold tracking-wide text-accent-foreground uppercase">
              Exemple
            </span>
          </div>

          <p className="mt-4 text-sm font-medium">{EXEMPLE.offre}</p>

          <div className="mt-2 flex items-end justify-between gap-4">
            <p className="flex items-baseline gap-1.5">
              <span className="font-display text-5xl leading-none font-bold tabular-nums">
                {pourcentage}
              </span>
              <span className="text-sm text-muted-foreground">% de compatibilité</span>
            </p>
          </div>

          {/* La barre du score global : elle se remplit jusqu'a `--cible`. */}
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-muted">
            <div
              className="anime-remplissage h-full rounded-full bg-primary"
              style={{ ['--cible' as string]: `${EXEMPLE.pourcentage}%` }}
            />
          </div>

          {/* Les quatre sous-scores, qui se remplissent l'un apres l'autre. */}
          <dl className="mt-5 grid gap-2">
            {EXEMPLE.sousScores.map((sous, index) => (
              <div
                key={sous.libelle}
                className="grid grid-cols-[6.5rem_1fr_2.5rem] items-center gap-x-2"
              >
                <dt className="text-xs text-muted-foreground">{sous.libelle}</dt>
                <dd className="contents">
                  <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                    <div
                      className="anime-remplissage h-full rounded-full bg-accent"
                      style={{
                        ['--cible' as string]: `${sous.valeur}%`,
                        animationDelay: `${400 + index * 120}ms`,
                      }}
                    />
                  </div>
                  <span className="text-right text-xs tabular-nums text-muted-foreground">
                    {sous.valeur} %
                  </span>
                </dd>
              </div>
            ))}
          </dl>

          {/* Les quatre etiquettes de §8, qui apparaissent en decale. */}
          <ul className="mt-5 grid gap-1.5">
            {EXEMPLE.competences.map((competence, index) => (
              <Ligne
                key={competence.nom}
                nom={competence.nom}
                etiquette={competence.etiquette}
                retard={700 + index * 130}
              />
            ))}
          </ul>
        </div>
      </div>

      <figcaption className="mt-10 text-xs leading-relaxed text-muted-foreground">
        <span className="font-medium text-foreground">Exemple illustratif</span> — les
        chiffres et les compétences sont ceux de l’exemple du cahier des charges
        (§13). Rien n’est calculé sur cette page : un score n’existe qu’au regard
        d’un CV déposé.
      </figcaption>
    </figure>
  )
}

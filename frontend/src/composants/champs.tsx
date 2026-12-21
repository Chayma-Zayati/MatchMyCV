import { useId } from 'react'
import { cn } from 'cn'

/**
 * LES CHAMPS DE FORMULAIRE, écrits une fois.
 *
 * Avant la refonte, quatre écrans portaient chacun leur propre
 * `<label className="block text-sm font-medium">` suivi d'un `<input>` avec sa
 * ligne de classes recopiée — dépôt, analyse d'une offre, publication, filtre
 * du catalogue. Onze copies au total, et elles avaient déjà divergé : trois
 * hauteurs de champ différentes, deux rayons de bordure, et l'astérisque des
 * champs obligatoires écrit de deux façons.
 *
 * Trois règles sont tenues ICI, donc tenues partout :
 *
 * 1. **`border-input`, jamais `border`.** La bordure d'un champ est le seul
 *    indice visuel qui dit où écrire : WCAG 1.4.11 lui demande 3:1, et les
 *    deux jetons ont été séparés pour cela (mesure du 2026-12-08). Une copie
 *    qui écrirait `border` passerait inaperçue.
 * 2. **Un `<label>` réel, lié par `htmlFor`.** Pas de `placeholder` en guise
 *    d'étiquette : il disparaît dès qu'on tape, et il n'est pas annoncé comme
 *    une étiquette.
 * 3. **L'aide est reliée par `aria-describedby`**, donc lue après l'étiquette
 *    au lieu d'être un paragraphe que rien ne rattache au champ.
 *
 * Ce ne sont PAS des composants « contrôlés maison » : ils rendent un
 * `<input>`, un `<select>` et un `<textarea>` natifs et passent tout le reste.
 * Un champ natif est navigable au clavier et annoncé sans une ligne de code,
 * et il reste pilotable par `userEvent` dans les tests.
 */

const CLASSES_CHAMP =
  'w-full rounded-lg border border-input bg-card px-3 text-sm ' +
  'placeholder:text-muted-foreground/70 ' +
  // La bordure et l'anneau se posent en fondu plutot que d'un coup. La regle
  // `prefers-reduced-motion` du bloc `base` d'`index.css` ramene toute
  // transition a 0,01 ms, donc cette ligne n'a rien a desactiver elle-meme.
  'transition-[border-color,box-shadow] duration-200 ' +
  'focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/40 focus-visible:outline-none ' +
  'disabled:cursor-not-allowed disabled:opacity-60 ' +
  'aria-invalid:border-destructive'

interface Habillage {
  label: string
  /** Affiche l'astérisque et pose `required`. Une seule écriture pour les six. */
  obligatoire?: boolean
  /** Phrase d'aide, reliée au champ par `aria-describedby`. */
  aide?: React.ReactNode
  className?: string
}

function Habiller({
  id,
  label,
  obligatoire,
  aide,
  idAide,
  className,
  children,
}: Habillage & { id: string; idAide: string; children: React.ReactNode }) {
  return (
    <div className={className}>
      <label htmlFor={id} className="block text-sm font-medium">
        {label}
        {/*
          `aria-hidden` : l'asterisque n'est pas lu, et il n'a pas a l'etre --
          `required` pose `aria-required` sur le champ, donc l'information est
          deja annoncee. Il est en revanche RENDU VISIBLE, parce que la
          convention est la seule chose qui distingue un champ obligatoire d'un
          champ facultatif avant l'envoi. `destructive` sur `card` est un
          couple mesure (`contrastes.test.ts`).
        */}
        {obligatoire && (
          <span aria-hidden="true" className="ml-0.5 font-semibold text-destructive">
            *
          </span>
        )}
      </label>
      <div className="mt-1.5">{children}</div>
      {aide && (
        <p
          id={idAide}
          className="anime-apparition mt-1.5 text-xs leading-relaxed text-muted-foreground"
        >
          {aide}
        </p>
      )}
    </div>
  )
}

type ProprietesTexte = Habillage &
  Omit<React.ComponentProps<'input'>, 'className' | 'id'>

export function ChampTexte({
  label,
  obligatoire,
  aide,
  className,
  ...reste
}: ProprietesTexte) {
  const id = useId()
  const idAide = `${id}-aide`

  return (
    <Habiller
      id={id}
      idAide={idAide}
      label={label}
      obligatoire={obligatoire}
      aide={aide}
      className={className}
    >
      <input
        id={id}
        required={obligatoire}
        aria-describedby={aide ? idAide : undefined}
        className={cn(CLASSES_CHAMP, 'h-10')}
        {...reste}
      />
    </Habiller>
  )
}

type ProprietesSelect = Habillage &
  Omit<React.ComponentProps<'select'>, 'className' | 'id'> & {
    /** `{ valeur, libelle }` : la forme des listes de `api/matchmycv.ts`. */
    options: readonly { valeur: string; libelle: string }[]
    /** Première entrée, quand « ne pas choisir » est un état légitime. */
    premiere?: { valeur: string; libelle: string }
  }

export function ChampSelect({
  label,
  obligatoire,
  aide,
  className,
  options,
  premiere,
  ...reste
}: ProprietesSelect) {
  const id = useId()
  const idAide = `${id}-aide`

  return (
    <Habiller
      id={id}
      idAide={idAide}
      label={label}
      obligatoire={obligatoire}
      aide={aide}
      className={className}
    >
      <select
        id={id}
        required={obligatoire}
        aria-describedby={aide ? idAide : undefined}
        className={cn(CLASSES_CHAMP, 'h-10')}
        {...reste}
      >
        {premiere && <option value={premiere.valeur}>{premiere.libelle}</option>}
        {options.map(({ valeur, libelle }) => (
          <option key={valeur} value={valeur}>
            {libelle}
          </option>
        ))}
      </select>
    </Habiller>
  )
}

type ProprietesZone = Habillage &
  Omit<React.ComponentProps<'textarea'>, 'className' | 'id'> & {
    /** Le compteur de caractères, rendu sous le champ et relié par `aria-describedby`. */
    compteur?: { longueur: number; maximum: number }
  }

export function ChampZoneTexte({
  label,
  obligatoire,
  aide,
  className,
  compteur,
  ...reste
}: ProprietesZone) {
  const id = useId()
  const idAide = `${id}-aide`
  const idCompteur = `${id}-compteur`
  const tropLong = compteur ? compteur.longueur > compteur.maximum : false

  return (
    <Habiller
      id={id}
      idAide={idAide}
      label={label}
      obligatoire={obligatoire}
      aide={aide}
      className={className}
    >
      <textarea
        id={id}
        required={obligatoire}
        aria-describedby={
          [aide ? idAide : null, compteur ? idCompteur : null]
            .filter(Boolean)
            .join(' ') || undefined
        }
        className={cn(CLASSES_CHAMP, 'min-h-32 py-2.5 leading-relaxed')}
        {...reste}
      />
      {compteur && (
        <p
          id={idCompteur}
          className={cn(
            'mt-1.5 text-xs tabular-nums',
            tropLong ? 'font-medium text-destructive' : 'text-muted-foreground',
          )}
        >
          {compteur.longueur.toLocaleString('fr-FR')} /{' '}
          {compteur.maximum.toLocaleString('fr-FR')} caractères
          {/* Le texte n'est PAS tronque : il est refuse. Le dire evite de
              laisser croire qu'un copier-coller trop long sera coupe en
              silence -- et c'est la phrase que les deux ecrans portaient,
              gardee mot pour mot en la mettant en commun. */}
          {tropLong && (
            <span className="anime-apparition inline">
              {' — texte trop long : il n’est pas tronqué, il est refusé.'}
            </span>
          )}
        </p>
      )}
    </Habiller>
  )
}

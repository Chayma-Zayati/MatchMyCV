import { AlertTriangle } from 'lucide-react'

/**
 * « Section incertaine » — la réserve de découpage, par compétence (§18).
 *
 * Le moteur signale qu'il n'est pas sûr d'avoir découpé le CV correctement :
 * colonnes entrelacées, titre détaché par la mise en page (D-028). La preuve
 * affichée vient alors peut-être de la mauvaise section.
 *
 * **Il ne s'affiche que sur `false`, jamais sur `null`.** Les deux écrans qui
 * l'emploient reçoivent leur réserve de sources différentes — `Preuve.sectionReliable`
 * sur « Mon CV », `CompetenceResultat.sectionFiable` sur le classement — mais la
 * règle est la même : `null` veut dire qu'il n'y a aucune preuve à qualifier,
 * donc rien à dire. Afficher un doute non mesuré serait la même faute que
 * présenter une similarité sous le seuil comme un crédit partiel.
 *
 * Un seul composant pour les deux écrans, et c'est volontaire : deux badges
 * rédigés séparément finiraient par ne plus dire la même chose de la même
 * réserve.
 *
 * La couleur vient du jeton `semantic`, celui de l'étiquette « Proche », et
 * non d'une teinte Tailwind écrite en dur : c'est la seule des quatre dont le
 * contraste a été mesuré pour porter du texte sur son fond pâle (4,81:1), et
 * une valeur en dur échapperait au test des contrastes.
 */
export function BadgeSectionIncertaine({ className }: { className?: string }) {
  return (
    <p
      className={
        'inline-flex items-center gap-1 rounded bg-semantic-soft px-1.5 py-0.5 text-xs text-semantic' +
        (className ? ' ' + className : '')
      }
    >
      <AlertTriangle aria-hidden="true" className="size-3 shrink-0" />
      section incertaine : le découpage du CV était ambigu ici
    </p>
  )
}

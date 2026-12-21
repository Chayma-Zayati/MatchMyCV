import { cn } from 'cn'

/**
 * La marque : pastille jaune, nom, baseline.
 *
 * Extraite parce qu'elle apparaît à trois endroits — barre de navigation,
 * tiroir mobile, accueil — et qu'un logo qui change de taille d'un endroit à
 * l'autre se remarque immédiatement.
 */
export function MarqueMatchMyCV({
  avecBaseline = false,
  className,
}: {
  avecBaseline?: boolean
  className?: string
}) {
  return (
    <span className={cn('flex items-center gap-2.5', className)}>
      <span
        aria-hidden="true"
        className="flex size-9 items-center justify-center rounded-xl bg-accent font-display text-base font-bold text-accent-foreground"
      >
        M
      </span>
      <span>
        <span className="block font-display text-base leading-tight font-bold tracking-tight">
          MatchMyCV
        </span>
        {avecBaseline && (
          <span className="block text-[0.7rem] leading-tight text-muted-foreground">
            Matching expliqué
          </span>
        )}
      </span>
    </span>
  )
}

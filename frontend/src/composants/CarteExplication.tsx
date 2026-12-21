import { cn } from 'cn'

/**
 * La colonne latérale « en toute transparence » de la maquette : ce que
 * l'application va faire, dit AVANT qu'elle le fasse.
 *
 * Elle existe parce que l'explicabilité est le cœur du projet et qu'elle ne
 * doit pas commencer au résultat. Un dépôt de CV qui met plusieurs secondes
 * sans rien annoncer laisse croire à une panne ; les trois lignes de cette
 * carte disent ce qui se passe, dans l'ordre où cela se passe.
 *
 * Le composant ne contient AUCUN texte : il met en forme ce qu'on lui donne.
 * Y écrire les étapes du dépôt le rendrait inutilisable ailleurs, et c'est
 * exactement ce qu'on cherchait à éviter en l'extrayant.
 */
export function CarteExplication({
  titre,
  points,
  ton = 'clair',
  className,
}: {
  titre: string
  points: { titre: string; detail: React.ReactNode }[]
  /** `encre` pour la variante sombre, utilisée là où la page est déjà chargée. */
  ton?: 'clair' | 'encre'
  className?: string
}) {
  const sombre = ton === 'encre'

  return (
    <aside
      className={cn(
        'rounded-2xl p-5',
        sombre ? 'bg-encre text-encre-foreground' : 'bg-card ring-1 ring-foreground/10',
        className,
      )}
    >
      <h2
        className={cn(
          'text-xs font-semibold tracking-[0.12em] uppercase',
          sombre ? 'text-encre-muted' : 'text-muted-foreground',
        )}
      >
        {titre}
      </h2>
      <ol className="mt-4 space-y-4">
        {points.map((point, index) => (
          <li key={point.titre} className="flex gap-3">
            <span
              aria-hidden="true"
              className={cn(
                'mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-lg text-xs font-bold tabular-nums',
                sombre
                  ? 'bg-encre-accent text-encre-accent-foreground'
                  : 'bg-accent text-accent-foreground',
              )}
            >
              {index + 1}
            </span>
            <span className="min-w-0">
              <span className="block text-sm font-semibold">{point.titre}</span>
              <span
                className={cn(
                  'mt-0.5 block text-xs leading-relaxed',
                  sombre ? 'text-encre-muted' : 'text-muted-foreground',
                )}
              >
                {point.detail}
              </span>
            </span>
          </li>
        ))}
      </ol>
    </aside>
  )
}

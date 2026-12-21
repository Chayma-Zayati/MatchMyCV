/**
 * Le parcours en étapes numérotées, repris de la seconde maquette.
 *
 * Il répond à la question que pose une page d'accueil : qu'est-ce que je dois
 * faire, et dans quel ordre. Trois cartes numérotées le disent mieux qu'un
 * paragraphe, et la numérotation est portée par un `<ol>` — donc un lecteur
 * d'écran annonce « 1 sur 3 » sans que le chiffre jaune ait à être lu.
 */
export function EtapesParcours({
  etapes,
}: {
  etapes: { titre: string; detail: React.ReactNode }[]
}) {
  return (
    <ol className="grid gap-4 sm:grid-cols-3">
      {etapes.map((etape, index) => (
        <li
          key={etape.titre}
          className="rounded-2xl bg-card p-5 ring-1 ring-foreground/10"
        >
          <span
            aria-hidden="true"
            className="flex size-8 items-center justify-center rounded-lg bg-accent font-display text-sm font-bold text-accent-foreground tabular-nums"
          >
            {String(index + 1).padStart(2, '0')}
          </span>
          <h3 className="mt-3 font-display text-base font-semibold">{etape.titre}</h3>
          <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
            {etape.detail}
          </p>
        </li>
      ))}
    </ol>
  )
}

/**
 * L'en-tête d'un écran : libellé de parcours, titre, phrase d'introduction.
 *
 * Un seul composant pour les six écrans, et c'est l'essentiel de ce qui rend
 * l'application cohérente d'une page à l'autre. Avant la refonte, chaque écran
 * écrivait son propre `<h1 className="text-2xl font-semibold">` suivi d'un
 * `<p className="mt-1 text-sm text-muted-foreground">` : six copies, donc six
 * occasions de diverger, et c'est déjà arrivé (l'écran de dépôt portait un
 * en-tête à deux niveaux que personne d'autre n'avait).
 *
 * `eyebrow` est le petit libellé en capitales repris de la maquette. Il dit
 * DANS QUEL PARCOURS on se trouve — « parcours candidate », « entreprise » —
 * ce qui est la seule chose que la navigation ne peut pas montrer une fois
 * qu'on est sur la page.
 */
export function EnTetePage({
  eyebrow,
  titre,
  introduction,
  actions,
}: {
  eyebrow: string
  /** Peut contenir un `<Surligne>` : c'est le titre de la page, pas une chaîne. */
  titre: React.ReactNode
  introduction?: React.ReactNode
  /** Boutons ou liens alignés à droite sur grand écran. */
  actions?: React.ReactNode
}) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
      <div className="max-w-2xl">
        <p className="eyebrow">{eyebrow}</p>
        <h1 className="mt-2 font-display text-3xl font-bold tracking-tight text-balance sm:text-4xl">
          {titre}
        </h1>
        {introduction && (
          <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
            {introduction}
          </p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-3">{actions}</div>}
    </header>
  )
}

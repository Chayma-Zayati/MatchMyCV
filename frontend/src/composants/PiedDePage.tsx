/**
 * Le pied de page, sur fond d'encre.
 *
 * Il porte la VERSION DE CONFIGURATION, qui était dans le bas de l'ancienne
 * barre latérale. Elle ne pouvait pas disparaître avec elle : §13 dit qu'un
 * score sans l'identifiant de la configuration qui l'a produit n'est pas
 * interprétable, et c'est la seule mention visible sur tous les écrans. Elle
 * vient de l'API, jamais écrite en dur — la recopier ici créerait une seconde
 * source qui pourrait diverger du moteur.
 *
 * Les deux autres phrases ne sont pas du remplissage : « sans compte » et
 * « aucune donnée n'est envoyée à un service externe » décrivent deux
 * propriétés réelles du système (§27, §28), et ce sont les deux questions
 * qu'une personne se pose avant de déposer son CV.
 */
export function PiedDePage({ versionConfiguration }: { versionConfiguration: string | null }) {
  return (
    <footer className="mt-20 bg-encre text-encre-foreground">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-8 gap-y-4 px-6 py-8">
        <div>
          <p className="font-display text-sm font-semibold text-white">MatchMyCV</p>
          <p className="mt-1 text-xs text-encre-muted">
            Matching CV / offres, expliqué compétence par compétence.
          </p>
        </div>

        <ul className="flex flex-wrap gap-x-6 gap-y-1 text-xs text-encre-muted">
          <li>Sans compte, sans inscription</li>
          <li>Aucune donnée envoyée à un service externe</li>
          <li>
            {versionConfiguration
              ? `Configuration ${versionConfiguration}`
              : 'Configuration non encore lue'}
          </li>
        </ul>
      </div>
    </footer>
  )
}

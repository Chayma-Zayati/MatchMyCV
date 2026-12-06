import { Card, CardContent } from '@/components/ui/card'
import type { ConfigurationGelee } from '@/api/types'

/**
 * Les quatre poids et τ, LUS DANS L'API.
 *
 * Aucun nombre n'est écrit en dur ici. `GET /api/config` les lit dans
 * `config/frozen.yaml`, et c'est la raison d'être de cet endpoint : les écrire
 * dans ce fichier créerait une seconde source, et le jour où l'une bouge le
 * jury lirait à l'écran des poids que le moteur n'applique pas.
 *
 * Le front n'applique rien non plus : il n'y a pas une multiplication dans ce
 * composant (§15).
 */
const LIBELLES: Record<keyof ConfigurationGelee['poids'], { titre: string; detail: string }> = {
  skills: {
    titre: 'Compétences',
    detail: "ce que l'offre demande, retrouvé ou non dans votre CV, requis compté double",
  },
  projects: {
    titre: 'Projets',
    detail: 'vos deux projets les plus proches du contenu de l’offre',
  },
  education: {
    titre: 'Formation',
    detail: 'votre domaine de formation face au domaine de l’offre',
  },
  global: {
    titre: 'Profil global',
    detail: 'votre CV entier comparé à l’offre entière',
  },
}

export function CommentLeScoreEstCalcule({
  configuration,
}: {
  configuration: ConfigurationGelee | null
}) {
  if (!configuration) return null

  const { poids, seuilSemantique, configVersion } = configuration
  const ordre = (Object.keys(LIBELLES) as (keyof typeof LIBELLES)[]).sort(
    (a, b) => poids[b] - poids[a],
  )

  return (
    <Card>
      <CardContent className="space-y-4 pt-6">
        <h2 className="text-sm font-semibold">Comment le score est calculé</h2>

        <ul className="space-y-3">
          {ordre.map((cle) => (
            <li key={cle} className="flex gap-3">
              <span className="w-12 shrink-0 text-sm font-semibold tabular-nums text-primary">
                {Math.round(poids[cle] * 100)} %
              </span>
              <span className="min-w-0">
                <span className="block text-sm font-medium">{LIBELLES[cle].titre}</span>
                <span className="block text-xs text-muted-foreground">
                  {LIBELLES[cle].detail}
                </span>
              </span>
            </li>
          ))}
        </ul>

        <p className="border-t pt-3 text-xs text-muted-foreground">
          Une compétence de l’offre qui n’est pas dans votre CV peut encore être reconnue
          par proximité de sens, à partir d’une similarité de{' '}
          <span className="tabular-nums">{seuilSemantique.toFixed(2).replace('.', ',')}</span>.
          En dessous, elle est comptée comme absente : aucun crédit partiel.
        </p>

        {/*
          Les quatre etiquettes sous leur nom de code, EN PLUS du mot affiche a
          l'ecran. L'interface dit « Presente » ou « Absente », qui se comprend
          sans glossaire ; le rapport, lui, ecrit EXACT, ALIAS, SEMANTIC et
          MISSING (section 8). Les deux doivent se raccorder quelque part, sinon
          le jury lit un vocabulaire a l'ecran et un autre dans le document.
        */}
        <div className="border-t pt-3">
          <h3 className="text-xs font-semibold">Les quatre étiquettes</h3>
          <dl className="mt-2 space-y-1 text-xs text-muted-foreground">
            {[
              ['EXACT', 'Présente', 'écrite comme dans l’offre'],
              ['ALIAS', 'Présente, écrite autrement', '« Postgres » pour « PostgreSQL »'],
              ['SEMANTIC', 'Proche', 'rapprochée par le sens, au-dessus du seuil'],
              ['MISSING', 'Absente', 'sous le seuil : aucun crédit'],
            ].map(([code, mot, detail]) => (
              <div key={code} className="flex gap-2">
                <dt className="w-20 shrink-0 font-mono text-[0.7rem] text-foreground">
                  {code}
                </dt>
                <dd className="min-w-0">
                  <span className="text-foreground">{mot}</span> — {detail}
                </dd>
              </div>
            ))}
          </dl>
        </div>

        <p className="text-xs text-muted-foreground">
          Configuration <span className="font-medium">{configVersion}</span>. Aucun niveau de
          maîtrise n’est affiché : seules les preuves présentes dans votre CV le sont.
        </p>
      </CardContent>
    </Card>
  )
}

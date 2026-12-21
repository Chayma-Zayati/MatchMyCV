import { ArrowRight, ArrowUpRight, FileUp, Store } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { EtapesParcours } from '@/composants/EtapesParcours'
import { IllustrationHero } from '@/composants/IllustrationHero'
import { Surligne } from '@/composants/Surligne'
import { ETIQUETTES, ORDRE_ETIQUETTES } from '@/composants/etiquettes'

/**
 * L'ACCUEIL — la page qui dit ce que fait l'application, sans rien demander.
 *
 * Elle est née de la refonte du 2026-12-15, et c'est le seul écran ajouté :
 * l'adresse `/` portait jusque-là le DÉPÔT DU CV, donc la première chose que
 * voyait une personne arrivant sur l'application était une zone de dépôt de
 * document personnel, avant toute explication de ce qui en serait fait. La
 * seconde maquette sépare les deux, et elle a raison de le faire.
 *
 * AUCUN CHIFFRE INVENTÉ ICI, ET C'EST LA CONTRAINTE PRINCIPALE DE CET ÉCRAN.
 * Les maquettes d'accueil montrent une carte de résultat avec des scores
 * d'exemple — « 94 % », « 92 », « 84 ». Un score n'existe qu'au regard d'un CV
 * (§9) : en afficher un ici serait montrer une valeur que le moteur n'a pas
 * calculée, sur un CV qui n'existe pas. La carte de droite montre donc ce
 * qu'il y a de vrai à montrer sans CV : LE VOCABULAIRE des quatre étiquettes
 * de §8, lu dans la même table que les écrans de résultat.
 *
 * Les deux portes du bas reprennent la séparation des publics de la barre de
 * navigation (D-050) : une candidate dépose un CV, une entreprise publie une
 * offre, et ni l'une ni l'autre n'a de compte à créer.
 */
export function Accueil() {
  return (
    <div className="space-y-16">
      <section className="grid items-center gap-10 lg:grid-cols-[1.05fr_0.95fr]">
        <div>
          <p className="eyebrow">Matching CV / offres, expliqué</p>

          <h1 className="mt-4 font-display text-4xl leading-[1.08] font-bold tracking-tight text-balance sm:text-5xl">
            Votre CV, <Surligne>surligné</Surligne> face à chaque offre.
          </h1>

          <p className="mt-5 max-w-xl text-base leading-relaxed text-muted-foreground">
            Déposez votre CV : MatchMyCV classe tout le catalogue et montre,
            compétence par compétence, la phrase de votre CV qui fait monter — ou
            baisser — votre score. Rien n’est deviné : ce qui n’est pas écrit
            n’est pas compté.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Button asChild size="lg">
              <Link to="/depot">
                Déposer mon CV
                <ArrowRight aria-hidden="true" />
              </Link>
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link to="/offres">Parcourir le catalogue</Link>
            </Button>
          </div>

          <p className="mt-5 text-xs text-muted-foreground">
            Sans compte et sans inscription. Le catalogue est consultable sans
            déposer de CV, et une offre collée n’est jamais enregistrée.
          </p>
        </div>

        {/*
          L'illustration animee. Elle ne calcule rien : son contenu est
          l'exemple chiffre de §13 du cahier des charges, et la carte porte la
          mention « exemple » avant le nombre. Detail dans `IllustrationHero`.
        */}
        <IllustrationHero />
      </section>

      <section>
        <h2 className="font-display text-2xl font-bold tracking-tight">
          De votre CV aux bonnes offres
        </h2>
        <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
          Trois étapes, et vous gardez la main à chacune.
        </p>
        <div className="mt-6">
          <EtapesParcours
            etapes={[
              {
                titre: 'Déposez votre CV',
                detail:
                  'Un PDF textuel. Le moteur en extrait les compétences, les projets et la formation, et vous montre ce qu’il a compris avant toute comparaison.',
              },
              {
                titre: 'Comparez les offres',
                detail:
                  'Tout le catalogue est classé, sans exception, et le rang est affiché. L’ordre vient du moteur : il n’est jamais retrié à l’affichage.',
              },
              {
                titre: 'Vérifiez les preuves',
                detail:
                  'Chaque compétence retenue cite la phrase de votre CV qui la justifie. Celles qui manquent sont nommées, elles ne sont pas passées sous silence.',
              },
            ]}
          />
        </div>
      </section>

      <section className="grid items-start gap-8 lg:grid-cols-[0.95fr_1.05fr]">
        <div>
          <h2 className="font-display text-2xl font-bold tracking-tight">
            Quatre réponses possibles, par compétence
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
            Pour chaque compétence que l’offre demande, le moteur répond l’une de
            ces quatre choses — et jamais un niveau de maîtrise. Une compétence
            absente est nommée, pas passée sous silence ; une compétence
            rapprochée par le sens le dit, avec sa mesure.
          </p>
          <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
            Le nom de code à droite est celui qu’emploie le rapport : l’écran et
            le document parlent de la même chose.
          </p>
        </div>

        <div className="rounded-2xl bg-card p-6 ring-1 ring-foreground/10 lg:p-8">
          <p className="eyebrow">Ce que vous lirez sur chaque offre</p>

          <ul className="mt-4 space-y-3">
            {ORDRE_ETIQUETTES.map((etiquette) => {
              const { texte, detail, icone: Icone, classe } = ETIQUETTES[etiquette]
              return (
                <li key={etiquette} className="flex items-start gap-3">
                  <span
                    className={`mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-lg ${classe}`}
                  >
                    <Icone aria-hidden="true" className="size-4" />
                  </span>
                  <span className="min-w-0">
                    <span className="block text-sm font-semibold">{texte}</span>
                    <span className="block text-xs text-muted-foreground">
                      {detail}
                    </span>
                  </span>
                  <span className="ml-auto shrink-0 font-mono text-[0.7rem] text-muted-foreground">
                    {etiquette}
                  </span>
                </li>
              )
            })}
          </ul>

          <p className="mt-5 border-t border-border pt-4 text-xs text-muted-foreground">
            Aucun niveau de maîtrise n’est jamais affiché : une compétence est
            présente, proche ou absente, et c’est tout. Le seul pourcentage de
            cette page est celui de l’illustration ci-dessus, qui est un
            exemple — aucun score n’est calculé tant qu’aucun CV n’a été déposé.
          </p>
        </div>
      </section>

      {/* Les deux publics, et la meme separation que dans la barre de
          navigation : une candidate depose, une entreprise publie. */}
      <section className="grid gap-4 md:grid-cols-2">
        <article className="flex flex-col rounded-2xl bg-card p-6 ring-1 ring-foreground/10">
          <span
            aria-hidden="true"
            className="flex size-10 items-center justify-center rounded-xl bg-accent text-accent-foreground"
          >
            <FileUp className="size-5" />
          </span>
          <h2 className="mt-4 font-display text-lg font-semibold">
            Vous cherchez un stage ou un emploi
          </h2>
          <p className="mt-2 flex-1 text-sm leading-relaxed text-muted-foreground">
            Déposez votre CV pour obtenir le classement et les explications, ou
            collez le texte d’une offre trouvée ailleurs pour la comparer seule.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Button asChild>
              <Link to="/depot">
                Déposer mon CV
                <ArrowRight aria-hidden="true" />
              </Link>
            </Button>
            <Button asChild variant="ghost">
              <Link to="/offres">
                <Store aria-hidden="true" />
                Voir les offres
              </Link>
            </Button>
          </div>
        </article>

        <article className="flex flex-col rounded-2xl bg-encre p-6 text-encre-foreground">
          <span
            aria-hidden="true"
            className="flex size-10 items-center justify-center rounded-xl bg-encre-accent text-encre-accent-foreground"
          >
            <ArrowUpRight className="size-5" />
          </span>
          <h2 className="mt-4 font-display text-lg font-semibold text-white">
            Vous recrutez
          </h2>
          <p className="mt-2 flex-1 text-sm leading-relaxed text-encre-muted">
            Collez le texte de votre offre : le moteur en extrait les compétences
            et vous montre ce qu’il a compris. Aucune compétence à saisir, aucun
            compte à créer.
          </p>
          <div className="mt-5">
            <Button
              asChild
              className="bg-encre-accent text-encre-accent-foreground hover:bg-encre-accent/85"
            >
              <Link to="/publier">
                Publier une offre
                <ArrowUpRight aria-hidden="true" />
              </Link>
            </Button>
          </div>
        </article>
      </section>
    </div>
  )
}

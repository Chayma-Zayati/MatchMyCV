import { X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ChampSelect, ChampTexte } from '@/composants/champs'
import { TYPES_LISIBLES, nomDomaine } from '@/composants/libelles'

/**
 * Le filtre du catalogue (D-049), dans un rail à gauche.
 *
 * IL MASQUE DES LIGNES, IL N'EN RÉORDONNE AUCUNE. La distinction n'est pas
 * cosmétique : D-044 a écarté les filtres du CLASSEMENT et D-040 exige que le
 * catalogue entier y soit classé, quel que soit son effectif. Filtrer un
 * classement cacherait des offres dont le rang est un résultat publié ;
 * filtrer une liste descriptive ne cache aucun résultat. Un test fournit une
 * liste non triée et vérifie que l'ordre de l'API survit au filtrage.
 *
 * Les listes déroulantes sont construites à partir des offres REÇUES, et non
 * des douze domaines du schéma : proposer un domaine qui ne rendrait aucune
 * offre donnerait l'impression d'un catalogue vide.
 *
 * Le rail est le placement de la seconde maquette, et il a un avantage
 * mesurable sur la rangée horizontale qu'il remplace : les commandes ne
 * repoussent plus la première offre sous la ligne de flottaison.
 */

export const TOUS = '__tous__'

export interface EtatFiltre {
  type: string
  domaine: string
  texte: string
}

export const FILTRE_VIDE: EtatFiltre = { type: TOUS, domaine: TOUS, texte: '' }

export function filtreActif(filtre: EtatFiltre): boolean {
  return filtre.type !== TOUS || filtre.domaine !== TOUS || filtre.texte.trim() !== ''
}

export function FiltreOffres({
  filtre,
  onChangement,
  typesPresents,
  domainesPresents,
}: {
  filtre: EtatFiltre
  onChangement: (filtre: EtatFiltre) => void
  typesPresents: string[]
  domainesPresents: string[]
}) {
  const actif = filtreActif(filtre)

  return (
    <aside className="lg:sticky lg:top-24">
      {/*
        Un `fieldset` et non une section titree : `legend` groupe les commandes
        pour un lecteur d'ecran sans ajouter un titre de niveau 2, que le
        catalogue reserve aux intitules d'offre.
      */}
      <fieldset className="rounded-2xl bg-card p-5 ring-1 ring-foreground/10">
        <legend className="eyebrow px-1">Filtrer</legend>

        <div className="space-y-4">
          {/*
            Des champs natifs : accessibles au clavier sans une ligne de code,
            annonces par les lecteurs d'ecran, et pilotables dans les tests.
            Chaque commande porte un <label> VISIBLE -- un placeholder seul
            disparait des qu'on tape.
          */}
          <ChampTexte
            label="Rechercher"
            type="search"
            value={filtre.texte}
            placeholder="titre, entreprise, compétence…"
            onChange={(evenement) =>
              onChangement({ ...filtre, texte: evenement.target.value })
            }
          />

          <ChampSelect
            label="Type"
            value={filtre.type}
            premiere={{ valeur: TOUS, libelle: 'Tous' }}
            options={typesPresents.map((valeur) => ({
              valeur,
              libelle: TYPES_LISIBLES[valeur] ?? valeur,
            }))}
            onChange={(evenement) =>
              onChangement({ ...filtre, type: evenement.target.value })
            }
          />

          <ChampSelect
            label="Domaine"
            value={filtre.domaine}
            premiere={{ valeur: TOUS, libelle: 'Tous' }}
            options={domainesPresents.map((valeur) => ({
              valeur,
              libelle: nomDomaine(valeur),
            }))}
            onChange={(evenement) =>
              onChangement({ ...filtre, domaine: evenement.target.value })
            }
          />

          {actif && (
            /*
              `Button` et non un bouton restylé à la main : survol, appui et
              focus y sont écrits UNE FOIS, pour toute l'application. Celui-ci
              en portait une copie partielle — pas d'état d'appui, et un anneau
              de focus plus fin que celui des autres boutons.
            */
            <Button
              type="button"
              variant="outline"
              className="w-full"
              onClick={() => onChangement(FILTRE_VIDE)}
            >
              <X aria-hidden="true" className="size-3.5" />
              Tout afficher
            </Button>
          )}
        </div>
      </fieldset>
    </aside>
  )
}

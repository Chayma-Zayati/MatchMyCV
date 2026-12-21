import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { BarresSousScores } from '@/composants/BarresSousScores'

/*
  POURQUOI CE FICHIER EXISTE.

  Le 2026-12-09, l'etudiante a depose un vrai CV et a vu « Similarite globale
  100 % ». Le nombre etait JUSTE, et illisible : §9.5 etire la plage utile sur
  [0 ; 1], donc tout cosinus brut au-dela de b_global = 0,5596 s'affiche a
  100 %. Un plafond d'echelle se lisait comme « textes identiques ».

  La mention « maximum de l'echelle » ne vaut que pour les sous-scores qui
  passent par la calibration. Ce fichier verifie les deux moities de cette
  regle, et la seconde est la plus importante : un `education` a 1 est une
  VRAIE valeur (les domaines coincident, §9.3), et la nommer plafond ferait
  passer une mesure pour une saturation.
*/

const PLEIN = { skills: 1, projects: 1, education: 1, global: 1 }

describe('la mention « maximum de l’échelle »', () => {
  it('nomme le plafond des DEUX sous-scores calibrés, et d’eux seuls', () => {
    render(<BarresSousScores sousScores={PLEIN} nommerPlafond />)

    // §9.2 et §9.4 passent tous deux par cal() : un 1 peut y etre un plafond.
    expect(screen.getAllByText(/maximum de l’échelle/)).toHaveLength(2)
  })

  it('ne la met PAS sur « Compétences » ni sur « Formation », qui sont de vraies valeurs', () => {
    const { container } = render(<BarresSousScores sousScores={PLEIN} nommerPlafond />)

    // La mention suit sa barre : on lit les lignes dans l'ordre de §9.
    const lignes = [...container.querySelectorAll('dl > div')].map((d) => d.textContent ?? '')

    expect(lignes[0]).toContain('Compétences')
    expect(lignes[0]).not.toContain('maximum')
    expect(lignes[1]).toContain('Projets')
    expect(lignes[1]).toContain('maximum')
    expect(lignes[2]).toContain('Formation')
    expect(lignes[2]).not.toContain('maximum')
    expect(lignes[3]).toContain('Similarité globale')
    expect(lignes[3]).toContain('maximum')
  })

  it('ne la met que sur une valeur EXACTEMENT égale à 1', () => {
    // 0,9996 s'arrondit a 100 % a l'affichage, mais ce n'est pas le plafond :
    // dire « maximum » la serait faux. L'arrondi de §9.6 est une mise en forme,
    // pas une mesure.
    render(<BarresSousScores sousScores={{ ...PLEIN, global: 0.9996 }} nommerPlafond />)

    expect(screen.getAllByText(/maximum de l’échelle/)).toHaveLength(1)
  })

  it('reste muette sur les cartes du classement', () => {
    // Sept cartes repeteraient la meme phrase, et la colonne des valeurs fait
    // 3rem. La mention est reservee aux vues de detail.
    render(<BarresSousScores sousScores={PLEIN} />)

    expect(screen.queryByText(/maximum de l’échelle/)).not.toBeInTheDocument()
  })
})

describe('les quatre barres', () => {
  it('affiche les valeurs REÇUES sans rien recomposer', () => {
    // La somme ponderee de §9.6 n'est PAS recalculee ici : ce serait une
    // seconde implementation, que §15 interdit.
    render(
      <BarresSousScores
        sousScores={{ skills: 0.79, projects: 0.66, education: 1, global: 0.58 }}
      />,
    )

    expect(screen.getByText('79 %')).toBeInTheDocument()
    expect(screen.getByText('66 %')).toBeInTheDocument()
    expect(screen.getByText('58 %')).toBeInTheDocument()
  })

  it('remplace la barre « Formation » par une phrase quand le domaine manque (D-043)', () => {
    render(
      <BarresSousScores
        sousScores={{ skills: 0.5, projects: 0.5, education: 0, global: 0.5 }}
        educationEvaluable={false}
      />,
    )

    expect(screen.getByText(/non évaluable : domaine non précisé/)).toBeInTheDocument()
    // Surtout pas « 0 % » : une absence d'information n'est pas une mesure.
    expect(screen.queryByText('0 %')).not.toBeInTheDocument()
  })

  /*
    LA BARRE S'ARRÊTE SUR LA VALEUR DU MOTEUR, ET NULLE PART AILLEURS.

    Le remplissage est une animation CSS qui part de −100 % et finit sur
    `--decalage`. Ce test vérifie que cette borne d'arrivée est bien
    `-(100 − valeur) %`, c'est-à-dire exactement la position que Radix pose
    déjà pour la valeur reçue. Sans elle, l'animation pourrait s'achever sur un
    autre remplissage que le score — une valeur « plus impressionnante » qui ne
    serait plus celle du moteur.
  */
  it('fait finir l’animation sur la position du score reçu', () => {
    const { container } = render(
      <BarresSousScores
        sousScores={{ skills: 0.4286, projects: 0, education: 1, global: 0.7047 }}
      />,
    )

    const barres = [...container.querySelectorAll('[data-slot="progress"]')]
    const bornes = barres.map((b) => b.getAttribute('style'))

    // 43 %, 0 %, 100 %, 70 % -> les quatre bornes correspondantes.
    expect(bornes[0]).toContain('--decalage: -57%')
    expect(bornes[1]).toContain('--decalage: -100%')
    expect(bornes[2]).toContain('--decalage: -0%')
    expect(bornes[3]).toContain('--decalage: -30%')

    for (const barre of barres) {
      expect(barre.className).toContain('anime-barre')
    }
  })
})

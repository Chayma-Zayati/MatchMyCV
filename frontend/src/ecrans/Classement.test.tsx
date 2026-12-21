import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Classement } from './Classement'
import type { Classement as ClassementVue, Cv, Match } from '@/api/types'

const classer = vi.hoisted(() => vi.fn())
vi.mock('@/api/matchmycv', () => ({ classer }))

const CV: Cv = {
  id: 7,
  label: 'CV-07',
  synthetic: true,
  createdAt: '2026-12-06T10:00:00Z',
  skills: [],
  projects: [],
  education: [],
  warnings: [],
}

function offre(partiel: Partial<Match>): Match {
  return {
    id: 1,
    offreId: 'JOB-101',
    offreTitre: 'Offre',
    offreEntreprise: 'Entreprise',
    offreType: 'internship',
    offreDomaine: 'backend',
    score: 0.5,
    pourcentage: 50,
    sousScores: { skills: 0.5, projects: 0.5, education: 0.5, global: 0.5 },
    competences: [],
    avertissements: [],
    versionConfiguration: 'frozen-v1',
    educationEvaluable: true,
    calculeLe: '2026-12-06T10:00:00Z',
    ...partiel,
  }
}

function reponse(resultats: Match[]): ClassementVue {
  return {
    cvId: CV.id,
    cvLibelle: CV.label,
    versionConfiguration: 'frozen-v1',
    resultats,
  }
}

function monter(classement: ClassementVue | null, chemin = '/classement') {
  const onClassement = vi.fn()
  render(
    <MemoryRouter initialEntries={[chemin]}>
      <Classement
        cv={CV}
        configuration={null}
        classement={classement}
        onClassement={onClassement}
      />
    </MemoryRouter>,
  )
  return onClassement
}

afterEach(() => {
  classer.mockReset()
})

describe('le classement', () => {
  it("affiche les offres dans l'ordre rendu par l'API, sans les retrier", async () => {
    // Liste VOLONTAIREMENT pas triee par score decroissant. Le moteur rend un
    // ordre deja calcule (egalites departagees par identifiant d'offre) ; si
    // l'ecran triait de son cote, il corrigerait cet ordre -- donc il
    // reimplementerait le classement, ce que §15 interdit.
    monter(
      reponse([
        offre({ offreId: 'JOB-101', offreTitre: 'Premiere', pourcentage: 40 }),
        offre({ offreId: 'JOB-102', offreTitre: 'Deuxieme', pourcentage: 90 }),
        offre({ offreId: 'JOB-103', offreTitre: 'Troisieme', pourcentage: 60 }),
      ]),
    )

    const titres = screen.getAllByRole('heading', { level: 3 }).map((n) => n.textContent)
    expect(titres).toEqual([
      'Rang 1 : Premiere',
      'Rang 2 : Deuxieme',
      'Rang 3 : Troisieme',
    ])
  })

  it("annonce la fin du calcul dans une région « live », et pas seulement à l'écran", async () => {
    // Le classement arrive apres plusieurs secondes d'encodage, sans que rien
    // ne bouge au clavier. Sans region `live`, une personne qui utilise un
    // lecteur d'ecran entendrait « Calcul en cours » puis plus rien.
    classer.mockResolvedValue(reponse([offre({ offreTitre: 'Une offre' })]))
    monter(null)

    const attente = screen.getByRole('status')
    expect(attente).toHaveAttribute('aria-live', 'polite')
    expect(attente).toHaveTextContent(/Calcul en cours/)

    // Le resultat remonte au parent, qui le repasse en propriete : on remonte
    // l'ecran avec, plutot que d'attendre un re-rendu qui ne viendra pas ici.
    await waitFor(() => expect(classer).toHaveBeenCalled())
    cleanup()
    monter(reponse([offre({ offreTitre: 'Une offre' })]))

    const fini = screen.getByRole('status')
    expect(fini).toHaveAttribute('aria-live', 'polite')
    expect(fini).toHaveTextContent(/class[eé]es pour/i)
  })

  it('donne un nom au score de chaque carte', () => {
    // Le pourcentage est le chiffre le plus important de la carte ; sans
    // libelle, il est le seul a etre annonce sans dire de quoi il s'agit.
    monter(reponse([offre({ offreTitre: 'Une offre', pourcentage: 49 })]))

    expect(screen.getByText(/Score de correspondance/)).toBeInTheDocument()
  })

  it('distingue par le rang deux offres au même pourcentage (D-041)', () => {
    // Cas reel et non theorique : l'ecart consecutif le plus serre mesure au
    // test vaut 1,38e-5, donc deux offres peuvent porter le meme nombre a
    // l'ecran alors que leur ordre est juste.
    monter(
      reponse([
        offre({ offreId: 'JOB-101', offreTitre: 'Avant', score: 0.7614, pourcentage: 76 }),
        offre({ offreId: 'JOB-102', offreTitre: 'Apres', score: 0.7614, pourcentage: 76 }),
      ]),
    )

    const titres = screen.getAllByRole('heading', { level: 3 }).map((n) => n.textContent)
    expect(titres).toEqual(['Rang 1 : Avant', 'Rang 2 : Apres'])
    expect(screen.getAllByText('76')).toHaveLength(2)
  })

  it("n'offre aucun filtre type ni domaine (D-044)", () => {
    monter(reponse([offre({})]))

    expect(screen.queryAllByRole('combobox')).toHaveLength(0)
    expect(screen.queryAllByRole('searchbox')).toHaveLength(0)
    expect(screen.queryAllByRole('checkbox')).toHaveLength(0)
  })

  it('appelle le moteur une seule fois, puis réutilise le résultat', async () => {
    classer.mockResolvedValue(reponse([offre({})]))
    const onClassement = monter(null)

    await waitFor(() => expect(onClassement).toHaveBeenCalledTimes(1))
    expect(classer).toHaveBeenCalledExactlyOnceWith(CV.id)
  })

  it("ne redemande rien quand on ouvre le détail d'une offre", () => {
    // La regle « aucun second appel » (D-044) : un appel avec `jobId` rendrait
    // des valeurs a 1e-6 pres des premieres (D-035), donc la carte et son
    // panneau afficheraient deux nombres differents pour la meme offre.
    monter(reponse([offre({})]), '/classement/JOB-101')

    expect(classer).not.toHaveBeenCalled()
  })

  it('écrit « non évaluable » plutôt qu’un zéro quand le domaine manque', () => {
    monter(
      reponse([
        offre({
          educationEvaluable: false,
          sousScores: { skills: 0.8, projects: 0.4, education: 0, global: 0.5 },
        }),
      ]),
    )

    expect(screen.getByText(/non évaluable : domaine non précisé/)).toBeInTheDocument()
    // Le vrai zero du domaine `autre` (D-042) s'affiche, lui, comme un zero :
    // confondre les deux ferait passer une absence d'information pour une mesure.
    expect(screen.queryByLabelText(/^Formation : 0 %$/)).toBeNull()
  })

  it('affiche bien 0 % pour un vrai zéro de formation (D-042)', () => {
    monter(
      reponse([
        offre({
          educationEvaluable: true,
          sousScores: { skills: 0.8, projects: 0.4, education: 0, global: 0.5 },
        }),
      ]),
    )

    expect(screen.getByLabelText('Formation : 0 %')).toBeInTheDocument()
    expect(screen.queryByText(/non évaluable/)).toBeNull()
  })

  it('signale les réserves du moteur sans les masquer', () => {
    const carte = monter(
      reponse([offre({ avertissements: ['Découpage des sections incertain'] })]),
    )
    void carte
    expect(screen.getByText('1 réserve')).toBeInTheDocument()
  })

  it("montre l'erreur du serveur et propose de réessayer", async () => {
    classer.mockRejectedValue(new Error('Le serveur est injoignable.'))
    monter(null)

    expect(
      await screen.findByText(/Le serveur est injoignable\./),
    ).toBeInTheDocument()
    const alerte = screen.getByRole('alert')
    expect(within(alerte).getByRole('button', { name: /Réessayer/ })).toBeInTheDocument()
  })
})

describe('les étapes pendant le calcul', () => {
  /*
    LES TROIS PREMIÈRES ÉTAPES SONT CONFIRMÉES PAR UNE RÉPONSE DÉJÀ REÇUE.

    Le CV a été déposé : ses compétences, ses projets et sa formation sont
    dans `cv`. Les afficher comme terminées n'est donc pas une supposition, et
    les nombres affichés viennent de cette réponse — le test le prouve en
    fournissant un CV dont les effectifs sont reconnaissables.
  */
  it('tient les étapes du CV pour terminées, avec SES nombres', () => {
    classer.mockReturnValue(new Promise(() => {}))
    render(
      <MemoryRouter initialEntries={['/classement']}>
        <Classement
          cv={{
            ...CV,
            skills: Array.from({ length: 11 }, () => ({})) as Cv['skills'],
            projects: ['Projet A', 'Projet B', 'Projet C'],
            education: [{}] as Cv['education'],
          }}
          configuration={null}
          classement={null}
          onClassement={vi.fn()}
        />
      </MemoryRouter>,
    )

    const etapes = within(
      screen.getByRole('list', { name: /étapes du traitement/i }),
    ).getAllByRole('listitem')

    expect(etapes[1]).toHaveTextContent('11 compétences reconnues.')
    expect(etapes[2]).toHaveTextContent('3 projets, 1 formation.')
    // Et l'appel en vol : les deux dernieres ensemble, sans ordre invente.
    expect(etapes[3]).toHaveTextContent('Calcul des similarités — en cours')
    expect(etapes[4]).toHaveTextContent('Classement des résultats — en cours')
  })

  it('n’affiche aucun pourcentage d’avancement pendant le calcul', () => {
    classer.mockReturnValue(new Promise(() => {}))
    render(
      <MemoryRouter initialEntries={['/classement']}>
        <Classement
          cv={CV}
          configuration={null}
          classement={null}
          onClassement={vi.fn()}
        />
      </MemoryRouter>,
    )

    const liste = screen.getByRole('list', { name: /étapes du traitement/i })
    expect(liste.textContent).not.toMatch(/%/)
    // Et la note dit POURQUOI il n'y en a pas.
    expect(
      screen.getByText(/aucun avancement intermédiaire n’est transmis/i),
    ).toBeInTheDocument()
  })
})

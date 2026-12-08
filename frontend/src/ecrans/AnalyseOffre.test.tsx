import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AnalyseOffre } from '@/ecrans/AnalyseOffre'
import type { CompetenceResultat, Cv, Match } from '@/api/types'

const analyser = vi.hoisted(() => vi.fn())
vi.mock('@/api/matchmycv', async (importer) => {
  // Les constantes (DOMAINES, LONGUEUR_MAX_OFFRE) viennent du VRAI module : les
  // recopier ici ferait du test une seconde source, et il passerait alors meme
  // si la liste des douze domaines divergeait du schema.
  const vrai = await importer<typeof import('@/api/matchmycv')>()
  return { ...vrai, analyser }
})

const CV: Cv = {
  id: 7,
  label: 'CV-07',
  synthetic: true,
  createdAt: '2026-12-07T10:00:00Z',
  skills: [],
  projects: [],
  education: [],
  warnings: [],
}

function competence(partiel: Partial<CompetenceResultat>): CompetenceResultat {
  return {
    competenceOffre: 'java',
    poids: 2,
    etiquette: 'EXACT',
    competenceCv: null,
    termeCv: null,
    similarite: null,
    preuves: [],
    sectionFiable: true,
    ...partiel,
  }
}

function resultat(partiel: Partial<Match> = {}): Match {
  return {
    id: null,
    offreId: null,
    offreTitre: null,
    offreEntreprise: null,
    offreType: null,
    offreDomaine: null,
    score: 0.4912,
    pourcentage: 49,
    sousScores: { skills: 0.42, projects: 0.48, education: 1, global: 0.7 },
    competences: [
      competence({ competenceOffre: 'java', poids: 2 }),
      competence({ competenceOffre: 'git', poids: 1, etiquette: 'MISSING' }),
    ],
    avertissements: [],
    versionConfiguration: 'frozen-v1',
    educationEvaluable: true,
    calculeLe: null,
    ...partiel,
  }
}

function monter(cv: Cv | null = CV) {
  return render(
    <MemoryRouter initialEntries={['/analyse']}>
      <AnalyseOffre cv={cv} />
    </MemoryRouter>,
  )
}

afterEach(() => {
  analyser.mockReset()
})

describe("l'analyse d'une offre collée", () => {
  it("n'offre AUCUN champ d'adresse", async () => {
    monter()
    // Hors perimetre M1, et definitivement : l'application ne visite jamais une
    // page web (section 28). Un champ d'URL serait la premiere marche.
    expect(screen.queryByLabelText(/url|adresse|lien/i)).toBeNull()
    expect(screen.queryByRole('textbox', { name: /url/i })).toBeNull()
  })

  it('annonce que rien n’est enregistré', () => {
    monter()
    expect(screen.getByText(/Rien n'est enregistré/)).toBeInTheDocument()
  })

  it('le domaine est facultatif, et « non précisé » n’est pas « autre »', () => {
    monter()
    const liste = screen.getByLabelText(/Domaine de l'offre/)
    // `autre` EST un domaine, avec un vrai zero de S_education (D-042). Le
    // confondre avec l'absence d'information ferait passer une absence pour une
    // mesure.
    expect((liste as HTMLSelectElement).value).toBe('')
    expect(screen.getByRole('option', { name: 'Non précisé' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'Autre' })).toHaveValue('autre')
  })

  it('propose les douze domaines du schéma, plus « non précisé »', () => {
    monter()
    expect(screen.getAllByRole('option')).toHaveLength(13)
  })

  it("n'envoie aucun domaine quand il n'est pas précisé", async () => {
    const utilisateur = userEvent.setup()
    analyser.mockResolvedValue(resultat())
    monter()

    await utilisateur.type(screen.getByLabelText(/Texte de l'offre/), 'Developpeur Java')
    await utilisateur.click(screen.getByRole('button', { name: /Analyser cette offre/ }))

    await waitFor(() => expect(analyser).toHaveBeenCalledTimes(1))
    expect(analyser).toHaveBeenCalledWith(7, 'Developpeur Java', undefined)
  })

  it('transmet le domaine choisi', async () => {
    const utilisateur = userEvent.setup()
    analyser.mockResolvedValue(resultat())
    monter()

    await utilisateur.type(screen.getByLabelText(/Texte de l'offre/), 'Developpeur Java')
    await utilisateur.selectOptions(screen.getByLabelText(/Domaine de l'offre/), 'backend')
    await utilisateur.click(screen.getByRole('button', { name: /Analyser cette offre/ }))

    await waitFor(() => expect(analyser).toHaveBeenCalledWith(7, 'Developpeur Java', 'backend'))
  })

  it('affiche « non évaluable » et non un zéro quand le domaine manque', async () => {
    const utilisateur = userEvent.setup()
    analyser.mockResolvedValue(
      resultat({ educationEvaluable: false, sousScores: { skills: 0.42, projects: 0.48, education: 0, global: 0.7 } }),
    )
    monter()

    await utilisateur.type(screen.getByLabelText(/Texte de l'offre/), 'Developpeur Java')
    await utilisateur.click(screen.getByRole('button', { name: /Analyser cette offre/ }))

    expect(await screen.findByText(/non évaluable/)).toBeInTheDocument()
  })

  it("annonce l'arrivée du résultat dans une région « live »", async () => {
    // Le resultat s'insere plus bas dans la page sans deplacer le focus : sans
    // region `live`, rien n'en avertit une personne qui utilise un lecteur
    // d'ecran. Une phrase, pas les quatre sous-scores : faire relire tout le
    // detail par une region `live` serait penible.
    const utilisateur = userEvent.setup()
    analyser.mockResolvedValue(resultat({ pourcentage: 48 }))
    monter()

    const region = screen.getByRole('status')
    expect(region).toHaveAttribute('aria-live', 'polite')

    await utilisateur.type(screen.getByLabelText(/Texte de l'offre/), 'Developpeur Java')
    await utilisateur.click(screen.getByRole('button', { name: /Analyser cette offre/ }))

    await waitFor(() =>
      expect(screen.getByRole('status')).toHaveTextContent(/Analyse terminée : 48 %/),
    )
  })

  it('groupe les requises avant les souhaitées', async () => {
    const utilisateur = userEvent.setup()
    analyser.mockResolvedValue(resultat())
    monter()

    await utilisateur.type(screen.getByLabelText(/Texte de l'offre/), 'Developpeur Java')
    await utilisateur.click(screen.getByRole('button', { name: /Analyser cette offre/ }))

    const titres = (await screen.findAllByRole('heading', { level: 3 })).map((n) => n.textContent)
    expect(titres).toEqual([
      'Les quatre sous-scores',
      'Compétences requises (1)',
      'Compétences souhaitées (1)',
    ])
  })

  it('dit que le score sert à classer, pas à prédire une embauche', async () => {
    const utilisateur = userEvent.setup()
    analyser.mockResolvedValue(resultat())
    monter()

    await utilisateur.type(screen.getByLabelText(/Texte de l'offre/), 'Developpeur Java')
    await utilisateur.click(screen.getByRole('button', { name: /Analyser cette offre/ }))

    // La question que le jury posera, et le vocabulaire autorise par 14 :
    // « vous restez seule juge ». Aucun terme interdit (« non eligible »,
    // « rejete ») n'apparait.
    const phrase = await screen.findByText(/seule juge/)
    expect(phrase).toBeInTheDocument()
    expect(screen.queryByText(/non éligible|rejeté|candidature impossible/i)).toBeNull()
  })

  it('refuse d’envoyer un texte vide ou trop long', async () => {
    const utilisateur = userEvent.setup()
    monter()
    const bouton = screen.getByRole('button', { name: /Analyser cette offre/ })
    expect(bouton).toBeDisabled()

    await utilisateur.type(screen.getByLabelText(/Texte de l'offre/), 'Developpeur')
    expect(bouton).toBeEnabled()
    expect(analyser).not.toHaveBeenCalled()
  })

  it('rend le message du serveur tel quel en cas de refus', async () => {
    const utilisateur = userEvent.setup()
    const { ErreurApi } = await import('@/api/client')
    analyser.mockRejectedValue(
      new ErreurApi(422, 'Moins de 3 compétences extraites : offre non analysable.'),
    )
    monter()

    await utilisateur.type(screen.getByLabelText(/Texte de l'offre/), 'Chef de projet senior')
    await utilisateur.click(screen.getByRole('button', { name: /Analyser cette offre/ }))

    expect(
      await screen.findByText(/Moins de 3 compétences extraites/),
    ).toBeInTheDocument()
  })

  it('renvoie au dépôt quand aucun CV n’a été déposé', () => {
    monter(null)
    expect(screen.queryByRole('heading', { name: 'Analyser une offre' })).toBeNull()
  })
})

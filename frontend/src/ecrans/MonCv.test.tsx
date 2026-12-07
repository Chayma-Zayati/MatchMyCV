import { render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { MonCv } from '@/ecrans/MonCv'
import type { CompetenceCv, Cv, Preuve } from '@/api/types'

function preuve(partiel: Partial<Preuve> = {}): Preuve {
  return {
    term: 'Spring Boot',
    section: 'PROJETS',
    sectionTitle: 'Projets',
    excerpt: 'Projet Gestion de stock avec Spring Boot',
    position: 120,
    sectionReliable: true,
    ...partiel,
  }
}

function competence(partiel: Partial<CompetenceCv> = {}): CompetenceCv {
  return {
    skillId: 'spring-boot',
    label: 'Spring Boot',
    category: 'framework',
    terms: ['Spring Boot'],
    evidence: [preuve()],
    ...partiel,
  }
}

function cv(partiel: Partial<Cv> = {}): Cv {
  return {
    id: 7,
    label: 'CV-07',
    synthetic: true,
    createdAt: '2026-12-07T10:00:00Z',
    skills: [competence()],
    projects: ['Gestion de stock', 'Portail de reservation'],
    education: [{ degree: 'Licence en informatique', fieldDomain: 'informatique' }],
    warnings: [],
    ...partiel,
  }
}

function monter(valeur: Cv | null) {
  return render(
    <MemoryRouter initialEntries={['/cv']}>
      <MonCv cv={valeur} />
    </MemoryRouter>,
  )
}

describe('« Mon CV »', () => {
  it("n'affiche AUCUNE offre ni aucun score", () => {
    monter(cv())
    // C'est la propriete de cet ecran (section 18) : le CV tel que le moteur
    // l'a lu, sans qu'aucun score ne colore la lecture. Un terme mal extrait se
    // repere ici, pas dans un classement.
    //
    // On cherche ce qu'une OFFRE apporterait a l'ecran -- un pourcentage, un
    // identifiant d'offre, un rang -- et non le mot « offre », qui apparait
    // legitimement dans l'explication du sous-score Formation (« comparé à
    // celui de l'offre »). Un test qui interdirait le mot interdirait aussi de
    // l'expliquer.
    expect(screen.queryByText(/%/)).toBeNull()
    expect(screen.queryByText(/JOB-\d+/)).toBeNull()
    expect(screen.queryByText(/\bRang\b/i)).toBeNull()
    expect(screen.queryByText(/correspondance/i)).toBeNull()
  })

  it("montre l'identifiant canonique ET les écritures du CV", () => {
    monter(cv({ skills: [competence({ terms: ['Postgres', 'PostgreSQL'] })] }))
    // La normalisation de 7.4, rendue visible : c'est ce que l'ablation
    // `- normalization` retire.
    expect(screen.getByText('spring-boot')).toBeInTheDocument()
    expect(screen.getByText(/« Postgres »/)).toBeInTheDocument()
    expect(screen.getByText(/« PostgreSQL »/)).toBeInTheDocument()
  })

  it('écrit chaque preuve en clair, avec sa section', () => {
    monter(cv())
    expect(
      screen.getByText(/Projet Gestion de stock avec Spring Boot/),
    ).toBeInTheDocument()
    expect(screen.getByText('Projets')).toBeInTheDocument()
  })

  it('pose le badge « section incertaine » dès QU UNE preuve est douteuse', () => {
    // Pessimiste a dessein, comme l'enveloppe : n'avertir que si TOUTES les
    // preuves sont douteuses tairait le cas le plus frequent.
    monter(
      cv({
        skills: [
          competence({
            evidence: [preuve(), preuve({ sectionReliable: false, excerpt: 'colonne de droite' })],
          }),
        ],
      }),
    )
    expect(screen.getByText(/section incertaine/)).toBeInTheDocument()
    expect(screen.getByText(/découpage incertain/)).toBeInTheDocument()
  })

  it('ne pose aucun badge quand toutes les preuves sont sûres', () => {
    monter(cv())
    expect(screen.queryByText(/section incertaine/)).toBeNull()
  })

  it('montre les avertissements du moteur sans rien déplier', () => {
    // Six CV de test sur douze sont signales non fiables (section 31) : masquer
    // la reserve donnerait une fausse impression de surete.
    monter(cv({ warnings: ['Découpage des sections incertain (deux colonnes)'] }))
    expect(screen.getByText(/deux colonnes/)).toBeInTheDocument()
  })

  it("dit que zéro projet est le comportement prévu, pas une panne", () => {
    monter(cv({ projects: [] }))
    expect(screen.getByText(/comportement prévu/)).toBeInTheDocument()
  })

  it("rappelle que le NIVEAU du diplôme n'entre pas dans le sous-score", () => {
    monter(cv())
    const formation = screen.getByRole('heading', { name: /Formation/ }).parentElement
    expect(within(formation as HTMLElement).getByText(/niveau/)).toBeInTheDocument()
    expect(screen.getByText('informatique')).toBeInTheDocument()
  })

  it("n'affiche aucun niveau de maîtrise par compétence (§13)", () => {
    monter(cv())
    expect(screen.queryByText(/\d+\s*%/)).toBeNull()
  })

  it('renvoie au dépôt quand aucun CV n’a été déposé', () => {
    monter(null)
    expect(screen.queryByRole('heading', { name: 'Mon CV' })).toBeNull()
  })
})

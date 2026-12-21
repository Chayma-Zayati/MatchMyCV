import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { PublierOffre } from '@/ecrans/PublierOffre'
import { ErreurApi } from '@/api/client'
import type { Offre } from '@/api/types'

/*
  L'ecran de publication (D-050). Quatre proprietes comptent plus que
  l'affichage du formulaire :

  1. AUCUN CHAMP D'ADRESSE, et aucune mention d'un lien. §28 met l'URL d'offre
     hors perimetre M1 et §29 en fait un critere d'acceptation.
  2. AUCUNE COMPETENCE SAISIE. C'est le moteur qui les extrait (§7.6) ; les
     faire saisir ferait du formulaire une seconde source.
  3. LE REFUS A MOINS DE TROIS COMPETENCES EST MONTRE AVEC LE MESSAGE DU
     SERVEUR, pas reecrit -- seul le moteur sait pourquoi.
  4. APRES SUCCES, L'ECRAN MONTRE CE QUE LE MOTEUR A COMPRIS. C'est la
     contrepartie du refus, et le seul moyen de corriger une annonce.
*/

vi.mock('@/api/matchmycv', async () => {
  const vrai = await vi.importActual<typeof import('@/api/matchmycv')>('@/api/matchmycv')
  // Les constantes (DOMAINES, TYPES_OFFRE, LONGUEUR_MAX_OFFRE) viennent du VRAI
  // module : les simuler ferait passer le test meme si elles divergeaient du
  // schema, que des tests Java tiennent alignes.
  return { ...vrai, publierOffre: vi.fn() }
})

const { publierOffre } = await import('@/api/matchmycv')
const publier = vi.mocked(publierOffre)

const PUBLIEE: Offre = {
  id: 8,
  offreId: 'JOB-108',
  titre: 'Stage développeur back end',
  entreprise: 'Entreprise de test',
  type: 'internship',
  domaine: 'backend',
  localisation: 'Sousse',
  description: 'Java, Spring Boot et PostgreSQL.',
  competences: [
    { competenceId: 'java', libelle: 'Java', termeOffre: 'Java', exigence: 'REQUIRED' },
    {
      competenceId: 'spring-boot',
      libelle: 'Spring Boot',
      termeOffre: 'Spring Boot',
      exigence: 'REQUIRED',
    },
    {
      competenceId: 'docker',
      libelle: 'Docker',
      termeOffre: 'Docker',
      exigence: 'PREFERRED',
    },
  ],
}

function afficher() {
  return render(
    <MemoryRouter>
      <PublierOffre />
    </MemoryRouter>,
  )
}

/** Remplit le minimum exigé, sans envoyer. */
async function remplir() {
  await userEvent.type(screen.getByLabelText(/intitulé du poste/i), 'Stage développeur back end')
  await userEvent.type(screen.getByLabelText(/^entreprise/i), 'Entreprise de test')
  await userEvent.selectOptions(screen.getByLabelText(/type d’opportunité/i), 'internship')
  await userEvent.selectOptions(screen.getByLabelText(/^domaine/i), 'backend')
  await userEvent.type(screen.getByLabelText(/texte de l’offre/i), 'Java, Spring Boot, PostgreSQL.')
}

afterEach(() => {
  publier.mockReset()
})

describe("l'écran Publier une opportunité", () => {
  it('ne demande AUCUNE adresse et n’en mentionne aucune', () => {
    const { container } = afficher()

    // Ni champ, ni libellé, ni texte d'aide : §28 et §29.
    expect(container.querySelector('input[type="url"]')).toBeNull()
    for (const interdit of ['http', 'lien de l’offre', 'adresse de l’offre', 'URL']) {
      expect(container.textContent).not.toContain(interdit)
    }
    expect(screen.queryByLabelText(/lien|url|adresse web/i)).toBeNull()
  })

  it('ne demande AUCUNE compétence : c’est le moteur qui les extrait', () => {
    afficher()

    expect(screen.queryByLabelText(/compétences? (requises?|souhaitées?|de l’offre)/i)).toBeNull()
    expect(screen.getByText(/le moteur en extrait les compétences/i)).toBeInTheDocument()
  })

  it('ne demande ni compte ni mot de passe, et le dit', () => {
    const { container } = afficher()

    expect(container.querySelector('input[type="password"]')).toBeNull()
    expect(screen.queryByLabelText(/mot de passe|identifiant|courriel|e-?mail/i)).toBeNull()
    expect(screen.getByText(/pas de compte à créer/i)).toBeInTheDocument()
  })

  it('refuse d’envoyer tant qu’un champ obligatoire manque', async () => {
    afficher()
    const bouton = screen.getByRole('button', { name: /publier l’offre/i })
    expect(bouton).toBeDisabled()

    await remplir()
    expect(bouton).toBeEnabled()
  })

  it('envoie exactement les six champs, sans identifiant ni origine', async () => {
    publier.mockResolvedValue(PUBLIEE)
    afficher()
    await remplir()
    await userEvent.type(screen.getByLabelText(/localisation/i), 'Sousse')
    await userEvent.click(screen.getByRole('button', { name: /publier l’offre/i }))

    await waitFor(() => expect(publier).toHaveBeenCalledTimes(1))
    const envoye = publier.mock.calls[0][0]
    expect(Object.keys(envoye).sort()).toEqual([
      'description',
      'domaine',
      'entreprise',
      'localisation',
      'titre',
      'type',
    ])
    expect(envoye.type).toBe('internship')
    expect(envoye.domaine).toBe('backend')
  })

  it('montre ce que le moteur a compris, requises avant souhaitées', async () => {
    publier.mockResolvedValue(PUBLIEE)
    afficher()
    await remplir()
    await userEvent.click(screen.getByRole('button', { name: /publier l’offre/i }))

    await waitFor(() => expect(screen.getByText(/offre publiée/i)).toBeInTheDocument())
    expect(screen.getByText('JOB-108', { exact: false })).toBeInTheDocument()
    expect(screen.getByText(/compétences requises \(2\)/i)).toBeInTheDocument()
    expect(screen.getByText(/compétences souhaitées \(1\)/i)).toBeInTheDocument()

    // L'ordre a l'ecran : les requises d'abord. C'est §13, et c'est aussi ce
    // qui compte pour l'entreprise -- une competence souhaitee pese moitie.
    const texte = document.body.textContent ?? ''
    expect(texte.indexOf('requises')).toBeLessThan(texte.indexOf('souhaitées'))
  })

  it('n’affiche AUCUN pourcentage : il n’y a pas de score sans CV', async () => {
    publier.mockResolvedValue(PUBLIEE)
    const { container } = afficher()
    await remplir()
    await userEvent.click(screen.getByRole('button', { name: /publier l’offre/i }))

    await waitFor(() => expect(screen.getByText(/offre publiée/i)).toBeInTheDocument())
    expect(container.textContent).not.toContain('%')
  })

  it('vide le formulaire après succès, pour ne pas publier deux fois sans le vouloir', async () => {
    publier.mockResolvedValue(PUBLIEE)
    afficher()
    await remplir()
    await userEvent.click(screen.getByRole('button', { name: /publier l’offre/i }))

    await waitFor(() => expect(screen.getByText(/offre publiée/i)).toBeInTheDocument())
    expect(screen.getByLabelText(/intitulé du poste/i)).toHaveValue('')
    expect(screen.getByLabelText(/texte de l’offre/i)).toHaveValue('')
  })

  it('montre le message du serveur TEL QUEL quand l’offre est trop pauvre', async () => {
    // §7.6, 422. Le message vient du moteur : lui seul sait pourquoi. L'ecran
    // ajoute quoi faire, il ne reecrit pas le diagnostic.
    publier.mockRejectedValueOnce(
      new ErreurApi(422, 'Offre refusée : 2 compétences extraites, minimum 3.'),
    )
    afficher()
    await remplir()
    await userEvent.click(screen.getByRole('button', { name: /publier l’offre/i }))

    await waitFor(() =>
      expect(screen.getByText(/2 compétences extraites, minimum 3/i)).toBeInTheDocument(),
    )
    expect(screen.getByText(/nommez explicitement les technologies/i)).toBeInTheDocument()
  })

  it('prévient que « autre » annule le sous-score de formation (D-042)', async () => {
    afficher()
    expect(screen.queryByText(/vaudra 0 pour tous les candidats/i)).toBeNull()

    await userEvent.selectOptions(screen.getByLabelText(/^domaine/i), 'autre')

    expect(screen.getByText(/vaudra 0 pour tous les candidats/i)).toBeInTheDocument()
  })

  it('refuse un texte au-delà du plafond sans le tronquer', async () => {
    const { LONGUEUR_MAX_OFFRE } = await import('@/api/matchmycv')
    afficher()
    await remplir()

    const champ = screen.getByLabelText(/texte de l’offre/i)
    await userEvent.clear(champ)
    // `paste` plutot que `type` : 20 001 frappes simulees prendraient des minutes.
    await userEvent.click(champ)
    await userEvent.paste('a'.repeat(LONGUEUR_MAX_OFFRE + 1))

    expect(screen.getByText(/il n’est pas tronqué, il est refusé/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /publier l’offre/i })).toBeDisabled()
    expect(publier).not.toHaveBeenCalled()
  })

  it('marque VISIBLEMENT les champs obligatoires, et eux seuls', () => {
    const { container } = afficher()

    // Cinq champs obligatoires (§18.6) : intitule, entreprise, type, domaine,
    // texte. La localisation est facultative -- un asterisque de plus la
    // rendrait obligatoire a l'ecran sans l'etre dans le code.
    const etoiles = container.querySelectorAll('label span[aria-hidden="true"]')
    expect(etoiles).toHaveLength(5)
    for (const etoile of etoiles) {
      expect(etoile).toHaveTextContent('*')
      expect(etoile.className).toContain('text-destructive')
    }
    // L'asterisque n'est pas l'information : `required` l'est.
    expect(screen.getByLabelText(/intitulé du poste/i)).toBeRequired()
    expect(screen.getByLabelText(/localisation/i)).not.toBeRequired()
  })

  it('pose une transition de bordure sur chaque champ, jamais sur un seul écran', () => {
    afficher()

    for (const champ of [
      screen.getByLabelText(/intitulé du poste/i),
      screen.getByLabelText(/^domaine/i),
      screen.getByLabelText(/texte de l’offre/i),
    ]) {
      // Les trois formes de champ partagent `CLASSES_CHAMP` : la transition y
      // est ecrite une fois, donc elle vaut aussi pour les autres ecrans.
      expect(champ.className).toContain('transition-[border-color,box-shadow]')
      expect(champ.className).toContain('border-input')
    }
  })

  it('n’ajoute AUCUN tag de compétence saisi à la main, même après succès', async () => {
    publier.mockResolvedValue(PUBLIEE)
    afficher()
    await remplir()
    await userEvent.click(screen.getByRole('button', { name: /publier l’offre/i }))

    await waitFor(() => expect(screen.getByText(/offre publiée/i)).toBeInTheDocument())

    // Les pastilles sont celles que le MOTEUR rend : ni champ pour en ajouter,
    // ni bouton pour en retirer. §18.6 et D-050 -- une offre corrigee a la main
    // ne dirait plus ce que le moteur en a compris.
    expect(screen.queryByLabelText(/ajouter une compétence|compétence/i)).toBeNull()
    expect(screen.queryByRole('button', { name: /ajouter|retirer|supprimer/i })).toBeNull()
    expect(screen.getByText('Java')).toBeInTheDocument()
  })

  it('fait apparaître les pastilles du moteur une à une, requises d’abord', async () => {
    publier.mockResolvedValue(PUBLIEE)
    afficher()
    await remplir()
    await userEvent.click(screen.getByRole('button', { name: /publier l’offre/i }))

    await waitFor(() => expect(screen.getByText(/offre publiée/i)).toBeInTheDocument())

    // Le decalage suit le RANG, et la file des souhaitees reprend apres les
    // requises : une pastille souhaitee ne peut pas apparaitre avant une
    // requise. 2 requises, donc la souhaitee est la troisieme (2 x 45 ms).
    expect(screen.getByText('Java')).toHaveStyle({ animationDelay: '0ms' })
    expect(screen.getByText('Spring Boot')).toHaveStyle({ animationDelay: '45ms' })
    expect(screen.getByText('Docker')).toHaveStyle({ animationDelay: '90ms' })
    expect(screen.getByText('Docker').className).toContain('anime-apparition')
  })

  it('annonce l’attente dans une région vocalisée', async () => {
    publier.mockReturnValue(new Promise(() => {}))
    afficher()
    await remplir()
    await userEvent.click(screen.getByRole('button', { name: /publier l’offre/i }))

    const region = screen.getByRole('status')
    expect(region).toHaveAttribute('aria-live', 'polite')
    await waitFor(() => expect(region).toHaveTextContent(/extrait les compétences/i))
  })
})

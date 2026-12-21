import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Loader2, LogIn, UserPlus } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { CarteExplication } from '@/composants/CarteExplication'
import { EnTetePage } from '@/composants/EnTetePage'
import { EtatErreur } from '@/composants/EtatErreur'
import { ChampTexte } from '@/composants/champs'
import { Surligne } from '@/composants/Surligne'
import { LONGUEUR_MINIMALE_MOT_DE_PASSE, connecterEntreprise, inscrireEntreprise } from '@/api/matchmycv'
import type { Entreprise } from '@/api/types'

/**
 * Connexion et inscription d'une entreprise (D-052).
 *
 * UN SEUL FICHIER POUR LES DEUX FORMULAIRES, et c'est délibéré : ils partagent
 * l'adresse, le mot de passe, la gestion d'erreur et la redirection. Deux
 * écrans séparés les auraient recopiés, et la refonte du 15 décembre venait
 * justement de refermer onze copies de champs déjà divergentes.
 *
 * CE QU'UN COMPTE PROUVE, ET CE QU'IL NE PROUVE PAS. Il établit la
 * **propriété** d'une offre — qui l'a publiée, donc qui peut en répondre — et
 * **non l'identité** d'une entreprise réelle. Rien ne vérifie qu'une adresse
 * appartient à la société qu'elle nomme : il n'y a ni courriel de
 * confirmation, ni annuaire. §31 porte déjà « publication sans vérification de
 * l'entreprise », et cette limite ne bouge pas. L'écran l'écrit, plutôt que de
 * laisser croire à une vérification qui n'a pas lieu.
 *
 * AUCUN COMPTE POUR LES CANDIDATES. Déposer un CV, voir le classement,
 * analyser une offre collée : tout cela reste sans compte, et le restera. Un
 * compte n'est demandé que pour **écrire** dans le catalogue.
 *
 * LE MESSAGE D'ÉCHEC EST RENDU TEL QUEL, et surtout pas interprété. Le serveur
 * répond la même chose pour une adresse inconnue et pour un mot de passe faux
 * (401, message indifférencié) : deviner lequel des deux champs est en cause
 * rouvrirait la fuite que ce message ferme — il suffirait d'essayer une
 * adresse pour savoir si elle a un compte.
 */
export function EspaceEntreprise({
  mode,
  onConnexion,
}: {
  mode: 'connexion' | 'inscription'
  onConnexion: (entreprise: Entreprise) => void
}) {
  const [email, setEmail] = useState('')
  const [motDePasse, setMotDePasse] = useState('')
  const [nom, setNom] = useState('')
  const [envoi, setEnvoi] = useState(false)
  const [erreur, setErreur] = useState<unknown>(null)
  const naviguer = useNavigate()

  const inscription = mode === 'inscription'
  const tropCourt = motDePasse.length > 0 && motDePasse.length < LONGUEUR_MINIMALE_MOT_DE_PASSE

  async function envoyer(evenement: React.FormEvent) {
    evenement.preventDefault()
    setErreur(null)
    setEnvoi(true)
    try {
      const compte = inscription
        ? await inscrireEntreprise({ email, motDePasse, nom })
        : await connecterEntreprise({ email, motDePasse })
      onConnexion(compte)
      // `replace` : revenir en arrière ne doit pas ramener sur un formulaire de
      // connexion alors qu'on est connecté.
      naviguer('/publier', { replace: true })
    } catch (cause) {
      // L'erreur est passee TELLE QUELLE a `EtatErreur`, qui sait rendre le
      // message du serveur : le reformuler ici reviendrait a interpreter un
      // refus volontairement indifferencie.
      setErreur(cause)
    } finally {
      setEnvoi(false)
    }
  }

  return (
    <div className="space-y-8">
      <EnTetePage
        eyebrow="Espace entreprise"
        titre={
          inscription ? (
            <>
              Créer un <Surligne>compte</Surligne>.
            </>
          ) : (
            <>
              Se <Surligne>connecter</Surligne>.
            </>
          )
        }
        introduction={
          inscription
            ? 'Un compte est nécessaire pour publier une offre : il établit qui l’a publiée. Déposer un CV et consulter le catalogue restent accessibles sans compte.'
            : 'Connectez-vous pour publier une offre. Les écrans destinés aux candidates ne demandent aucun compte.'
        }
      />

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <form
          onSubmit={envoyer}
          className="grid gap-5 rounded-2xl bg-card p-6 ring-1 ring-foreground/10"
        >
          {inscription && (
            <ChampTexte
              label="Nom de l’entreprise"
              obligatoire
              maxLength={200}
              value={nom}
              onChange={(e) => setNom(e.target.value)}
              placeholder="Entreprise SARL"
              aide="Le nom affiché sur vos offres."
            />
          )}

          <ChampTexte
            label="Adresse électronique"
            obligatoire
            type="email"
            maxLength={200}
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="contact@entreprise.tn"
            aide="Elle sert d’identifiant de connexion. Aucun message ne vous est envoyé : cette démonstration est locale et n’envoie aucun courriel."
          />

          <ChampTexte
            label="Mot de passe"
            obligatoire
            type="password"
            minLength={inscription ? LONGUEUR_MINIMALE_MOT_DE_PASSE : undefined}
            maxLength={200}
            autoComplete={inscription ? 'new-password' : 'current-password'}
            value={motDePasse}
            onChange={(e) => setMotDePasse(e.target.value)}
            aide={
              inscription ? (
                <>
                  {LONGUEUR_MINIMALE_MOT_DE_PASSE} caractères au minimum.
                  {tropCourt && (
                    <span className="anime-apparition block text-destructive">
                      Il en manque {LONGUEUR_MINIMALE_MOT_DE_PASSE - motDePasse.length}.
                    </span>
                  )}
                </>
              ) : undefined
            }
          />

          {erreur !== null && (
            <div className="anime-apparition">
              <EtatErreur erreur={erreur} />
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <Button type="submit" disabled={envoi}>
              {envoi ? (
                <>
                  <Loader2 aria-hidden="true" className="size-4 animate-spin" />
                  {inscription ? 'Création…' : 'Connexion…'}
                </>
              ) : (
                <>
                  {inscription ? (
                    <UserPlus aria-hidden="true" className="size-4" />
                  ) : (
                    <LogIn aria-hidden="true" className="size-4" />
                  )}
                  {inscription ? 'Créer le compte' : 'Se connecter'}
                </>
              )}
            </Button>

            <Button asChild variant="ghost">
              <Link to={inscription ? '/connexion' : '/inscription'}>
                {inscription ? 'J’ai déjà un compte' : 'Créer un compte'}
              </Link>
            </Button>
          </div>
        </form>

        <div className="grid gap-4">
          <CarteExplication
            titre="Ce qu’un compte prouve"
            points={[
              {
                titre: 'La propriété, pas l’identité',
                detail:
                  'Il établit qui a publié une offre, et c’est tout. Rien ne vérifie qu’une adresse appartient à l’entreprise qu’elle nomme : il n’y a ni courriel de confirmation, ni annuaire. Une offre publiée ici n’est donc pas une offre vérifiée.',
              },
              {
                titre: 'Le mot de passe n’est pas conservé',
                detail:
                  'Le serveur n’en garde qu’une empreinte BCrypt, qui ne permet pas de le retrouver.',
              },
              {
                titre: 'Rien de tout cela côté candidate',
                detail:
                  'Déposer un CV, lire le classement et analyser une offre collée ne demandent aucun compte, et n’en demanderont pas. Un CV déposé n’est rattaché à aucun profil.',
              },
            ]}
          />
        </div>
      </div>
    </div>
  )
}

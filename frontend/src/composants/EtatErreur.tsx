import { AlertCircle } from 'lucide-react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { ErreurApi } from '@/api/client'

/**
 * Une erreur, avec LE MESSAGE DU SERVEUR.
 *
 * Il n'est pas réécrit : un 422 transporte le message du moteur, qui explique
 * quoi faire (« document probablement scanné ou inexploitable »). En produire
 * une seconde version ferait deux textes à maintenir pour un même refus.
 *
 * Le titre, lui, dit la NATURE du problème, parce que « 422 » ne veut rien dire
 * pour une candidate. Aucun de ces titres n'emploie le vocabulaire interdit par
 * §14 : un refus porte sur un document ou sur un service, jamais sur une
 * personne.
 */
const TITRES: Record<number, string> = {
  0: 'Serveur injoignable',
  400: 'Demande invalide',
  404: 'Introuvable',
  409: 'Conflit',
  413: 'Fichier trop volumineux',
  415: 'Format non pris en charge',
  422: 'Document non analysable',
  500: 'Problème du serveur',
  503: "Service d'analyse indisponible",
}

export function EtatErreur({
  erreur,
  onReessayer,
}: {
  erreur: unknown
  onReessayer?: () => void
}) {
  const estApi = erreur instanceof ErreurApi
  const statut = estApi ? erreur.status : 500
  const message =
    erreur instanceof Error ? erreur.message : 'Une erreur inattendue est survenue.'

  // Un serveur absent ou en panne vaut la peine d'etre reessaye ; une entree
  // invalide, non : le bouton laisserait croire que reessayer suffit.
  const reessayable = statut === 0 || statut === 503 || statut >= 500

  return (
    <Alert variant="destructive" role="alert" aria-live="assertive">
      <AlertCircle aria-hidden="true" />
      <AlertTitle>{TITRES[statut] ?? 'Erreur'}</AlertTitle>
      <AlertDescription>
        <p>{message}</p>
        {onReessayer && reessayable && (
          <Button variant="outline" size="sm" className="mt-3" onClick={onReessayer}>
            Réessayer
          </Button>
        )}
      </AlertDescription>
    </Alert>
  )
}

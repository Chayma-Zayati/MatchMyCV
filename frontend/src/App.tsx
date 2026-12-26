import { useEffect, useState } from 'react'
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { Disposition } from '@/composants/Disposition'
import { Accueil } from '@/ecrans/Accueil'
import { Catalogue } from '@/ecrans/Catalogue'
import { PublierOffre } from '@/ecrans/PublierOffre'
import { Classement as EcranClassement } from '@/ecrans/Classement'
import { DepotCv } from '@/ecrans/DepotCv'
import { AnalyseOffre } from '@/ecrans/AnalyseOffre'
import { MonCv } from '@/ecrans/MonCv'
import { EspaceEntreprise } from '@/ecrans/EspaceEntreprise'
import {
  deconnecterEntreprise,
  lireConfiguration,
} from '@/api/matchmycv'
import type { Classement, ConfigurationGelee, Cv, Entreprise } from '@/api/types'

/**
 * L'état partagé tient en trois valeurs : la configuration gelée, le CV déposé
 * et son classement.
 *
 * Pas de bibliothèque d'état, et pas de `@tanstack/react-query` (D-044) :
 * sept appels ne le justifient pas, et c'est une dépendance de moins à figer
 * dans `package-lock.json` (§25).
 */
export default function App() {
  const [configuration, setConfiguration] = useState<ConfigurationGelee | null>(null)
  const [cv, setCv] = useState<Cv | null>(null)
  const [classement, setClassement] = useState<Classement | null>(null)
  /*
    LE COMPTE CONNECTE VIENT DU SERVEUR, PAS D'UN ETAT LOCAL (D-052).

    `sessionLue` distingue « pas encore demande » de « personne n'est
    connecte » : sans cette distinction, l'ecran de publication afficherait
    « connectez-vous » pendant le premier aller-retour, y compris a une
    entreprise qui l'est deja. Le cookie etant `HttpOnly`, le script ne peut
    pas le lire -- la seule facon de savoir est de demander.
  */
  const [entreprise, setEntreprise] = useState<Entreprise | null>(null)
  const [sessionLue, setSessionLue] = useState(false)
  const naviguer = useNavigate()

  // La configuration est lue une fois, au démarrage. Son absence n'empêche pas
  // de déposer un CV : elle ne sert qu'à EXPLIQUER le score, jamais à le
  // calculer. L'interface affiche alors « configuration non encore lue »
  // plutôt qu'un chiffre inventé.
  useEffect(() => {
    let annule = false
    lireConfiguration()
      .then((lue) => {
        if (!annule) setConfiguration(lue)
      })
      .catch(() => {
        if (!annule) setConfiguration(null)
      })
    return () => {
      annule = true
    }
  }, [])

  /*
    AU DEMARRAGE, LA SESSION EST DETRUITE -- elle n'est plus relue.

    Demande de l'etudiante du 2026-12-26 : un rafraichissement ne doit pas
    reconnecter. Avant, la page interrogeait `GET /api/companies/me` et
    retrouvait le compte, parce que le cookie `HttpOnly` survit a un
    rechargement. Une session dure donc desormais le temps d'une page : se
    connecter, publier, voir ce que le moteur a compris -- et tout
    rechargement ramene a l'etat deconnecte.

    POURQUOI DETRUIRE PLUTOT QU'IGNORER, et c'est le seul point delicat.
    Ne plus appeler `me` aurait suffi a AFFICHER « non connectee », mais la
    session serait restee vivante cote serveur : `POST /api/jobs` aurait
    continue a reussir pendant que la barre annonce le contraire. L'interface
    aurait menti sur ce que l'application fait -- exactement le defaut de
    D-047. En appelant `DELETE /api/sessions`, l'affichage redevient vrai :
    personne n'est connecte, ni a l'ecran ni cote serveur.

    `DELETE /api/sessions` est IDEMPOTENT (204 meme sans session), donc cet
    appel ne produit aucune erreur quand personne n'etait connecte. Une panne
    reseau n'affiche rien non plus : l'etat deconnecte est de toute facon
    celui qu'on veut, et le serveur reste seul juge d'une ecriture.
  */
  useEffect(() => {
    let annule = false
    deconnecterEntreprise()
      .catch(() => {})
      .finally(() => {
        if (!annule) {
          setEntreprise(null)
          setSessionLue(true)
        }
      })
    return () => {
      annule = true
    }
  }, [])

  /*
    La deconnexion efface l'etat local APRES la reponse du serveur, et elle
    l'efface meme en cas d'echec : une session qu'on ne parvient pas a detruire
    cote serveur ne doit pas continuer a s'afficher comme active ici. Le
    serveur reste seul juge -- la prochaine requete d'ecriture rendra 401.
  */
  async function surDeconnexion() {
    try {
      await deconnecterEntreprise()
    } finally {
      setEntreprise(null)
      naviguer('/', { replace: true })
    }
  }

  function surDepot(depose: Cv) {
    setCv(depose)
    setClassement(null)
    naviguer('/cv')
  }

  return (
    <Routes>
      <Route
        element={
          <Disposition
            cvCharge={cv !== null}
            nombreOffres={classement?.resultats.length ?? null}
            versionConfiguration={
              classement?.versionConfiguration ?? configuration?.configVersion ?? null
            }
            entreprise={entreprise}
            onDeconnexion={surDeconnexion}
          />
        }
      >
        {/*
          L'ACCUEIL ET LE DEPOT SONT DEUX PAGES (refonte du 2026-12-15).
          `/` portait le depot : la premiere chose qu'on voyait en arrivant
          etait une zone de depot de document personnel, avant toute
          explication de ce qui en serait fait.
        */}
        <Route path="/" element={<Accueil />} />
        <Route
          path="/depot"
          element={<DepotCv configuration={configuration} onDepose={surDepot} />}
        />
        {/* Les deux chemins rendent le MEME ecran : le detail est un panneau
            lateral par-dessus le classement, pas une page separee. C'est ce qui
            rend possible la regle « aucun second appel » (D-044) -- le panneau
            lit les donnees deja chargees. */}
        <Route
          path="/classement"
          element={
            <EcranClassement
              cv={cv}
              configuration={configuration}
              classement={classement}
              onClassement={setClassement}
            />
          }
        />
        <Route
          path="/classement/:offreId"
          element={
            <EcranClassement
              cv={cv}
              configuration={configuration}
              classement={classement}
              onClassement={setClassement}
            />
          }
        />
        {/*
          La publication s'ouvre SANS CV : c'est le parcours d'une entreprise,
          pas d'une candidate (D-050). Sans compte pour autant -- §28 maintient
          l'authentification hors perimetre.
        */}
        <Route
          path="/publier"
          element={
            /*
              `key` : l'ecran est REMONTE quand le compte change, donc son
              champ « Entreprise » s'initialise avec le nom du compte sans
              passer par un effet (voir `PublierOffre`). Et une connexion sous
              un autre compte n'herite pas d'un formulaire a moitie rempli.
            */
            <PublierOffre
              key={entreprise?.id ?? 'anonyme'}
              compte={entreprise}
              sessionLue={sessionLue}
            />
          }
        />

        {/*
          L'espace entreprise (D-052). Les deux chemins rendent le MEME ecran :
          les deux formulaires partagent l'adresse, le mot de passe et la
          gestion d'erreur, et les separer les aurait recopies.
        */}
        <Route
          path="/connexion"
          element={<EspaceEntreprise mode="connexion" onConnexion={setEntreprise} />}
        />
        <Route
          path="/inscription"
          element={<EspaceEntreprise mode="inscription" onConnexion={setEntreprise} />}
        />

        {/* Le catalogue s'ouvre SANS CV (D-048) : c'est sa raison d'etre. */}
        <Route path="/offres" element={<Catalogue cvCharge={cv !== null} />} />
        <Route path="/cv" element={<MonCv cv={cv} />} />
        <Route path="/analyse" element={<AnalyseOffre cv={cv} />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}

import { useEffect, useState } from 'react'
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { Disposition } from '@/composants/Disposition'
import { Classement as EcranClassement } from '@/ecrans/Classement'
import { DepotCv } from '@/ecrans/DepotCv'
import { lireConfiguration } from '@/api/matchmycv'
import type { Classement, ConfigurationGelee, Cv } from '@/api/types'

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
          />
        }
      >
        <Route
          path="/"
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
        <Route path="/cv" element={<EnConstruction titre="Mon CV" />} />
        <Route path="/analyse" element={<EnConstruction titre="Analyser une offre" />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}

function EnConstruction({ titre }: { titre: string }) {
  return (
    <section>
      <h1 className="text-2xl font-semibold">{titre}</h1>
      <p className="mt-2 text-muted-foreground">Écran à venir.</p>
    </section>
  )
}

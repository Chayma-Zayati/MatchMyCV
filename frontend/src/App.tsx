import { useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { Disposition } from '@/composants/Disposition'
import type { Classement, Cv } from '@/api/types'

/**
 * L'état partagé tient en deux valeurs : le CV déposé et son classement.
 *
 * Pas de bibliothèque d'état, et pas de `@tanstack/react-query` (D-044) :
 * sept appels ne le justifient pas, et c'est une dépendance de moins à figer
 * dans `package-lock.json` (§25).
 */
export default function App() {
  const [cv, setCv] = useState<Cv | null>(null)
  const [classement, setClassement] = useState<Classement | null>(null)

  // Les écrans arrivent aux étapes 2 à 5 du plan. Les routes existent déjà
  // pour que la navigation et les liens directs soient en place d'emblée.
  void setCv
  void setClassement

  return (
    <Routes>
      <Route
        element={
          <Disposition
            cvCharge={cv !== null}
            nombreOffres={classement?.resultats.length ?? null}
            versionConfiguration={classement?.versionConfiguration ?? null}
          />
        }
      >
        <Route path="/" element={<EnConstruction titre="Déposer un CV" />} />
        <Route path="/classement" element={<EnConstruction titre="Classement" />} />
        <Route path="/classement/:offreId" element={<EnConstruction titre="Détail" />} />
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

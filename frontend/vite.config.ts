import { fileURLToPath, URL } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

/**
 * Le front ne parle qu'à Spring Boot (§15). FastAPI et PostgreSQL restent sur le
 * réseau interne et n'exposent aucun port ; aucune requête d'ici ne les atteint,
 * ni aucun site externe (§15 : « aucune requête sortante »).
 *
 * En développement, `/api` est relayé vers Spring Boot par ce proxy plutôt que
 * d'être appelé en absolu. Deux raisons : le navigateur voit une seule origine,
 * donc le CORS ne se pose pas dans ce mode, et le code n'a aucune URL d'hôte
 * écrite en dur — en conteneur, c'est le serveur qui sert les fichiers statiques
 * qui relaiera.
 */
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    proxy: {
      '/api': {
        target: process.env.MATCHMYCV_API_URL ?? 'http://localhost:8080',
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    css: false,
  },
  /*
   * Dépendances pré-déclarées pour l'optimiseur de Vite. Sans cette liste, le
   * PREMIER `npm test` suivant l'ajout d'un fichier de test échouait parfois sur
   * « Vitest failed to find the current suite » — message sans rapport avec le
   * contenu du test : l'optimiseur découvrait ces paquets pendant la collecte et
   * rechargeait le module en cours de route.
   *
   * Un test qui échoue « parfois » finit par ne plus être cru, même quand il a
   * raison. Les nommer d'avance supprime la découverte, donc le rechargement.
   */
  optimizeDeps: {
    include: [
      'react',
      'react/jsx-dev-runtime',
      'react-dom',
      'react-dom/client',
      'react-router-dom',
      '@testing-library/react',
      '@testing-library/user-event',
      '@testing-library/jest-dom',
    ],
    /*
     * Vitest et ses modules internes ne doivent JAMAIS etre pre-bundles. La
     * liste ci-dessus ne suffisait pas : sur un cache froid, la pre-bundling
     * invalidait le module `vitest` lui-meme en cours de collecte, et les six
     * fichiers echouaient ensemble sur « Cannot read properties of undefined
     * (reading 'config') » -- l'etat du runner avait disparu sous leurs pieds.
     * MESURE DE PRECAUTION, ET ELLE N'EST PAS PROUVEE. Cinq executions sur
     * cache froid passent AVEC comme SANS cette ligne, et quatre executions
     * apres modification d'un fichier de test passent aussi : le defaut n'est
     * pas reproductible a la demande, donc on ne peut pas lui attribuer de
     * correctif. La ligne est gardee parce qu'elle est juste en soi -- le cadre
     * de test n'a aucune raison d'etre pre-bundle -- et non parce qu'une mesure
     * la soutiendrait. Le dire ainsi evite de croire le point referme.
     * Signature et conduite a tenir : frontend/README.md.
     */
    exclude: ['vitest', '@vitest/expect', '@vitest/runner', '@vitest/spy', '@vitest/utils'],
  },
})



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
  },
})

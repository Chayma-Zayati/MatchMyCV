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
 *
 * La configuration prend la forme d'une fonction pour pouvoir distinguer le mode
 * `test` du mode développement : l'optimiseur de dépendances est désactivé pour
 * les tests seulement (voir plus bas), et le développement garde le sien, qui
 * rend le serveur de développement rapide.
 */
export default defineConfig(({ mode }) => ({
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
    /*
     * Optimiseur de dépendances désactivé explicitement pour les deux
     * environnements. C'est déjà le défaut de Vitest 5, mais l'écrire a une
     * valeur : la ligne dit que le choix est voulu, donc l'activer un jour sera
     * une décision et non un effet de bord d'une mise à jour.
     */
    deps: {
      optimizer: {
        client: { enabled: false },
        ssr: { enabled: false },
      },
    },
  },
  /*
   * DÉSACTIVATION DE L'OPTIMISEUR DE VITE PENDANT LES TESTS, et seulement
   * pendant les tests.
   *
   * Historique, à garder parce qu'il dit ce qui est prouvé et ce qui ne l'est
   * pas. Un aléa du lanceur fait tomber les six fichiers de test ENSEMBLE,
   * avant le premier test, sur « Cannot read properties of undefined (reading
   * 'config') » — l'état du runner disparaît sous leurs pieds pendant la
   * collecte. La première tentative a été de NOMMER d'avance les paquets que
   * l'optimiseur découvrait (`optimizeDeps.include`), donc de deviner ce qu'il
   * allait trouver ; elle n'a pas tenu, l'aléa est revenu trois fois le
   * 2026-12-07, dont une fois après la mesure.
   *
   * On ne devine plus : `noDiscovery` coupe la découverte à la racine et
   * `include: []` empêche tout pré-bundling, donc il n'y a plus de rechargement
   * de module possible en cours de collecte. Le coût est un démarrage de suite
   * un peu plus lent, ce qui est sans importance ici.
   *
   * CE QUI RESTE VRAI : le défaut n'est pas reproductible à la demande, donc
   * une série d'exécutions vertes ne prouve pas que cette ligne le supprime.
   * Elle est gardée parce qu'elle est juste en soi — un lanceur de tests n'a
   * aucun besoin d'un cache de pré-bundling — et non parce qu'une mesure la
   * soutiendrait. Signature et conduite à tenir : frontend/README.md.
   */
  ...(mode === 'test'
    ? { optimizeDeps: { noDiscovery: true, include: [] as string[] } }
    : {}),
}))

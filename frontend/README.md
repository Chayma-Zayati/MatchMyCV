# MatchMyCV — interface

Front end du parcours candidate. React, Vite, Tailwind CSS v4, shadcn/ui,
`react-router-dom`. Plan : `../docs/architecture/plan-frontend.md` (validé le
2026-12-06, **D-044**).

## Commandes

```bash
npm install
npm run dev      # serveur de développement, relaie /api vers Spring Boot
npm run build    # vérification TypeScript puis build de production
npm test         # Vitest
```

### Un aléa observé, puis corrigé

Le **premier** `npm test` lancé juste après l'ajout d'un fichier de test
échouait parfois avec « Vitest failed to find the current suite », message sans
rapport avec le contenu du test. Observé deux fois le 2026-12-06 : c'est
l'optimiseur de dépendances de Vite, qui découvrait des paquets pendant la
collecte et rechargeait le module en cours de route.

**Corrigé le 2026-12-06** en pré-déclarant ces paquets dans `optimizeDeps.include`
(`vite.config.ts`). Il n'y a plus rien à découvrir, donc plus de rechargement.
Mesuré après le correctif : l'ajout d'un fichier de test ne déclenche plus
l'échec, et la suite passe aussi sur cache vidé (`node_modules/.vite`).

La raison de ne pas s'en contenter comme d'un aléa : un test qui échoue
« parfois » finit par ne plus être cru, même quand il a raison.

Le serveur de développement relaie `/api` vers `http://localhost:8080`, ou vers
`MATCHMYCV_API_URL` si la variable est posée.

## Ce que cette interface ne fait pas

- **Aucun calcul de score** (§15). Les quatre sous-scores sont affichés tels que
  l'API les rend, jamais recomposés. Les poids du jeu B n'apparaissent nulle part
  dans ce code.
- **Aucun appel à FastAPI** (§15). Le front ne parle qu'à Spring Boot, qui est le
  seul propriétaire des données ; FastAPI et PostgreSQL n'exposent aucun port.
- **Aucune requête vers un site externe**, aucun champ URL.
- **Aucun niveau de maîtrise** (§13) : une compétence est présente, proche ou
  absente, et on montre la preuve tirée du CV.
- **Pas d'authentification, pas de comptes, pas d'espace entreprise, pas de
  publication d'offres** (D-014, D-044). Ce sont des perspectives (§32).

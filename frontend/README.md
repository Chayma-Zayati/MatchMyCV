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

### Un aléa du lanceur de tests, NON refermé

**Signature** : les **six** fichiers échouent ensemble, avant tout test, et le
rapport annonce `Test Files 6 failed` avec `Tests no tests`. Le message est
`TypeError: Cannot read properties of undefined (reading 'config')` pointé sur un
`describe` de premier niveau, ou, dans sa forme du 2026-12-06,
« Vitest failed to find the current suite ». Dans les deux cas le message **n'a
aucun rapport avec le contenu du test** : c'est l'état du lanceur qui a disparu
sous les pieds des fichiers, l'optimiseur de dépendances de Vite ayant rechargé
un module pendant la collecte.

**Conduite à tenir** : sur cette signature exacte — *tous* les fichiers, *aucun*
test exécuté — relancer une fois. Si elle persiste, ce n'est pas l'aléa. Un
échec réel ne fait jamais tomber les six fichiers avant le premier test.

**Ce qui a été tenté, et ce qu'on en sait.** Le 2026-12-06, les paquets ont été
pré-déclarés dans `optimizeDeps.include` ; le 2026-12-07, `vitest` et ses modules
internes ont été ajoutés à `optimizeDeps.exclude` — un cadre de test n'a aucune
raison d'être pré-bundlé. **Aucune des deux mesures n'est prouvée.** Observé
**cinq fois en deux jours** — deux le 2026-12-06, trois le 2026-12-07, dont une
**après** la pose de l'exclusion —, le défaut **ne se reproduit pas à la
demande** :

| condition | passages | résultat |
|---|---|---|
| cache `node_modules/.vite` vidé, avec l'exclusion | 5 | tous verts |
| cache vidé, **sans** l'exclusion | 5 | tous verts |
| fichier de test modifié, sans l'exclusion | 4 | tous verts |
| `vite.config.ts` modifié, avec l'exclusion | 3 | tous verts |

Les trois occurrences du 2026-12-07 sont survenues juste après une écriture — deux
fichiers de test créés, un fichier de test modifié, puis la configuration
modifiée — mais les quinze tentatives de reproduction dans ces mêmes conditions
sont vertes. Le déclencheur n'est donc **pas** identifié, et une relance suffit
jusqu'ici à passer.

Comme la base est elle-même instable, cinq passages verts ne démontrent rien, et
l'écrire autrement serait attribuer un effet à une cause sans l'avoir mesuré. Le
correctif du 2026-12-06 avait un effet secondaire **réel et mesuré**, lui : la
suite est passée de 22 s à 2,6 s.

**Pourquoi on ne s'en contente pas, et pourquoi on n'en fait pas plus** : un test
qui échoue « parfois » finit par ne plus être cru, même quand il a raison. Mais
cet aléa-ci **échoue bruyamment** — code de sortie non nul, et une signature
qu'on ne peut pas confondre avec un échec réel. Il reste consigné ici comme une
limite d'outillage, non comme un point refermé.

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

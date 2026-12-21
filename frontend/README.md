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

**Mise à jour du 2026-12-15 : « relancer une fois » ne suffit plus toujours.** La
signature est apparue **quatre fois de suite** sur la suite complète, cache Vite
vidé compris, alors que **chaque fichier passait isolément** et que les deux
moitiés de la suite passaient aussi (8 fichiers / 90 tests, puis 7 / 97). La
cinquième exécution complète est verte, 192 tests. La conduite à tenir devient
donc : **relancer, et si cela persiste, lancer un seul fichier avant
d'enquêter**. Un fichier seul qui passe sépare l'aléa d'un vrai échec en une
exécution — et c'est le contrôle qui manquait, puisque la signature a déjà
masqué un échec réel une fois.

**Ce qui a été tenté, et ce qu'on en sait.** Trois tentatives, dans cet ordre :

1. **2026-12-06** — pré-déclarer les paquets que l'optimiseur découvrait
   (`optimizeDeps.include`). C'était **deviner** ce qu'il allait trouver.
2. **2026-12-07** — ajouter `vitest` et ses modules internes à
   `optimizeDeps.exclude`. L'aléa est revenu **après** cette pose.
3. **2026-12-08, dernière tentative** — ne plus deviner : **désactiver
   l'optimiseur de dépendances pendant les tests**, à la racine. La
   configuration prend la forme d'une fonction et, en `mode === 'test'`
   seulement, pose `optimizeDeps: { noDiscovery: true, include: [] }` ;
   `test.deps.optimizer` est désactivé explicitement pour les deux
   environnements. Il n'y a donc plus de découverte, plus de pré-bundling, et
   plus de rechargement de module possible pendant la collecte. Le mode
   développement garde son optimiseur, qui n'a jamais été en cause.

**LA TROISIÈME TENTATIVE N'A PAS TENU NON PLUS, et c'est la conclusion.** L'aléa
est réapparu le **2026-12-08 à 20:26:11**, soit **après** la désactivation de
l'optimiseur, sur une exécution d'un seul fichier (`Classement.test.tsx`) lancée
juste après l'avoir modifié : `Test Files 1 failed`, `Tests no tests`, et la
relance immédiate verte, 11 tests. C'est la **sixième** occurrence et la
**troisième** survenue après une mesure censée la supprimer.

Conformément à ce qui était fixé d'avance — un dernier essai, puis on arrête —
**la recherche s'arrête là et l'aléa reste une limite d'outillage consignée**. La
désactivation de l'optimiseur est **gardée** parce qu'elle est juste en soi, pas
parce qu'elle corrige quoi que ce soit : elle ne corrige rien de démontré.

Ce que l'épisode apprend, et qui vaut plus que le correctif manquant : **trois
mesures de suite ont été attribuées à une cause qu'aucune n'a éliminée.** La
signature pointait l'optimiseur de dépendances ; l'avoir coupé à la racine sans
que le défaut disparaisse dit que la cause est ailleurs, et qu'on ne l'a jamais
mesurée.

**Aucune des trois mesures n'est prouvée.** Observé **six fois en trois jours** —
deux le 2026-12-06, trois le 2026-12-07, une le 2026-12-08 —, le défaut **ne se
reproduit pas à la demande** :

| condition | passages | résultat |
|---|---|---|
| cache `node_modules/.vite` vidé, avec l'exclusion | 5 | tous verts |
| cache vidé, **sans** l'exclusion | 5 | tous verts |
| fichier de test modifié, sans l'exclusion | 4 | tous verts |
| `vite.config.ts` modifié, avec l'exclusion | 3 | tous verts |
| cache vidé, **optimiseur désactivé** (2026-12-08) | 5 | tous verts |
| fichier de test modifié, optimiseur désactivé | 2 | tous verts |

**Observation du 2026-12-15 (refonte de l'interface, D-051), et elle est plus
précise que tout ce qui précède.** Sur une journée où presque chaque fichier de
`src/` a été réécrit, l'aléa s'est manifesté **une douzaine de fois**, avec une
régularité que les tentatives précédentes n'avaient pas vue :

> **une exécution qui suit la modification d'un fichier SOURCE échoue souvent ;
> relancer une ou deux fois suffit, sans rien changer d'autre.**

Le compte exact de relances n'est pas fixe : une fois sur deux une seule suffit,
et il est arrivé que **deux** exécutions tombent d'affilée avant une troisième
verte (139 tests). C'est à distinguer de la ligne « fichier de **test** modifié »
du tableau ci-dessus, restée verte quatre fois : ce qui semble compter est le
changement du **graphe de modules sous test**, pas celui du fichier de test. Les deux
signatures connues apparaissent indifféremment, toujours **avant le premier
test**, avec `Tests no tests`.

Ce n'est toujours **pas une cause mesurée**, et aucune mesure n'en est déduite :
la quatrième tentative n'a pas eu lieu, le gel des fonctionnalités tenant encore.
Ce que cela change est pratique : relancer une fois après une modification de
source n'est plus un réflexe au hasard, c'est la conduite attendue. Vider
`node_modules/.vite` a parfois suffi, parfois non — donc ce n'est pas non plus
un remède.

| à chaud, optimiseur désactivé | 2 | tous verts |

Les trois occurrences du 2026-12-07 sont survenues juste après une écriture — deux
fichiers de test créés, un fichier de test modifié, puis la configuration
modifiée — mais les **vingt-quatre** tentatives de reproduction dans ces mêmes
conditions sont vertes. Le déclencheur n'est donc **pas** identifié, et une
relance suffit jusqu'ici à passer.

Comme la base est elle-même instable, une série de passages verts ne démontre
rien, et l'écrire autrement serait attribuer un effet à une cause sans l'avoir
mesuré. Ce qu'on peut dire de la mesure du 2026-12-08 est plus faible et plus
honnête : elle **retire le mécanisme** auquel la signature est imputée, au lieu
d'en anticiper le contenu — un lanceur de tests n'a aucun besoin d'un cache de
pré-bundling. Si l'aléa revient malgré elle, c'est que la cause est ailleurs.

**2026-12-21 — CINQ ÉCHECS DE SUITE, ET UNE FAUSSE PISTE ÉCARTÉE PAR LA MESURE.**
Vider `node_modules/.vite` a débloqué la suite une première fois : la signature
disparaissait, 28 tests passaient. C'était tentant d'y voir la cause. **Ce n'en
est pas une** : la signature est revenue ensuite **malgré le cache vidé**, puis
une sonde minimale — un fichier de deux lignes qui rend le même écran — a échoué
**trois fois d'affilée**, dont deux après un vidage de cache, et a **passé** à la
quatrième sans qu'une ligne change. Écrire que le cache est en cause reviendrait
à attribuer un effet à une cause sans l'avoir mesuré, exactement ce qu'on s'est
interdit sur `S_global`.

Ce qui a **réellement** servi ce jour-là, c'est la conduite à tenir ci-dessus :
elle a séparé l'aléa de **deux vrais échecs** — deux tests rendus faux par D-052,
qu'il fallait retourner et non relancer. Sans la règle « vérifier qu'un fichier
seul passe », les deux auraient pu être pris pour l'aléa et ignorés.

Effets secondaires **réels et mesurés** sur la durée de la suite : 22 s avant le
2026-12-06, 2,6 s avec le pré-bundling, **8 s** sans optimiseur (36 s sur cache
vidé, où `jsdom` pèse les trois quarts du temps). On paie donc ~5 s par exécution
pour supprimer un rechargement de module en cours de collecte, ce qui est sans
importance sur une suite de 58 tests.

**Pourquoi on ne s'en contente pas, et pourquoi on n'en fait pas plus** : un test
qui échoue « parfois » finit par ne plus être cru, même quand il a raison. Mais
cet aléa-ci **échoue bruyamment** — code de sortie non nul, et une signature
qu'on ne peut pas confondre avec un échec réel. Il reste consigné ici comme une
limite d'outillage, non comme un point refermé.

Le serveur de développement relaie `/api` vers `http://localhost:8080`, ou vers
`MATCHMYCV_API_URL` si la variable est posée.

## Accessibilité : ce qui est mesuré, et ce qui ne l'est pas

**Mesuré par un test** (`src/test/contrastes.test.ts`, 26 cas) : les contrastes
WCAG des 24 couples de couleurs effectivement affichés, calculés depuis
`src/index.css` — oklch → sRGB → luminance relative. Le test **lit** la feuille
de style et n'y recopie aucune valeur : une valeur recopiée en ferait une seconde
source, et il mesurerait des couleurs qui ne sont plus à l'écran.

Deux seuils, parce que WCAG en fixe deux : **4,5:1** pour du texte (1.4.3) et
**3:1** pour ce qui délimite un composant (1.4.11). `--color-border` est
**délibérément** sous 3:1 et le test l'affirme, pour que ce choix ne passe pas
pour un oubli : il délimite des cartes et des séparateurs, qui sont décoratifs.
Ce qui délimite un **champ** est `--color-input`, et c'est pour cette raison que
les deux ont été séparés.

**Vérifié par les tests d'écran** : les quatre étiquettes portent une icône et un
texte en plus de la couleur ; le rang et le score de chaque carte sont annoncés ;
les états d'attente et les erreurs sont dans une région `aria-live` ; les preuves
sont dans le document et non derrière un survol.

**NON mesuré, et il faut le dire** : aucun test ne vérifie qu'un couple affiché
ensemble figure bien dans la liste du test de contrastes — elle est écrite à la
main, donc un couple oublié n'est pas mesuré. Et rien n'a été vérifié avec un
**vrai** lecteur d'écran : les tests contrôlent les attributs, pas ce qu'on
entend.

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

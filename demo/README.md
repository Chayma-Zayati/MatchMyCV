# CV de démonstration

Quatre CV **synthétiques**, à déposer pendant la démonstration. Ce sont des
copies à l'octet près de `dataset/cvs/`, renommées pour dire ce qu'elles
illustrent. Aucune donnée personnelle : ils ont été générés à partir de fiches de
profil, sans consulter aucune offre (§5.4) ; les douze CV de test le sont aussi
(D-013).

| Fichier | Original | Découpage | Ce qu'il montre |
|---|---|---|---|
| `CV-demo-fullstack.pdf` | `SYN-01` | développement | le cas nominal : profil fullstack, deux projets, bon classement |
| `CV-demo-deux-colonnes.pdf` | `SYN-07` | développement | une mise en page **sur deux colonnes**, le cas qui a révélé trois défauts d'extraction (D-028) |
| `CV-demo-hors-domaine.pdf` | `SYN-10` | développement | un profil **hors domaine** (gestion), **sans section Projets** : `S_projects = 0` et des scores bas, honnêtement |
| `CV-demo-section-incertaine.pdf` | **`CVT-01`** | **test** | le **badge « section incertaine »**, et le seul CV du dépôt qui le fait apparaître (D-045) |

## Avant de montrer l'application — quatre lignes, dans cet ordre

À suivre sans réfléchir, parce que c'est précisément ce dont on ne se souvient
pas sous le stress.

1. `docker compose down -v` puis `docker compose up -d` — repart d'une base
   vierge, que Flyway remigre et que le profil `seed` remplit.
2. Vérifier **4 services `healthy`** (`docker compose ps`) et **7 offres** dans
   le catalogue (`curl http://localhost:8081/api/jobs`, ou l'écran
   « Catalogue »).
3. **Ne plus lancer aucun test ensuite**, et **aucun clone d'essai sur la même
   machine**.
4. Garder les quatre PDF de ce dossier ouverts dans l'explorateur de fichiers.

**Pourquoi le point 3 est le seul qui compte vraiment.** Deux choses vident la
base de démonstration, et les deux ont été constatées pour de vrai :

- **La suite Java d'intégration vide les neuf tables**, catalogue compris
  (`PublicationBoutEnBoutTest`). Constaté le 2026-12-21 : le filtre du catalogue
  n'affichait plus qu'un seul type d'offre, parce qu'il ne restait qu'une offre
  — la fixture d'un test.
- **Un clone du dépôt sur la même machine porte le même nom de projet Compose**,
  donc son `docker compose down -v` supprime les volumes `matchmycv_pgdata` et
  `matchmycv_cvfiles` de **la pile principale**. Constaté le 2026-12-21 aussi.

Dans les deux cas, `docker compose restart backend` recharge les 7 offres en une
trentaine de secondes : le chargeur du catalogue est idempotent et un test le
prouve. Ce n'est donc pas une panne, mais ce n'est pas une chose à découvrir
devant quelqu'un.

## Pourquoi un dépôt manuel plutôt qu'un bouton « CV d'exemple »

Décidé le 2026-12-06 : un bouton préchargé convaincrait moins qu'un vrai dépôt
de fichier devant le jury, et il ajouterait un chemin de code à maintenir. Le
bouton reste une option si tout le reste est fini.

## Pourquoi `SYN-10` est dans la liste

Il ne flatte pas le moteur, et c'est l'intérêt. Un système de matching qui
donne un bon score à un profil de gestion sur une offre de développement est un
système qui ne mesure rien. Le montrer est un argument, pas un aveu.

**À ne pas dire pendant la démonstration** : que ces CV sont réels. Ils sont
synthétiques, le rapport le déclare, et le présenter autrement serait une
falsification de données (§5.2).

## `CV-demo-section-incertaine.pdf` est un CV de TEST, et il faut le dire (D-045)

Les trois premiers sont des `SYN-*`, du développement. **Le quatrième est
`CVT-01`, un CV de test** — à ne jamais présenter autrement.

**Pourquoi lui.** Le badge « section incertaine » est l'un des meilleurs
arguments d'explicabilité du projet, et il était **invisible** avec les trois
seuls CV de développement : mesuré le 2026-12-08, `SYN-07` rend 11 compétences,
2 projets, 1 formation et **aucun** avertissement. Côté test, 6 CV sur 12
portent un avertissement **au niveau du CV**, mais un seul porte une preuve dont
la section est douteuse, donc un seul fait apparaître le badge **par
compétence** : `CVT-01`, sur `java`, `sql`, `javascript` et `python`. Ni
`CVT-03` (aucun avertissement du tout) ni `CVT-10` ne le montrent.

**Ce que ce CV montre d'autre** : une mise en page **mixte** — c'est le cas que
D-028 a dû couvrir en plus des deux colonnes —, 20 compétences, et **0 projet
détecté**, donc `S_projects = 0`. Deux limites de §31 visibles sur un seul
fichier.

**Ce que son usage ici n'est pas.** Ce n'est **pas** une réutilisation du test au
sens de §24 : l'évaluation est **close** (D-039), le moteur est gelé au tag
`eval-test-v2`, et afficher ce CV ne modifie ni `skills.yaml`, ni τ, ni les
poids, ni une métrique. Afficher un résultat n'est pas régler.

**La conséquence est inverse de celle des trois autres, et elle est bonne** :

> **Les scores affichés sur ce CV SONT ceux de l'évaluation.** `CVT-01` fait
> partie des 12 CV de l'exécution unique du tag `eval-test-v1`, et le moteur est
> le même. C'est le seul des quatre dont on peut dire cela.

Si le jury demande « et sur un CV que le système n'a jamais vu ? », c'est ce
fichier-là qu'il faut déposer.

## Les trois autres viennent du DÉVELOPPEMENT

`SYN-01`, `SYN-07` et `SYN-10` sont des CV sur lesquels τ, les quatre bornes de
calibration et les poids ont été réglés (D-020, D-029). C'est le bon choix pour
une démonstration — ils sont versionnés, sans donnée personnelle, et chacun
illustre un cas précis — mais il a une conséquence qu'il faut dire :

> **Les scores affichés sur ces trois CV ne sont pas des résultats
> d'évaluation.** Ils décrivent le comportement du moteur sur des CV qui ont
> servi à le régler.

Les chiffres qui comptent sont ceux de l'exécution unique sur le test, tag
`eval-test-v1` : **NDCG@5 moyen 0,8417 sur les 12 CV `CVT-*`**, contre 0,7484
pour B1 et 0,6115 pour B2 — et non ce qui s'affiche à l'écran sur un `SYN-*`.

## Ce que `ai-engine/tests/test_demo.py` vérifie

Trois choses, parce qu'une copie finit toujours par diverger de son original :

1. chacun des quatre fichiers est son original **à l'octet** ;
2. le dossier ne contient **aucun autre PDF** que les quatre décrits ici ;
3. **un seul** CV de test est autorisé, et le contrôle porte sur le **contenu**,
   pas sur le nom : renommer un autre `CVT-*` en `CV-demo-quelque-chose.pdf` ne
   le fait pas passer.

Vérifié par mutation le 2026-12-08 : `CVT-10` glissé dans `demo/` sous un nom
anodin est détecté et **nommé**.

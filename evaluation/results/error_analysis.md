# Analyse d'erreurs — évaluation sur le test (§21)

**Date** : 2026-12-05. **Configuration** : `frozen-v1` (τ = 0,85, poids B, quatre bornes).
**Tag des résultats analysés** : `eval-test-v1`.

> **Lecture seule.** Ce document n'a modifié ni le code, ni la configuration, ni les
> données. Il ne contient aucun calcul « et si l'on corrigeait » : estimer sur le test le
> gain d'un correctif serait un réglage sur le test (§24). Les correctifs envisageables sont
> listés comme **candidats soumis à D-036**, sans chiffre associé.

---

## 0. Contrôle d'intégrité entre les deux tags

```
git diff --stat frozen-v1 eval-test-v1
 evaluation/results/evaluation_test.csv         |  121 +
 evaluation/results/evaluation_test.json        | 4955 +
 evaluation/results/evaluation_test_console.txt |  127 +
 evaluation/results/test_access_log.jsonl       |   76 +
 evaluation/run.py                              |   43 +-
```

```
git diff --stat frozen-v1 eval-test-v1 -- ai-engine/matching_engine/ config/ ai-engine/data/
(aucune sortie)
```

**Le moteur, la configuration et les fichiers de données sont intacts entre le gel et les
résultats.** Les quatre premiers fichiers sont les résultats eux-mêmes et le journal
d'accès. Le cinquième, `run.py`, porte le correctif `272dbb5` : le diff est **uniquement
une indentation**, le bloc d'extraction passant à l'intérieur du `with unlock_test(...)`.
Aucune ligne de logique ne change — vérifiable ligne à ligne dans le diff.

---

## 1. Les trois CV les moins bien classés

| CV | NDCG@5 | projets détectés | segmentation fiable | compétences extraites |
|---|---|---|---|---|
| `CVT-08` | **0,5742** | 8 | oui | 15 |
| `CVT-11` | **0,7668** | 10 | oui | 7 |
| `CVT-03` | **0,7881** | 0 | oui | 15 |

### 1.1 `CVT-08` — profil mobile, aucune offre notée ≥ 3

Ce CV n'a **aucune offre pertinente** : ses meilleures notes sont six 2 (`JOB-03`, `JOB-05`,
`JOB-06`, `JOB-10`, `JOB-15`, `JOB-24`). P@5 et R@5 l'excluent donc (§21, D-022), mais son
NDCG@5 est défini et il entre dans la moyenne. **Son NDCG@5 bas est d'abord structurel** :
avec un IDCG@5 composé de quatre 2, tout classement qui place une offre notée 1 en tête est
lourdement pénalisé.

| rang | hybride | note | S_skills | S_proj | S_educ | S_global |
|---|---|---|---|---|---|---|
| 1 | `JOB-02` | 1 | 0,625 | **1,000** | 1,000 | 0,785 |
| 2 | `JOB-03` | 2 | 0,500 | **1,000** | 1,000 | 0,516 |
| 3 | `JOB-21` | 1 | 0,400 | **1,000** | 1,000 | **0,997** |
| 4 | `JOB-29` | 1 | 0,478 | 0,918 | 1,000 | 0,408 |
| 5 | `JOB-19` | 0,5 | 0,408 | **1,000** | 1,000 | 0,700 |

Top-5 idéal : `JOB-03`, `JOB-05`, `JOB-06`, `JOB-10`, `JOB-15` (toutes notées 2).

**Offres surclassées, cause par cause.**

- **`JOB-02` (note 1, rang 1) — `S_global` trompeur + `S_projects` saturé.** Le CV apporte
  `css`, `git`, `html`, `javascript`, `rest-api` en `EXACT`, mais **`angular`,
  `typescript` et `responsive-design` sont `MISSING`** : ce sont les trois compétences qui
  font l'identité de l'offre. L'annotatrice a noté 1 à bon droit — « proche n'est pas
  présent » (§19.2). Le moteur, lui, donne 0,625 de `S_skills` parce que les compétences
  génériques du web pèsent autant que les spécifiques, et surtout **`S_projects` = 1,000**
  et `S_global` = 0,785. **Cause : `S_projects` saturé et `S_global` trompeur.**
- **`JOB-21` (note 1, rang 3) — `S_global` trompeur, cas le plus net.** `S_global` =
  **0,997**, pratiquement le maximum, alors que **six compétences sur dix sont `MISSING`**
  (`llm`, `rag`, `nlp`, `vector-database`, `glpi`, `sharepoint`). Le CV ne contient rien
  d'IA : les quatre présentes sont `javascript`, `python`, `rest-api`, `sql`. Un sous-score
  de similarité globale à 0,997 pour un rapprochement que l'annotatrice note 1 est une
  erreur de mesure, pas une divergence de jugement. **Voir §3 : la cause est la troncature
  à 128 tokens.**
- **`JOB-19` (note 0,5, rang 5) — `S_global` trompeur.** `S_skills` = 0,408 avec `ci-cd`,
  `csharp`, `dotnet`, `llm` tous `MISSING`, donc l'offre ne devrait pas approcher le top 5 ;
  `S_global` = 0,700 et `S_projects` = 1,000 la portent.
- **`JOB-29` (note 1, rang 4) — pondération.** Sept compétences présentes, mais toutes
  périphériques (`git`, `java`, `rest-api`, `sql`, `css`, `html`, `javascript`) tandis que
  `spring-boot`, `junit`, `oop`, `unit-testing`, `angular`, `react` manquent. C'est le biais
  connu de §9.1 : le nombre de compétences présentes compte, pas leur centralité. **Cause :
  pondération**, inhérente à la formule et documentée.

**Aucune annotation discutable sur ce CV** : les cinq notes du top 5 sont cohérentes avec
§19.2.

### 1.2 `CVT-11` — profil électronique embarqué, dictionnaire insuffisant

| rang | hybride | note | S_skills | S_proj | S_educ | S_global |
|---|---|---|---|---|---|---|
| 1 | `JOB-28` | **4** | — | — | — | — |
| 2 | `JOB-07` | 1 | 0,232 | **1,000** | **0,000** | **1,000** |
| 3 | `JOB-12` | 2 | 0,200 | 0,949 | 1,000 | 0,678 |
| 4 | `JOB-16` | **3** | — | — | — | — |
| 5 | `JOB-18` | **0** | 0,067 | **1,000** | **0,000** | **0,979** |

**Le moteur réussit l'essentiel** : `JOB-28`, la seule offre notée 4, est au rang 1. Les
erreurs sont en dessous.

- **`JOB-18` (note 0, rang 5) — `S_global` trompeur, cas extrême.** Une offre « Développeur
  Fullstack Laravel » pour un profil électronique : **quatorze compétences sur quinze sont
  `MISSING`**, seul `git` est présent, `S_skills` = 0,067 et `S_education` = 0,000. Et
  pourtant `S_global` = **0,979** et `S_projects` = **1,000** la hissent au rang 5. Une
  offre notée 0 dans le top 5 par deux sous-scores textuels contre l'avis de tous les
  autres. **Cause : `S_global` trompeur + `S_projects` saturé.**
- **`JOB-07` (note 1, rang 2) — idem.** `S_global` = 1,000 (valeur maximale), `S_skills` =
  0,232, `S_education` = 0,000.
- **`JOB-11` (note 3, manquée, rang 10) — terme absent du dictionnaire.** `S_skills` =
  **0,000** : aucune des quatre compétences de l'offre (`odoo`, `erpnext`, `data-science`,
  `data-visualization`) n'est dans le CV, ce qui est exact. L'annotatrice a noté 3 sur la
  base du contexte industriel et IoT, que le moteur ne peut pas voir en compétences.
  **Cause : dictionnaire** — et plus profondément, la pertinence jugée ici ne passe pas par
  des libellés de compétences.

**Le dictionnaire est la cause de fond sur ce CV** : **quinze termes** y sont hors
dictionnaire (`STM32`, `PWM`, `GPIO`, `ADC`, `UART`, `I2C`, `SPI`, `RTOS`, `Assembleur`,
`DHT11`, `LCD`, `Proteus`, `STM32CubeIDE`, `Arduino IDE`, `oscilloscope`) contre **sept
compétences extraites**. Deux tiers du profil technique réel sont invisibles au moteur.
C'est la limite de couverture de §31, mesurée sur un cas.

### 1.3 `CVT-03` — profil fullstack JavaScript, zéro projet détecté

| rang | hybride | note | S_skills | S_proj | S_educ | S_global |
|---|---|---|---|---|---|---|
| 1 | `JOB-02` | 2 | 0,625 | **0,000** | 1,000 | 0,722 |
| 2 | `JOB-01` | **4** | — | **0,000** | — | — |
| 3 | `JOB-29` | 2 | 0,391 | **0,000** | 1,000 | 0,642 |
| 4 | `JOB-18` | 1 | 0,333 | **0,000** | 1,000 | 0,596 |
| 5 | `JOB-06` | **3** | — | **0,000** | — | — |

- **`JOB-01` (note 4) est au rang 2, derrière `JOB-02` (note 2)**, et l'écart est de
  **0,0017** (0,5597 contre 0,5580). Une permutation à 1,7·10⁻³ coûte ici une part notable
  du NDCG@5. Les deux offres ont le même `S_skills` apparent (0,625) : `JOB-02` le doit à
  cinq compétences web génériques en manquant `angular`, `typescript`,
  `responsive-design` ; `JOB-01` le doit à neuf correspondances `EXACT` réelles.
  **Cause : pondération** — le dénominateur de §9.1 favorise l'offre qui demande peu.
- **`JOB-05` (note 3, manquée, rang 6) — `S_global` à 0,000.** `S_skills` = 0,333 avec
  `nodejs` et `react` présents, mais `S_global` = **0,000**, valeur plancher de la
  calibration : la similarité CV × offre est tombée sous `a_global` = 0,2868. L'offre est
  intitulée « QR code business card generator » et le CV est anglophone : le texte entier
  ne se rapproche pas, alors que deux compétences centrales sont là. **Cause : `S_global`
  trompeur**, cette fois par défaut et non par excès.
- **`S_projects` = 0,000 pour les 30 offres.** Voir §2 : ce n'est pas une propriété du CV,
  c'est un défaut de segmentation. **Un dixième et demi du score (`0,15`) est inerte sur ce
  CV.**

---

## 2. Constat majeur — la segmentation des projets se dégrade fortement sur le test

Mesuré sur les douze CV de test, et comparé au développement :

| CV | projets détectés | `(cid:` dans le texte | segmentation fiable |
|---|---|---|---|
| `CVT-01` | **0** | 12 | **non** |
| `CVT-02` | **0** | 2 | oui |
| `CVT-03` | **0** | 7 | oui |
| `CVT-04` | 8 | 2 | oui |
| `CVT-05` | 8 | 1 | **non** |
| `CVT-06` | 4 | 5 | **non** |
| `CVT-07` | **0** | 0 | **non** |
| `CVT-08` | 8 | 4 | oui |
| `CVT-09` | 5 | 4 | oui |
| `CVT-10` | **19** | 4 | **non** |
| `CVT-11` | 10 | 5 | oui |
| `CVT-12` | 7 | 0 | **non** |
| `SYN-01` à `SYN-09` (dév.) | **2 chacun** | **0** | **oui** |

Les sept CV de développement annotés ont **exactement 2 projets et aucun artefact**. Au
test : **quatre CV à 0 projet**, un CV à **19**, et **six CV sur douze** signalés non
fiables par le moteur lui-même.

**Conséquence directe sur `S_projects`**, mesurée sur les 360 paires CV × offre :

| CV | `S_projects` min | max | % exactement à 0 | % exactement à 1 |
|---|---|---|---|---|
| `CVT-01`, `CVT-02`, `CVT-03`, `CVT-07` | 0,000 | 0,000 | **100 %** | 0 % |
| `CVT-08` | 0,524 | 1,000 | 0 % | **63 %** |
| `CVT-10` | 0,768 | 1,000 | 0 % | **63 %** |
| `CVT-09` | 0,777 | 1,000 | 0 % | **47 %** |
| `CVT-11` | 0,636 | 1,000 | 0 % | 23 % |

`S_projects` est donc soit **plat à 0** (quatre CV), soit **saturé en haut** : les bornes
`a_proj` = 0,1093 et `b_proj` = 0,4207, estimées sur des projets bien délimités du
développement, sont appliquées à des fragments. **Dans les deux cas le sous-score ne
départage plus rien** — ce qui explique entièrement pourquoi l'ablation `- S_projects` est
neutre sur le test (0,8408 contre 0,8417).

**Deux causes distinctes, à ne pas confondre.**

1. **Titres détachés par la mise en page sur deux colonnes.** Le moteur les détecte et les
   nomme : « `« PROJETS »` était collé à la fin de `« QUELQUES PROJETS »` : titre détaché,
   mise en page sur deux colonnes » (`CVT-10`), « les titres `['projets', 'LANGUES']` se
   suivent sans contenu intercalé : leur contenu est mélangé » (`CVT-10`). C'est le cas
   **explicitement laissé non couvert par D-028** : « une continuation de ligne sans
   retrait, cas où un retour à la ligne peut encore passer pour un titre de projet ».
2. **Puces non décodables : `(cid:127)`.** Dix CV de test sur douze en contiennent, aucun
   CV de développement. `(cid:NNN)` est la sortie de pdfplumber quand un glyphe n'a pas de
   table `ToUnicode` — ici la puce `•`. La normalisation NFKC de §7.1 ne peut rien y faire :
   ce n'est pas un caractère Unicode mal formé, c'est l'absence de caractère. Or les puces
   sont le signal qui distingue une description de projet d'un titre de projet. **Le même
   défaut avait été rencontré et corrigé le 2026-12-03 dans le générateur des fixtures de
   mise en page** (police Helvetica remplacée par Vera) : il est ici dans les PDF des CV de
   test, générés indépendamment.

**Le garde-fou a fonctionné** : `est_fiable = False` et les `avertissements` sont produits
par le moteur pour six CV. Ils ne sont simplement pas agrégés dans les fichiers de
résultats, donc invisibles sans cette analyse.

---

## 3. Constat majeur — `S_global` ne voit que les 128 premiers tokens

Vérifié sur le modèle chargé :

```
max_seq_length du modèle    : 128
tokenizer.model_max_length  : 128
```

`paraphrase-multilingual-MiniLM-L12-v2` tronque à **128 tokens**, et
`sentence-transformers` le fait **silencieusement**. Mesure sur les textes réels :

| texte | longueur en tokens | part encodée |
|---|---|---|
| `CVT-08` | 408 | **31 %** |
| `CVT-11` | 485 | **26 %** |
| `CVT-03` | 505 | **25 %** |
| offres du corpus | 167 à 1023 (médiane 354) | **30 offres sur 30 tronquées** |

**Ce que `S_global` compare réellement.** Les 128 premiers tokens d'un CV couvrent le
bandeau et la section Formation. Pour `CVT-08` : « *CVT-08 Étudiant en Master 1
Informatique Développement mobile FORMATION 2026 — en cours Master 1 Informatique Institut
Supérieur d'Informatique… Licence en Informatique…* ». Les projets et les compétences sont
**hors fenêtre**. Côté offre, les 128 premiers tokens couvrent l'intitulé, l'entreprise et
le paragraphe de présentation — pas la liste des technologies.

**`S_global` mesure donc la ressemblance entre deux en-têtes**, pas entre un profil et une
offre. Cela explique précisément les anomalies de §1 :

- `CVT-08` × `JOB-21` : `S_global` = **0,997** avec six compétences `MISSING`. Deux
  en-têtes d'étudiant en informatique se ressemblent presque parfaitement.
- `CVT-11` × `JOB-18` : `S_global` = **0,979** pour une offre notée **0**.
- `CVT-03` × `JOB-05` : `S_global` = **0,000** alors que deux compétences centrales sont
  présentes — l'intitulé de l'offre est atypique, et le reste du texte n'est pas lu.

**Et cela explique le résultat d'ablation.** Retirer `S_global` **améliore** le NDCG@5
(0,8504 contre 0,8417), le P@5 (0,44 contre 0,40) et le R@5 (0,80 contre 0,733), **au
développement comme au test**. Ce n'était pas une bizarrerie statistique : le sous-score
mesurait autre chose que ce que §9.4 décrit.

**Nuance obligatoire** : `S_global` ne pèse que 0,10, et l'hybride dépasse quand même les
deux baselines. Surtout, **B2 est exactement `S_global` seul** (§20) : la troncature
affecte donc **aussi la baseline B2**, et son score bas (0,6115) en est en partie
l'explication. La comparaison hybride vs B2 reste valide — les deux subissent la même
troncature — mais B2 n'est pas « la similarité d'embeddings » en général, c'est « la
similarité des 128 premiers tokens ». **À écrire au rapport sous cette forme**, sans quoi
la conclusion de QR1 face à B2 serait surinterprétée.

---

## 4. Classement des causes

Sur les quinze offres mal placées examinées :

| cause | occurrences | gravité |
|---|---|---|
| **`S_global` trompeur** (troncature à 128 tokens) | 6 | haute — explique les trois pires anomalies |
| **`S_projects` dégradé** (segmentation) | 5 | haute — un sous-score inerte sur 12 CV |
| **pondération** (§9.1, centralité ignorée) | 3 | moyenne — inhérente à la formule, documentée |
| **terme absent du dictionnaire** | 2 | moyenne — massive sur `CVT-11` (15 termes) |
| **`S_education`** | 0 | nulle — aucune erreur imputable |
| **annotation discutable** | **0** | — les notes examinées suivent §19.2 |

Deux remarques sur ce tableau. D'abord, **`S_education` n'apparaît pas** : la matrice non
relue de D-016 n'a produit aucune erreur dans les cas examinés, et ses deux valeurs à 0,000
(`CVT-11` × `JOB-07` et × `JOB-18`) étaient justes — un profil électronique face à des
offres web. Ensuite, **aucune annotation n'est en cause** : c'est un point en faveur du
guide et du kappa de 0,861, et cela signifie que les erreurs sont toutes dans le moteur ou
ses données.

---

## 5. Candidats soumis à D-036 — aucune décision prise ici

D-036 autorise la correction d'un **bug avéré** après le test, à condition de rapporter les
deux résultats et de citer le commit ; tout le reste devient une perspective. Les trois
constats ci-dessus sont présentés à l'arbitrage de l'étudiante, **sans aucune estimation du
gain** : la calculer serait du réglage sur le test.

| constat | bug avéré ? | argument |
|---|---|---|
| **Puces `(cid:127)` non décodées** | **probablement oui** | §7.1 exige la normalisation de tout texte avant extraction ; un glyphe sans `ToUnicode` fait échouer la segmentation que §7.2 décrit. Un test peut échouer en citant §7.2 sans invoquer aucun résultat du test — c'est le critère de D-036. |
| **Projets sur-découpés / non détectés** | **non, limite déjà déclarée** | D-028 énonce explicitement que la continuation de ligne sans retrait reste non couverte, et §31 le répète. Le code fait ce que la spécification décrit, avec une limite écrite d'avance. Perspective. |
| **Troncature de `S_global` à 128 tokens** | **non, mais à déclarer** | §9.4 dit `cal(cos(e_CV, e_offre))` sans spécifier de longueur, et §12 fige le modèle. Le code applique la spécification. C'est une **limite non déclarée** du choix de modèle, à ajouter à §31, et une perspective forte (découpage en fenêtres puis moyenne, ou modèle à contexte long). |

Si le premier était retenu comme bug, D-036 impose un `eval-test-v2` **avec les deux
tableaux**, `eval-test-v1` restant en place.

---

## 6. Ce que cette analyse ne dit pas

- Elle porte sur **trois CV sur douze** et quinze offres mal placées. Les causes comptées
  ci-dessus ne sont pas des fréquences générales.
- Les CV sont **synthétiques** (D-013). Que dix sur douze portent des puces non décodables
  est une propriété de leur générateur, pas une mesure de la réalité des CV. Le sens à
  retenir est inverse de ce qu'on croirait : **le test a été plus dur que le développement**
  sur la mise en page, parce que le générateur était distinct — c'est exactement la parade
  de R13 qui a fonctionné.
- Aucun chiffre n'a été recalculé avec une configuration modifiée.


---

## 7. Suite donnée — `eval-test-v2`, le 2026-12-05

L'étudiante a retenu **un seul** des trois candidats comme bug avéré : les puces
`(cid:N)` (D-038). Les deux autres sont restés des limites, ajoutées à §31.

**Le correctif n'a changé aucune métrique.** Les douze NDCG@5 de l'hybride, de B1 et de B2,
les quatre ablations, les trois jeux de sensibilité, P@5, R@5 et les deux F1 d'extraction
sont identiques entre `eval-test-v1` et `eval-test-v2`.

Il agit pourtant : les `(cid:N)` de début de ligne disparaissent dans six CV (`CVT-01`
12 → 0, `CVT-06` 5 → 0, `CVT-08` 4 → 0, `CVT-09` 4 → 0, `CVT-10` 4 → 0, `CVT-11` 5 → 0).
Seul effet observable : les cosinus TF-IDF de **B1** montent d'environ 0,002 sur ces six CV,
le texte portant moins de jetons parasites — **sans aucune permutation de rangs**.

**Les nombres de projets détectés sont inchangés** (4 CV à 0, un à 19). Les deux causes
dominantes sont donc ailleurs, et toutes deux hors du périmètre volontairement minimal du
correctif : les **titres détachés** par la mise en page (§2, limite D-028) et les puces
`(cid:N)` **en milieu de ligne** (`CVT-02`, `CVT-03`), conséquence du recollage des lignes
en colonnes.

**Ce que cela apprend.** Le §2 de cette analyse imputait la dégradation de `S_projects` à
deux causes sans pouvoir les départager. v2 les sépare : le décodage des puces, à lui seul,
**n'explique rien** des résultats. La mise en page sur deux colonnes porte l'essentiel du
problème — ce qui était déjà la réserve de D-028, désormais chiffrée par l'absence d'effet
de l'autre correctif.

---

## 8. Biais en faveur des offres courtes — constaté le 2026-12-06, hors évaluation

**D'où vient ce constat, et ce qu'il n'est pas.** Il ne vient pas de l'évaluation. Il a été
observé au premier démarrage de bout en bout de l'application, sur le **catalogue de
démonstration** (`JOB-101` à `JOB-107`, `origin: PUBLISHED`, jamais évalué, §5.1) et avec
`SYN-01`, un CV de **développement**. Aucune métrique de §21 n'en dépend, aucun chiffre de
`eval-test-v1` n'est modifié, et le moteur n'est pas touché (D-039). Il est consigné ici
parce que c'est le bon endroit pour une cause de mauvais classement, et parce qu'il
**précise** une cause déjà comptée au §4.

### 8.1 Le fait

Pour `SYN-01`, profil fullstack Java, `JOB-102` (« Ingénieur AI ») arrive **devant**
`JOB-106` (« FullStack & Mobile »). Le classement surprend ; l'explication le justifie.

| contribution au score | `JOB-102` (rang 1, 49 %) | `JOB-106` (rang 2, 45 %) |
|---|---|---|
| `S_skills` (×0,70) | 0,4286 → **0,3000** | 0,3333 → **0,2333** |
| `S_projects` (×0,15) | 0,4879 → 0,0732 | 0,6620 → **0,0993** |
| `S_education` (×0,05) | 1,0000 → 0,0500 | 1,0000 → 0,0500 |
| `S_global` (×0,10) | 0,7047 → 0,0705 | 0,6903 → 0,0690 |

### 8.2 La cause, mesurée et non supposée

**`S_global` n'y est pour rien** : l'écart de contribution vaut **0,0015**. `S_projects`
**favorise** l'offre perdante (+0,0261). La totalité de l'écart vient de `S_skills`, et
précisément de son **dénominateur** : `JOB-102` nomme **7** compétences dont 3 sont couvertes
(`docker`, `python`, `rest-api` en `EXACT`), `JOB-106` en nomme **9** dont 3 (`git`, `java`
en `EXACT`, `jakarta-ee` en `ALIAS`). Même numérateur, dénominateur plus petit.

Cette mesure **corrige une hypothèse** qui avait été avancée — la troncature à 128 tokens
(§3). Elle est réelle, mais elle n'explique pas ce cas. Règle à retenir pour le rapport :
on n'attribue pas un effet à une cause sans l'avoir mesuré.

### 8.3 Ce n'est pas un bug, et à quoi cela se rattache

`S_skills = Σ wᵢ·mᵢ / Σ wᵢ` est une **proportion** (§9.1). À compétences trouvées égales,
une offre qui demande moins est donc plus facile à bien scorer. Le code applique exactement
la formule : critère de D-036 non rempli, aucune relance.

C'est la **même famille** que la cause « pondération » du §4 (3 occurrences sur les quinze
offres mal placées du test) : la formule traite toutes les compétences d'une offre à
égalité, qu'elles soient centrales ou secondaires. Le §4 l'observait **au sein** d'une
offre ; le présent constat l'observe **entre** offres de longueurs différentes. Le décompte
du §4 n'est pas modifié : il porte sur le test, ces deux offres n'en font pas partie.

Voisin de **D-017** mais distinct : D-017 porte sur les alternatives « X ou Y » *dans* une
offre, celui-ci sur la comparaison *entre* offres. Et contrairement à D-017, le biais n'est
pas à sens unique — il **avantage** les offres peu exigeantes au lieu de pénaliser le
candidat.

### 8.4 Ce qu'on en fait

- **Limites (§31)** : le constat, écrit comme ci-dessus, avec le lien vers la cause
  « pondération » du §4.
- **Perspectives (§32)** : pondérer les compétences selon leur importance dans l'offre
  (centralité), ce qui corrigerait les deux faces du même problème.
- **Soutenance** : c'est un bon moment de démonstration et non une gêne. Le classement
  surprend, le panneau le justifie compétence par compétence, et c'est le panneau qui a fait
  découvrir le biais. C'est exactement l'usage attendu de l'explicabilité (§13).

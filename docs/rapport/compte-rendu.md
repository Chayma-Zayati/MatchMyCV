# MatchMyCV — matching explicable entre un CV et une offre

**Projet de fin d'année, Master 1 informatique — ISIMM, 2026–2027**

---

## Résumé

MatchMyCV classe des opportunités professionnelles pour un CV en combinant trois
signaux — correspondance de compétences normalisées, similarité de projets et
similarité globale — et justifie chaque rang compétence par compétence. L'approche
hybride a été réglée sur 10 CV de développement, gelée, puis évaluée **une seule
fois** sur 12 CV de test et 30 offres de stage réelles. Elle obtient un **NDCG@5
moyen de 0,8417**, contre 0,7484 pour une baseline lexicale TF-IDF et 0,6115 pour
une similarité d'embeddings seule. Le F1 d'extraction des compétences atteint
**0,9363**, au-dessus du seuil de 0,80 fixé à l'avance. Avec 12 CV, ces écarts sont
des **indications**, non des démonstrations ; l'analyse d'erreurs en identifie les
causes mesurées.

---

## 1. Introduction et objectifs

Un candidat qui cherche un stage lit des dizaines d'offres sans savoir lesquelles
correspondent vraiment à son profil. Deux familles d'outils existent. Le **matching
lexical** compare des mots : il manque « Postgres » quand l'offre écrit
« PostgreSQL ». Le **matching par embeddings** rapproche des textes entiers : il
rattrape les reformulations, mais rapproche aussi des concepts éloignés et
n'explique pas ses décisions.

**Problématique.** Comment combiner la normalisation des compétences, le matching
exact et la similarité sémantique afin d'améliorer le classement des opportunités,
tout en fournissant des explications compréhensibles ?

Le cœur du travail est **un moteur de matching hybride explicable et son évaluation
expérimentale** ; l'application web est un démonstrateur. L'évaluation est
volontairement étroite — un seul domaine, les stages en informatique — là où le
produit accepte tout type d'offre.

<!-- Source : CLAUDE.md §3 et §4 ; hypothèses figées avant toute exécution. -->

| Id | Question de recherche | Hypothèse testée | Mesure |
|---|---|---|---|
| QR1 | L'hybride classe-t-il mieux qu'un matching par mots-clés et qu'une similarité d'embeddings seule ? | **H1** hybride > B1 ; **H2** hybride ≥ B2 | NDCG@5, P@5, R@5 |
| QR2 | Quelle est la contribution de chaque composant ? | **H3** retirer la normalisation dégrade le NDCG@5 | Ablation |
| QR3 | Quelle part des erreurs vient de l'extraction plutôt que du moteur ? | **H4** F1 d'extraction ≥ 0,80 | P, R, F1 ; analyse d'erreurs |

Les hypothèses sont **testées, pas présumées** : un résultat qui en réfute une est
rapporté et analysé.

---

## 2. Approche et architecture

### 2.1 Le pipeline

Le traitement est **déterministe** : à entrée et configuration identiques, le
résultat est identique. Aucun modèle de langage n'intervient dans un score.

```text
CV (PDF) ─► texte (pdfplumber, NFKC) ─► segmentation ─► compétences ─► normalisation ─► preuves
                                                        projets, formation
Offre    ─► texte (NFKC) ─► compétences ─► normalisation ─► required / preferred
                                   │
                                   └─► embeddings ─► MATCHING HYBRIDE ─► score + 4 sous-scores ─► explication
```

Les compétences sont reconnues par un dictionnaire de **231 entrées**, chacune avec
son identifiant canonique et ses alias. La correspondance la plus longue est
prioritaire et les frontières de mots sont strictes : `Java` n'est jamais extrait de
`JavaScript`, et `C`, `C#`, `C++` restent distincts. Chaque compétence trouvée dans
un CV porte sa **preuve** : la section, l'extrait de texte et le terme d'origine.

### 2.2 La cascade de décision

Chaque compétence demandée par l'offre reçoit une étiquette, de la plus sûre à la
moins sûre. Aucune similarité inférieure au seuil τ ne donne de crédit partiel.

<!-- Source : CLAUDE.md §8 ; τ = 0,85 lu dans config/frozen.yaml. -->

| Étiquette | Condition | Crédit mᵢ |
|---|---|---|
| `EXACT` | même identifiant canonique, même écriture | 1 |
| `ALIAS` | même identifiant canonique, écriture différente | 1 |
| `SEMANTIC` | pas d'identifiant commun, cosinus ≥ τ | la similarité |
| `MISSING` | cosinus < τ | 0 |

### 2.3 Le score

```text
S_match = 0,70·S_skills + 0,15·S_projects + 0,05·S_education + 0,10·S_global
```

`S_skills` est la proportion pondérée de compétences couvertes (poids 2 si requise,
1 si souhaitée). `S_projects` est la moyenne calibrée des deux projets du CV les plus
proches de l'offre. `S_education` croise le domaine de formation et le domaine de
l'offre (1 / 0,5 / 0). `S_global` compare l'embedding du CV à celui de l'offre. Les
similarités cosinus sont ramenées sur [0, 1] par une calibration linéaire bornée aux
centiles 5 et 95 mesurés **sur le développement uniquement**.

### 2.4 L'explicabilité

Le résultat affiché n'est pas un nombre seul : il porte les quatre sous-scores, et
pour chaque compétence de l'offre son étiquette, son poids et **la preuve tirée du
CV**, écrite en clair. Un niveau de maîtrise n'est jamais affiché — le système ne le
mesure pas. La compatibilité est distincte de l'éligibilité : les conditions
détectées dans une offre (diplôme, années d'expérience) ne modifient jamais le score.

### 2.5 L'architecture

```text
React + TypeScript ──REST──► Spring Boot ──JPA──► PostgreSQL 16 + pgvector
                                 │
                                 └──HTTP──► FastAPI (sans état) ── matching_engine
                                                                   ▲
                                   scripts d'évaluation ───────────┘ (import direct)
```

Le point important n'est pas le découpage en services mais la flèche de droite : **le
même package Python sert l'application et les scripts d'évaluation**. Aucune formule
n'est recopiée, donc l'écran ne peut pas afficher un score que le rapport ne
produirait pas. Un test le vérifie en comparant, pour une même paire, le score rendu
par l'API à celui du script d'évaluation : l'écart est **exactement nul**.

---

## 3. Protocole expérimental

### 3.1 L'ordre des opérations

L'ordre ci-dessous est contraignant et a été suivi sans exception.

```text
DONNÉES → ANNOTATION → DÉVELOPPEMENT → RÉGLAGE → frozen.yaml → GEL DU CODE → TEST (une seule fois)
```

Le découpage développement / test a été **figé avant toute annotation**, le
2026-11-30. Aucun CV de test n'a servi à enrichir le dictionnaire, à régler le seuil
τ, les poids ou la calibration. La configuration retenue est versionnée dans
`config/frozen.yaml` sous le nom `frozen-v1`, et le moteur **refuse de démarrer** si
l'un des fichiers de données figés a changé — l'empreinte SHA-256 est recalculée au
chargement.

### 3.2 Les données

<!-- Source : dataset/metadata/split.json, dataset/jobs/, evaluation/results/kappa.json. -->

| Élément | Valeur |
|---|---|
| Offres | 30 stages réels en informatique, collectés et retranscrits à la main |
| CV | 22 — 10 de développement (`SYN-*`), 12 de test (`CVT-*`) |
| Paires annotées | 570, échelle de pertinence 0 à 4 |
| Double annotation | 100 paires, deux annotatrices, **kappa quadratique 0,861** |
| Vérité terrain des offres | 276 compétences attendues, écrites **avant** d'exécuter l'extracteur |

**Tous les CV sont synthétiques, développement et test.** Le plan initial prévoyait
douze vrais CV anonymisés ; il a été abandonné faute de pouvoir obtenir des
consentements écrits dans le délai. Le statut synthétique est déclaré partout, et la
conséquence est écrite en §6 : les résultats sont probablement meilleurs que sur de
vrais CV. L'atténuation retenue est que le générateur des CV de test diffère de celui
du développement et n'a eu accès ni aux offres ni au dictionnaire.

### 3.3 Les métriques et les méthodes comparées

Une offre est **pertinente** si sa note d'annotation est ≥ 3. P@5 et R@5 portent sur
les 10 CV de test qui ont au moins une offre pertinente ; NDCG@5 porte sur les 12,
leurs notes n'étant pas toutes nulles. Les notes 0 à 4 servent de gains linéaires,
comme dans `ndcg_score` de scikit-learn, auquel l'implémentation est comparée par un
test.

<!-- Source : CLAUDE.md §20 ; code dans evaluation/baselines/. -->

| Méthode | Définition |
|---|---|
| **B1** lexicale | cosinus TF-IDF (unigrammes + bigrammes) entre le texte du CV et celui de l'offre, sans dictionnaire |
| **B2** sémantique | cosinus entre l'embedding du CV et celui de l'offre, soit `S_global` seul |
| **Hybride** | `S_match` avec la configuration gelée |

### 3.4 Le réglage

Trois familles d'hyperparamètres ont été réglées sur le développement : les quatre
bornes de calibration, le seuil τ, puis les poids. Le balayage de τ a retenu 0,55,
mais la vérification manuelle des rapprochements `SEMANTIC` y a trouvé des
rapprochements **sans lien de sens** (`aws` ← `uml`, `mlops` ← `r-lang`). Une règle
écrite **avant** la mesure imposait alors de prendre le plus petit τ qui les élimine
tous : **τ = 0,85**, au prix annoncé de −0,052 de NDCG@5 sur le développement. Les
101 rapprochements ont été jugés à la main : 36 acceptables, 65 faux.

---

## 4. Résultats

Exécution **unique** sur le test, le 2026-12-05, avec la configuration gelée.

### 4.1 QR1 — l'hybride face aux baselines

<!-- Source : evaluation/results/evaluation_test.json, section "principaux" et "comparaisons". -->

| | Hybride | B1 (TF-IDF) | B2 (`S_global`) |
|---|---|---|---|
| NDCG@5 moyen (12 CV) | **0,8417** | 0,7484 | 0,6115 |
| NDCG@5 médian | 0,8646 | 0,7822 | 0,6700 |
| P@5 moyen (10 CV) | 0,40 | 0,38 | 0,28 |
| R@5 moyen (10 CV) | 0,7333 | 0,70 | 0,475 |
| Écart moyen face à l'hybride | — | +0,0933 | +0,2302 |
| CV gagnés / égalité / perdus | — | 7 / 0 / 5 | 10 / 0 / 2 |
| Wilcoxon apparié (*indicatif*) | — | p = 0,2661 | p = 0,0093 |

**H2 est nettement soutenue** : l'hybride dépasse B2 de 0,2302 et gagne sur 10 CV
sur 12, alors que H2 ne demandait qu'une égalité. **H1 est soutenue, mais
faiblement** : l'écart moyen de +0,0933 est porté par deux CV où B1 s'effondre
(`CVT-02` 0,4120 → 1,0000 ; `CVT-05` 0,4073 → 0,8620), et B1 bat l'hybride sur cinq
CV. Sur 12 CV, c'est une indication et non une démonstration.

<!-- Source : evaluation/results/evaluation_test.json, champ par_cv de chaque méthode. -->

| CV | Hybride | B1 | B2 | | CV | Hybride | B1 | B2 |
|---|---|---|---|---|---|---|---|---|
| CVT-01 | 0,7991 | 0,8318 | 0,7796 | | CVT-07 | 0,8705 | 0,9089 | 0,7816 |
| CVT-02 | **1,0000** | 0,4120 | 0,6153 | | CVT-08 | **0,5742** | 0,7961 | 0,6918 |
| CVT-03 | 0,7881 | 0,7457 | 0,8319 | | CVT-09 | 0,9428 | 0,7527 | 0,1178 |
| CVT-04 | 0,8763 | 0,9414 | 0,5144 | | CVT-10 | 0,8672 | 0,7683 | 0,5443 |
| CVT-05 | 0,8620 | 0,4073 | 0,7388 | | CVT-11 | 0,7668 | 0,6597 | 0,6989 |
| CVT-06 | 0,9070 | 0,8474 | 0,6481 | | CVT-12 | 0,8464 | 0,9094 | 0,3752 |

Une **analyse de sensibilité préenregistrée** complète ce tableau : les mêmes
métriques ont été calculées avec deux autres jeux de poids, décidés avant d'avoir vu
un seul chiffre du test et ne servant **jamais** à choisir. Les trois jeux dépassent
les deux baselines (A : 0,8564 ; B, gelé : 0,8417 ; C : 0,8585). La conclusion de QR1
est donc **robuste au choix des poids** — argument plus solide que l'écart de 0,0051
qui avait départagé les jeux au développement.

### 4.2 QR2 — ablation

<!-- Source : evaluation/results/evaluation_test.json, section "ablation". Le poids retiré est redistribué proportionnellement. -->

| Variante | NDCG@5 moyen | P@5 | R@5 | Écart |
|---|---|---|---|---|
| Hybride complet | 0,8417 | 0,40 | 0,7333 | — |
| − normalization | 0,8385 | 0,40 | 0,7333 | −0,0032 |
| − `S_global` | **0,8504** | **0,44** | **0,80** | +0,0087 |
| − `S_projects` | 0,8408 | 0,40 | 0,7333 | −0,0009 |

**H3 va dans le bon sens, mais l'écart n'est pas séparable du bruit** : retirer la
normalisation coûte 0,0032, et sept CV sur douze ne bougent pas du tout. Ce résultat
était annoncé : au développement, la même ablation faisait *mieux* que le moteur
complet, et la vérification offre par offre avait montré que la totalité de l'écart
venait d'un seul CV. L'ablation ne mesure que le classement : la normalisation reste
indispensable au F1 d'extraction et aux preuves affichées.

**Retirer `S_global` améliore le classement**, au développement comme au test, et
améliore aussi P@5 et R@5. La cause est mesurée et expliquée en §5. Le moteur **n'a
pas été modifié** pour autant : l'évaluation était close, et corriger après avoir vu
le test aurait invalidé le protocole.

`S_projects` est neutre (−0,0009), pour une raison également mesurée : sa
segmentation se dégrade fortement sur le test.

### 4.3 QR3 et H4 — extraction des compétences

Deux lectures ont été fixées **avant** l'exécution. La première mesure ce que
l'extracteur trouve de ce que le dictionnaire sait exprimer ; la seconde compte en
plus, comme manqués, les termes qu'une lectrice a relevés mais que le dictionnaire ne
connaît pas.

<!-- Source : evaluation/results/evaluation_test.json, section "extraction". -->

| | Précision | Rappel | F1 | TP / FP / FN |
|---|---|---|---|---|
| 12 CV de test — extraction | 0,8803 | **1,0000** | **0,9363** | 125 / 17 / 0 |
| 12 CV de test — bout en bout | 0,8803 | 0,6158 | 0,7246 | 125 / 17 / 78 |
| 30 offres du corpus | 0,9220 | 0,9855 | 0,9527 | 272 / 23 / 4 |

**H4 est atteinte** : 0,9363 ≥ 0,80, seuil fixé à l'avance. **La réponse à QR3 est
l'écart entre les deux lectures, soit 0,2117.** Le rappel est parfait sur ce que le
dictionnaire exprime — **zéro faux négatif sur 125** — donc les pertes ne viennent pas
de l'extracteur mais des **78 termes que le dictionnaire ignore**. La part imputable
aux données plutôt qu'au moteur est ainsi chiffrée, non supposée. Cas extrême :
`CVT-11` porte 15 termes hors dictionnaire (`STM32`, `GPIO`, `UART`, `I2C`, `RTOS`…)
pour 7 compétences extraites.

Un rappel de 1,0000 traduit aussi la régularité de CV générés : sur de vrais CV il
serait plus bas, et le F1 avec lui.

---

## 5. Analyse d'erreurs et limites

### 5.1 Les causes, comptées

Les trois CV les moins bien classés ont été repris offre par offre, et chaque offre
mal placée s'est vu attribuer une cause.

<!-- Source : evaluation/results/error_analysis.md §4, 15 offres mal placées examinées. -->

| Cause | Occurrences | Commentaire |
|---|---|---|
| `S_global` trompeur | 6 | troncature à 128 tokens ; explique les trois pires anomalies |
| `S_projects` dégradé | 5 | segmentation des projets ; sous-score inerte ou saturé |
| Pondération | 3 | la formule ignore la centralité d'une compétence |
| Terme absent du dictionnaire | 2 | massif sur `CVT-11` |
| `S_education` | 0 | aucune erreur imputable |
| Annotation discutable | **0** | les notes examinées suivent le guide |

Qu'aucune annotation ne soit en cause est un point en faveur du guide et du kappa de
0,861. Que `S_education` n'apparaisse pas tempère la réserve sur sa matrice non
relue.

### 5.2 Les deux constats majeurs

**`S_global` ne compare que les 128 premiers tokens.** Le modèle d'embeddings a une
longueur maximale de 128 tokens et tronque **en silence**. Mesuré : seuls 25 à 31 %
d'un CV de test sont encodés, et **les 30 offres sur 30** sont tronquées (médiane 354
tokens). `S_global` compare donc deux en-têtes, pas deux textes — d'où des anomalies
comme `S_global` = 0,997 sur une paire portant six compétences `MISSING`. Le code
applique exactement ce que la spécification demandait : **c'est la spécification qui
était naïve**. Cette limite affecte aussi B2, qui *est* `S_global` seul : la
comparaison hybride / B2 reste valide, les deux subissant la même contrainte, mais B2
n'est pas « la similarité d'embeddings » en général.

**La segmentation des projets se dégrade hors du développement.** Les 7 CV de
développement ont exactement deux projets chacun et aucun avertissement ; au test, 4
CV sur 12 en ont **zéro**, un en a **19**, et le moteur signale lui-même 6 CV sur 12
comme non fiables. `S_projects` y est donc soit plat à 0, soit saturé — jusqu'à 63 %
des paires exactement à 1 — ce qui explique la neutralité de son ablation.

### 5.3 Limites principales

<!-- Source : CLAUDE.md §31 ; chaque limite y renvoie à la mesure ou à la décision qui l'établit. -->

| Limite | Portée |
|---|---|
| **Tous les CV sont synthétiques** | F1 et NDCG probablement meilleurs que sur de vrais CV |
| **12 CV, 30 offres, un seul domaine** | écarts indicatifs, non généralisables |
| **Annotation par deux étudiantes** | pas par des recruteurs |
| **τ, bornes et poids réglés sur 7 CV** | trois familles d'hyperparamètres sur le même petit échantillon |
| **τ = 0,85 désactive presque la branche `SEMANTIC`** | 5 rapprochements seulement ; prix mesuré de la prudence |
| **Seulement 6,5 % de paires pertinentes** | P@5 ne peut structurellement pas dépasser 0,8 |
| **Le NDCG@5 discrimine peu ici** | les huit valeurs de τ tiennent dans 0,05 d'écart |
| **`S_skills` est une proportion** | une offre qui nomme moins de compétences est plus facile à bien scorer |
| **Alternatives non regroupées** | « Flutter ou React Native » compte double : sous-estimation assumée |
| **Un seul modèle d'embeddings** | la comparaison annoncée n'a pas eu lieu, pour ne pas ajouter un réglage |

Deux réserves de méthode méritent d'être nommées. D'abord, **une limite écrite dans
un rapport n'empêche pas l'application d'affirmer le contraire** : l'interface a
longtemps annoncé « votre CV entier comparé à l'offre entière », phrase devenue fausse
le jour de la mesure de troncature, et seul un test l'en empêche désormais. Ensuite,
plusieurs écarts observés tiennent à **un seul CV sur sept ou douze** ; une moyenne
sur un si petit échantillon se renverse avec un cas particulier, et c'est pourquoi
les résultats sont rapportés CV par CV et non seulement en moyenne.

---

## 6. Réalisation

L'application est un démonstrateur local, lancé par `docker compose up` depuis un
clone propre.

<!-- Source : dépôt du projet ; comptes de tests relevés le 2026-12-21. -->

| Couche | Technologie | Rôle |
|---|---|---|
| Interface | React 19, TypeScript, Vite, Tailwind | affichage seul, aucun calcul de score |
| API | Spring Boot 3.5, Java 21, JPA, Flyway | validation, persistance, orchestration ; seul propriétaire des données |
| Moteur | FastAPI, sentence-transformers | sans état ; expose le moteur gelé |
| Base | PostgreSQL 16 + pgvector | 10 tables, migrations versionnées |

L'interface compte un accueil, sept écrans — dépôt du CV, classement du catalogue,
détail d'une offre avec ses preuves, analyse d'une offre collée, catalogue,
publication d'une offre, connexion d'entreprise — et une vue « Mon CV » qui montre ce
que l'extraction a compris, sans aucune offre. Le parcours candidat ne
demande **aucun compte**. Publier une offre en exige un : le compte établit la
**propriété** d'une offre — qui l'a publiée, donc qui peut en répondre — et **non
l'identité d'une société**, qu'aucune vérification n'atteste. Les mots de passe sont
hachés par BCrypt, le cookie de session est `HttpOnly` et `SameSite=Strict`,
l'identifiant de session change à la connexion, et une adresse inconnue reçoit le même
message qu'un mot de passe faux.

Trois propriétés sont vérifiées par des tests plutôt que promises : l'application
expose **le moteur évalué** et non une variante ; une même offre analysée seule ou
dans le classement donne le **même score** ; et aucune des 30 offres du corpus
scientifique ne peut entrer dans l'application, le cloisonnement étant un refus côté
serveur et non un filtre d'affichage.

La suite de tests compte **542 tests Python**, **159 tests Java** et **203 tests
front end**, pour une couverture de 97 % du moteur. Plusieurs garde-fous ont été
écrits après avoir vu un défaut passer inaperçu : empreinte du gel vérifiée au
chargement, détection d'une image Docker périmée, et contrôle que les types de
l'interface correspondent champ par champ aux objets du serveur.

---

## 7. Conclusion et perspectives

L'approche hybride classe mieux que les deux baselines sur ce corpus, nettement
devant la similarité d'embeddings seule (+0,2302 de NDCG@5, 10 CV gagnés sur 12) et
plus modestement devant TF-IDF (+0,0933, 7 sur 12), et la conclusion résiste au
changement de jeu de poids. L'extraction dépasse le seuil fixé à l'avance, et l'écart
entre ses deux lectures chiffre ce qui revient au **dictionnaire** plutôt qu'à
l'extracteur. Le classement reste explicable : chaque rang se justifie compétence par
compétence, preuve à l'appui.

Il faut dire aussi ce que ce travail ne montre pas. Douze CV, tous synthétiques, un
seul domaine : les écarts sont des indications. Deux composants se sont révélés
défaillants pour des raisons mesurées — la troncature à 128 tokens, la segmentation
des projets — et retirer `S_global` *améliore* le classement. Enfin, trois familles
d'hyperparamètres ont été réglées sur le même petit ensemble de développement ; c'est
précisément pourquoi le test n'a été ouvert qu'une fois, après le gel.

**Perspectives, par ordre d'intérêt.** (1) *Lever la troncature* : découper les textes
en fenêtres puis moyenner, ou passer à un modèle à contexte long — c'est la cause la
plus fréquente des erreurs observées. (2) *Encoder les compétences avec leur
contexte* (« AWS (cloud) ») : les libellés très courts se rapprochent de n'importe
quoi, et c'est ce qui a imposé un τ si élevé. (3) *Pondérer les compétences selon leur
centralité dans l'offre*, ce qui corrigerait les deux faces du biais constaté. (4)
*Évaluer sur de vrais CV*, avec consentement écrit, pour mesurer l'écart que les CV
générés masquent. (5) Étendre l'évaluation aux alternances et aux emplois, puis
mener une étude utilisateur des explications.

**Maintenance.** Le dictionnaire de compétences est la pièce qui vieillit le plus
vite : il est versionné, son empreinte est vérifiée au chargement, et toute
modification impose de refaire le réglage puis une nouvelle évaluation sur un test
intouché. Le journal des décisions (D-001 à D-052) conserve la raison de chaque choix,
ce qui permet de reprendre le projet sans redécouvrir les impasses.

---

## 8. Références

> **À COMPLÉTER APRÈS VÉRIFICATION.** Aucune référence n'est écrite ici sans avoir
> été ouverte et contrôlée — titre, auteurs, année, éditeur. Les entrées ci-dessous
> sont les sources **réellement utilisées par le projet** ; il reste à en relever la
> référence exacte avant le rendu. Une référence inventée a l'air vraie : mieux vaut
> huit entrées justes que vingt-cinq douteuses.

<!-- Source : dépendances réellement utilisées, relevées dans ai-engine/requirements.txt et config/frozen.yaml. Aucune référence bibliographique n'est rédigée tant qu'elle n'a pas été vérifiée. -->

| # | Source utilisée | Où elle sert | À relever |
|---|---|---|---|
| 1 | Modèle `paraphrase-multilingual-MiniLM-L12-v2` (sentence-transformers) | tous les embeddings | fiche du modèle, auteurs, révision |
| 2 | Bibliothèque `sentence-transformers` | encodage | publication de référence, version |
| 3 | `scikit-learn`, fonction `ndcg_score` | contrôle de l'implémentation du NDCG@5 | version, documentation |
| 4 | Coefficient kappa de Cohen pondéré | accord entre annotatrices | article d'origine |
| 5 | Classification ESCO des compétences | identifiants canoniques du dictionnaire | version, éditeur |
| 6 | `pdfplumber` | extraction du texte des PDF | version |
| 7 | Mesure NDCG en recherche d'information | définition de la métrique | article d'origine |
| 8 | Loi organique tunisienne n° 2004-63 | cadre de protection des données personnelles | référence officielle |

---

*Les chiffres de ce compte rendu proviennent de `evaluation/results/`. Chaque tableau
porte en commentaire, dans le fichier source, le nom du fichier d'où viennent ses
valeurs. L'exécution sur le test a eu lieu une seule fois, le 2026-12-05, avec la
configuration `frozen-v1`.*

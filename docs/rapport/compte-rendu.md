## Résumé

MatchMyCV classe des opportunités professionnelles pour un CV donné en combinant trois
signaux — correspondance de compétences normalisées, similarité de projets et
similarité globale — et justifie chaque rang compétence par compétence. J'ai réglé
l'approche hybride sur 10 CV de développement, dont 7 annotés, je l'ai gelée, puis je
ne l'ai évaluée **qu'une seule fois**, sur 12 CV de test et 30 offres de stage réelles.
Elle obtient un **NDCG@5 moyen de 0,8417**, contre 0,7484 pour une baseline lexicale
TF-IDF et 0,6115 pour une similarité d'embeddings seule. Le F1 d'extraction atteint
**0,9363**, au-dessus du seuil de 0,80 fixé avant de mesurer. Avec 12 CV, ces écarts
sont des **indications**, non des démonstrations : l'analyse d'erreurs en nomme les
causes mesurées, y compris les deux qui desservent ma propre méthode.

---

## 1. Introduction et objectifs

Un candidat qui cherche un stage lit des dizaines d'offres sans savoir lesquelles
correspondent vraiment à son profil. Deux familles d'outils existent, et aucune ne m'a
paru suffisante seule. Le **matching lexical** compare des mots : il manque
« Postgres » quand l'offre écrit « PostgreSQL ». Le **matching par embeddings**
rapproche des textes entiers : il rattrape les reformulations, mais rapproche aussi des
concepts éloignés, et surtout il n'explique pas ses décisions.

Ce dernier point a orienté tout le projet : un score seul ne sert à rien à qui le lit, il
faut pouvoir lui dire *pourquoi*. J'ai donc posé comme contrainte que chaque rang soit
justifiable compétence par compétence, preuve à l'appui, et que le système n'affiche
jamais ce qu'il ne mesure pas.

**Problématique.** Comment combiner la normalisation des compétences, le matching exact
et la similarité sémantique afin d'améliorer le classement des opportunités, tout en
fournissant des explications compréhensibles ?

Le cœur du travail est **un moteur de matching hybride explicable et son évaluation
expérimentale** ; l'application web est un démonstrateur. L'évaluation est
volontairement étroite — les stages en informatique — là où le produit accepte tout
type d'offre.

<!-- Source : docs/cahier-des-charges/ ; hypothèses figées avant toute exécution. -->

| Id | Question de recherche | Hypothèse testée | Mesure |
|---|---|---|---|
| QR1 | L'hybride classe-t-il mieux qu'un matching par mots-clés et qu'une similarité d'embeddings seule ? | **H1** hybride > B1 ; **H2** hybride ≥ B2 | NDCG@5, P@5, R@5 |
| QR2 | Quelle est la contribution de chaque composant ? | **H3** retirer la normalisation dégrade le NDCG@5 | Ablation |
| QR3 | Quelle part des erreurs vient de l'extraction plutôt que du moteur ? | **H4** F1 d'extraction ≥ 0,80 | P, R, F1 ; analyse d'erreurs |

Ces hypothèses ont été écrites avant toute mesure : elles sont **testées, pas
présumées**.

---

## 2. Approche et architecture

### 2.1 Le pipeline

Le traitement est **déterministe** : à entrée et configuration identiques, le résultat est
identique. Aucun modèle de langage n'intervient dans un score — un score que je ne peux
pas recalculer à l'identique n'est pas un résultat.

Le CV est lu par `pdfplumber`, normalisé en NFKC, segmenté, puis réduit à des compétences,
des projets et une formation ; l'offre suit le même chemin, ses compétences marquées
*required* ou *preferred*.

Les compétences sont reconnues par un dictionnaire de **231 entrées** que j'ai écrit à la
main, chacune avec son identifiant canonique et ses alias ; la correspondance la plus
longue est prioritaire et les frontières de mots sont strictes. Le cas difficile n'est
pas `Java` / `JavaScript` mais `C`, `C#` et `C++` : `#` et `+`
n'étant pas des caractères de mot, une frontière naïve reconnaît le `C` de `C#`, et deux
protections ont été nécessaires. Chaque compétence trouvée porte sa **preuve** : la
section, l'extrait et le terme d'origine.

### 2.2 La cascade de décision

Chaque compétence demandée par l'offre reçoit une étiquette, de la plus sûre à la moins
sûre. Sous le seuil τ, la compétence est absente : une similarité basse ne vaut pas un
demi-point.

<!-- Source : config/frozen.yaml ; τ = 0,85 et la cascade des quatre étiquettes. -->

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

`S_skills` est la proportion pondérée de compétences couvertes (poids 2 si requise, 1 si
souhaitée) ; `S_projects` la moyenne calibrée des deux projets les plus proches de
l'offre ; `S_education` le croisement du domaine de formation et du domaine de l'offre
(1 / 0,5 / 0) ; `S_global` la comparaison des deux embeddings. Les cosinus sont ramenés
sur [0, 1] par une calibration linéaire bornée aux centiles 5 et 95 mesurés **sur le
développement uniquement**.

### 2.4 L'explicabilité

Le résultat affiché n'est pas un nombre seul : il porte les quatre sous-scores et, pour
chaque compétence de l'offre, son étiquette, son poids et **la preuve tirée du CV**,
écrite en clair sous la compétence — et non derrière un survol : une preuve qu'il faut
découvrir est invisible à la lecture. Un niveau de maîtrise n'est jamais affiché : le système ne le mesure pas.
La compatibilité reste enfin distincte de l'éligibilité — les conditions détectées dans une
offre ne modifient jamais le score.

### 2.5 L'architecture

L'interface React appelle Spring Boot en REST ; Spring Boot persiste en JPA dans
PostgreSQL 16 + pgvector et appelle en HTTP un service FastAPI sans état, qui enveloppe le
moteur ; les scripts d'évaluation, eux, **importent ce même moteur directement**.

Le point important est ce dernier chemin : **le même
package Python sert l'application et les scripts d'évaluation**. Aucune formule
n'est recopiée, donc l'écran ne peut pas afficher un score que le rapport ne produirait
pas — et un test le vérifie au lieu que je le promette : pour une même paire, l'écart
entre le score de l'API et celui du script d'évaluation est **exactement nul**.

---

## 3. Protocole expérimental

### 3.1 L'ordre des opérations

L'ordre suivant est contraignant, et je l'ai suivi sans exception : **données → annotation
→ développement → réglage → `frozen.yaml` → gel du code → test, une seule fois**.

Figer le découpage développement / test **avant toute annotation** — le 2026-11-30 — est
la décision la plus contraignante du projet et celle que je referais sans hésiter : elle
interdit de choisir après coup l'ensemble qui arrange le résultat. Aucun CV de test n'a
servi à enrichir le dictionnaire, à régler τ, les poids ou la calibration. La
configuration retenue est versionnée sous le nom `frozen-v1`, et le moteur **refuse de
démarrer** si un fichier de données figé a changé, son empreinte SHA-256 étant
recalculée au chargement.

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
douze vrais CV anonymisés ; j'y ai renoncé faute de pouvoir obtenir des consentements
écrits dans le délai. C'est le renoncement le plus coûteux du travail, et je préfère
l'écrire que le diluer : des CV générés sont plus réguliers que de vrais CV, donc mes
résultats sont probablement meilleurs qu'en situation réelle (§5.3). Le statut
synthétique est déclaré partout, parce que le présenter autrement serait une
falsification. Seule atténuation : le générateur des CV de test diffère de celui du
développement et n'a eu accès ni aux offres ni au dictionnaire.

### 3.3 Les métriques et les méthodes comparées

Une offre est **pertinente** si sa note est ≥ 3. P@5 et R@5 portent sur les 10 CV de
test qui ont au moins une offre pertinente ; NDCG@5 porte sur les 12, leurs notes
n'étant pas toutes nulles. Les notes 0 à 4 servent de gains linéaires, comme dans
`ndcg_score` de scikit-learn, auquel un test compare mon implémentation.

<!-- Source : evaluation/baselines/ ; code des deux baselines. -->

Je compare trois méthodes : **B1**, lexicale, cosinus TF-IDF (unigrammes et bigrammes)
entre les deux textes, sans dictionnaire ; **B2**, sémantique, cosinus entre les deux
embeddings, c'est-à-dire `S_global` seul ; et l'**hybride**, `S_match` avec la
configuration gelée.

### 3.4 Le réglage

Trois familles d'hyperparamètres ont été réglées sur le développement : les quatre
bornes de calibration, le seuil τ, puis les poids. Le balayage de τ a retenu 0,55, mais
la vérification manuelle des rapprochements `SEMANTIC` y a trouvé des rapprochements
**sans lien de sens** (`aws` ← `uml`, `mlops` ← `r-lang`). Une règle écrite **avant** la
mesure imposait de prendre le plus petit τ qui les élimine tous : **τ = 0,85**, au prix
annoncé de −0,052 de NDCG@5 sur le développement.

C'est le moment où j'ai le plus hésité. Appliquer la règle revenait à dégrader
volontairement ma propre métrique, et la contourner aurait été facile : il suffisait de
juger un peu moins sévèrement. J'ai relu les **101** rapprochements un à un, et non la
vingtaine demandée — 36 acceptables, 65 faux. La règle a été appliquée : une règle qu'on
ne suit que lorsque son résultat plaît n'en est plus une.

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
| Avance moyenne de l'hybride | — | +0,0933 | +0,2302 |
| CV où l'hybride gagne / égale / perd | — | 7 / 0 / 5 | 10 / 0 / 2 |
| Wilcoxon apparié (*indicatif*) | — | p = 0,2661 | p = 0,0093 |

**H2 est nettement soutenue** : l'hybride dépasse B2 de 0,2302 et gagne sur 10 CV sur 12,
alors que H2 ne demandait qu'une égalité. **H1 est soutenue, mais faiblement**, et je ne
veux pas que la moyenne le masque : l'écart de +0,0933 est porté par deux CV où B1
s'effondre (`CVT-02` 0,4120 → 1,0000 ; `CVT-05` 0,4073 → 0,8620), et B1 bat l'hybride sur
cinq CV — une indication, pas une démonstration.

Une **analyse de sensibilité préenregistrée** complète ces chiffres : deux autres jeux de
poids, décidés avant d'avoir vu un chiffre du test et ne servant **jamais** à choisir,
dépassent eux aussi les deux baselines (A : 0,8564 ; B, gelé : 0,8417 ; C : 0,8585) —
**A et C font donc légèrement mieux que la configuration que j'ai gelée**. Je le
rapporte tel quel : le résultat publié ne change pas, et la conclusion de QR1 en devient
**robuste au choix des poids**.

### 4.2 QR2 — ablation

<!-- Source : evaluation/results/evaluation_test.json, section "ablation". Le poids retiré est redistribué proportionnellement. -->

| Variante | NDCG@5 moyen | P@5 | R@5 | Écart |
|---|---|---|---|---|
| Hybride complet | 0,8417 | 0,40 | 0,7333 | — |
| − normalization | 0,8385 | 0,40 | 0,7333 | −0,0032 |
| − `S_global` | **0,8504** | **0,44** | **0,80** | +0,0087 |
| − `S_projects` | 0,8408 | 0,40 | 0,7333 | −0,0009 |

**H3 va dans le bon sens, mais l'écart n'est pas séparable du bruit** : retirer la
normalisation coûte 0,0032, et sept CV sur douze ne bougent pas. Ce résultat était
annoncé — au développement, la même ablation faisait *mieux* que le moteur complet, et
la vérification offre par offre m'avait montré que tout l'écart venait d'un seul CV.
L'ablation ne mesure que le classement : la normalisation reste indispensable au F1
d'extraction et aux preuves affichées.

**Retirer `S_global` améliore le classement**, au développement comme au test, ainsi que
P@5 et R@5 : c'est le résultat que j'aurais le moins aimé lire, et il est ici au même
titre que les autres (cause en §5.2). Le moteur **n'a pas été modifié** pour autant :
corriger après avoir vu le test aurait invalidé le protocole. `S_projects` est neutre (−0,0009) : sa segmentation se dégrade sur le
test.

### 4.3 QR3 et H4 — extraction des compétences

J'ai fixé deux lectures **avant** l'exécution, pour ne pas choisir la plus flatteuse
après coup : la première mesure ce que l'extracteur trouve de ce que le dictionnaire sait
exprimer, la seconde compte en plus, comme manqués, les termes relevés à la lecture mais
inconnus du dictionnaire.

<!-- Source : evaluation/results/evaluation_test.json, section "extraction". -->

| | Précision | Rappel | F1 | TP / FP / FN |
|---|---|---|---|---|
| 12 CV de test — extraction | 0,8803 | **1,0000** | **0,9363** | 125 / 17 / 0 |
| 12 CV de test — bout en bout | 0,8803 | 0,6158 | 0,7246 | 125 / 17 / 78 |
| 30 offres du corpus | 0,9220 | 0,9855 | 0,9527 | 272 / 23 / 4 |

**H4 est atteinte** : 0,9363 ≥ 0,80, seuil fixé à l'avance. **La réponse à QR3 est
l'écart entre les deux lectures, soit 0,2117.** Le rappel est parfait sur ce que le
dictionnaire exprime — **zéro faux négatif sur 125** — donc les pertes ne viennent pas de
l'extracteur mais des **78 termes que le dictionnaire ignore** : la part imputable aux
données plutôt qu'au moteur est chiffrée, non supposée. Cas extrême : `CVT-11` porte 15
termes hors dictionnaire pour 7 compétences extraites.

---

## 5. Analyse d'erreurs et limites

### 5.1 Les causes, comptées

J'ai repris offre par offre les trois CV les moins bien classés et attribué une cause à
chaque offre mal placée. Compter les erreurs oblige à les nommer, y compris quand elles
désignent une pièce qu'on a soi-même conçue.

<!-- Source : evaluation/results/error_analysis.md §4, 15 offres mal placées examinées. -->

| Cause | Occurrences | Commentaire |
|---|---|---|
| `S_global` trompeur | 6 | troncature à 128 tokens ; explique les trois pires anomalies |
| `S_projects` dégradé | 5 | segmentation des projets ; sous-score inerte ou saturé |
| Pondération | 3 | la formule ignore la centralité d'une compétence |
| Terme absent du dictionnaire | 2 | massif sur `CVT-11` |
| `S_education` | 0 | aucune erreur imputable |
| Annotation discutable | **0** | les notes examinées suivent le guide |

Qu'aucune annotation ne soit en cause est le point qui m'a le plus soulagée : c'est la
partie la plus longue et la moins automatisable du travail, et elle tient.

### 5.2 Les deux constats majeurs

**`S_global` ne compare que les 128 premiers tokens.** Le modèle d'embeddings a une
longueur maximale de 128 tokens et tronque **en silence**. Mesuré : seuls 25 à 31 % d'un
CV de test sont encodés, et **les 30 offres sur 30** sont tronquées (médiane 354 tokens).
`S_global` compare donc deux en-têtes, pas deux textes — d'où des anomalies comme
`S_global` = 0,997 sur une paire portant six compétences `MISSING`. Le code applique
exactement ce que ma spécification demandait : **c'est la spécification qui était
naïve**. La limite affecte aussi
B2, qui *est* `S_global` seul : la comparaison reste valide, les deux subissant la même
contrainte, mais B2 n'est pas « la similarité d'embeddings » en général.

**La segmentation des projets se dégrade hors du développement.** Les 7 CV de
développement annotés ont exactement deux projets chacun et aucun avertissement ; au
test, 4 CV sur 12 en ont **zéro**, un en a **19**, et le moteur signale lui-même 6 CV sur
12 comme non fiables. `S_projects` y est soit plat à 0, soit saturé — jusqu'à 63 % des
paires exactement à 1 — d'où la neutralité de son ablation. Ce qui marche sur sept
documents réguliers ne dit presque rien de ce qui marchera sur douze documents qu'on n'a
pas écrits.

### 5.3 Limites principales

<!-- Source : docs/decisions.md et evaluation/results/ ; chaque limite renvoie à la mesure ou à la décision qui l'établit. -->

| Limite | Portée |
|---|---|
| **Tous les CV sont synthétiques** | F1 et NDCG probablement meilleurs que sur de vrais CV |
| **12 CV, 30 offres, un seul domaine** | écarts indicatifs, non généralisables |
| **Annotation par deux étudiantes, non recruteuses** | τ, bornes et poids réglés sur les mêmes 7 CV |
| **τ = 0,85 désactive presque `SEMANTIC`** | 5 rapprochements seulement ; prix mesuré de la prudence |
| **6,5 % de paires pertinentes ; NDCG@5 peu discriminant** | P@5 plafonne à 0,8 ; les huit valeurs de τ tiennent dans 0,05 |
| **`S_skills` est une proportion** | une offre qui nomme moins de compétences est plus facile à bien scorer |
| **Alternatives non regroupées** | « Flutter ou React Native » compte double : sous-estimation assumée |
| **Un seul modèle d'embeddings** | la comparaison annoncée n'a pas eu lieu, pour ne pas ajouter un réglage |

L'erreur dont je me souviendrai n'a été trouvée par aucun test. En déposant un vrai CV
dans l'application, j'ai lu « Similarité globale **100 %** » sans savoir l'expliquer à
voix haute. Le nombre était juste — la calibration plafonne les similarités au-delà du
95ᵉ centile — mais en cherchant comment le formuler j'ai trouvé pire : l'écran annonçait
« votre CV entier comparé à l'offre entière », phrase que la mesure de troncature
démentait depuis plusieurs jours. Mon rapport portait déjà la limite ; **mon interface
affirmait le contraire, et rien ne tombait** — seul un test l'en empêche désormais.

---

## 6. Réalisation

L'application est un démonstrateur local, lancé par `docker compose up` depuis un clone
propre. Comme elle sera exécutée sans moi, j'ai vérifié ce parcours en conditions réelles :
clone neuf, copie du fichier d'environnement, une seule commande.

<!-- Source : dépôt du projet ; comptes de tests relevés le 2026-12-21. -->

| Couche | Technologie | Rôle |
|---|---|---|
| Interface | React 19, TypeScript, Vite, Tailwind | affichage seul, aucun calcul de score |
| API | Spring Boot 3.5, Java 21, JPA, Flyway | validation, persistance, orchestration ; seul propriétaire des données |
| Moteur | FastAPI, sentence-transformers | sans état ; expose le moteur gelé |
| Base | PostgreSQL 16 + pgvector | 10 tables, migrations versionnées |

L'interface compte un accueil, sept écrans — dépôt du CV, classement, détail d'une offre
avec ses preuves, offre collée, catalogue, publication, connexion d'entreprise — et une
vue « Mon CV » qui montre ce que l'extraction a compris. Le parcours candidat ne demande
**aucun compte** ; publier une offre en exige un, et j'en dis la portée exacte : le compte
établit la **propriété** d'une offre — qui l'a publiée, donc qui peut en répondre — et
**non l'identité d'une société**, qu'aucune vérification n'atteste. Mots de passe hachés
par BCrypt, cookie de session `HttpOnly` et `SameSite=Strict`, identifiant de session
changé à la connexion, et même message pour une adresse inconnue que pour un mot de passe
faux.

Deux autres propriétés sont vérifiées par des tests plutôt que promises : une même offre
analysée seule ou dans le classement donne le **même score** ; aucune des 30 offres du corpus ne peut entrer dans
l'application, le cloisonnement étant un refus côté serveur et non un filtre d'affichage.

La suite compte **542 tests Python**, **159 tests Java** et **207 tests front end**, pour
une couverture de 97 % du moteur. Plusieurs garde-fous n'ont pas été prévus : je les ai
écrits après avoir vu un défaut passer inaperçu. Le plus instructif concerne une image
Docker périmée — un test échouait en accusant une compétence alors que le conteneur
tournait sur une version ancienne du code, et j'ai cherché la cause dans la jointure puis
dans les données, toutes deux justes. L'image déclare désormais son empreinte : un test
n'a de valeur que si, lorsqu'il échoue, il nomme la bonne cause.

**Déclaration d'usage de l'intelligence artificielle.** J'ai utilisé un assistant de
programmation (Claude) pour écrire une partie du code et pour la rédaction de ce document,
sous ma direction et ma relecture. Ce qui fonde les résultats ne pouvait pas l'être : les
570 paires annotées à la main avec une seconde annotatrice, les 101 verdicts sémantiques qui
ont fixé τ contre ma propre métrique, la collecte et la transcription des 30 offres avec
leurs 276 compétences de référence, et chacune des décisions consignées dans
`docs/decisions.md`. Tous les chiffres proviennent de `evaluation/results/` et sont
reproductibles depuis un clone propre.

---

## 7. Conclusion et perspectives

L'approche hybride classe mieux que les deux baselines sur ce corpus, nettement devant la
similarité d'embeddings seule (+0,2302 de NDCG@5, 10 CV gagnés sur 12) et plus modestement
devant TF-IDF (+0,0933, 7 sur 12) ; la conclusion résiste au changement de jeu de poids.
L'extraction dépasse le seuil fixé à l'avance, et l'écart entre ses deux lectures chiffre
ce qui revient au **dictionnaire** plutôt qu'à l'extracteur.

Il faut dire aussi ce que ce travail ne montre pas. Douze CV, tous synthétiques, un seul
domaine : les écarts sont des indications. Deux composants se sont révélés défaillants
pour des raisons mesurées — troncature à 128 tokens, segmentation des projets — et
retirer `S_global` *améliore* le classement. Trois familles d'hyperparamètres ont enfin
été réglées sur le même petit ensemble ; c'est pourquoi je n'ai ouvert le test qu'une
fois, après le gel.

Ce que j'en retire dépasse le résultat chiffré. Écrire une règle avant de mesurer est
inconfortable, et c'est exactement ce qui lui donne sa valeur : elle oblige, une fois sur
deux, à conclure contre soi. Et un chiffre rendu par un outil n'est pas une mesure tant
qu'on ne l'a pas recoupé — les quelques fois où je m'en suis dispensée, je me suis
trompée.

**Perspectives, par ordre d'intérêt.** (1) *Lever la troncature* : fenêtres glissantes
puis moyenne, ou modèle à contexte long — cause la plus fréquente des erreurs observées.
(2) *Encoder les compétences avec leur contexte* (« AWS (cloud) ») : les libellés très
courts se rapprochent de n'importe quoi, et c'est ce qui a imposé un τ si élevé.
(3) *Pondérer les compétences selon leur centralité dans l'offre*. (4) *Évaluer sur de
vrais CV*, avec consentement écrit. (5) Étendre l'évaluation aux alternances et aux
emplois, puis à une étude utilisateur des explications.

**Maintenance.** Le dictionnaire est la pièce qui vieillit le plus vite : il est versionné,
son empreinte est vérifiée au chargement, et toute modification impose de refaire le
réglage puis une évaluation sur un test intouché. Le journal des décisions (D-001 à
D-052) conserve la raison de chaque choix, y compris ceux que j'ai regrettés.

---

## 8. Références

> **À compléter.** Aucune référence n'est écrite sans avoir été ouverte et contrôlée :
> voici les sources **réellement utilisées**, dont la référence exacte reste à relever.

<!-- Source : dépendances réellement utilisées, relevées dans ai-engine/requirements.txt et config/frozen.yaml. Aucune référence bibliographique n'est rédigée tant qu'elle n'a pas été vérifiée. -->

(1) le modèle `paraphrase-multilingual-MiniLM-L12-v2` ; (2) `sentence-transformers` ;
(3) `scikit-learn` et `ndcg_score`, qui contrôle mon implémentation ; (4) le kappa de
Cohen pondéré, pour l'accord entre annotatrices ; (5) **ESCO**, d'où viennent les
identifiants canoniques ; (6) `pdfplumber` **0.11.11** ; (7) la définition du NDCG en
recherche d'information ; (8) la loi organique tunisienne n° 2004-63.

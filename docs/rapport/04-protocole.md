# Chapitre 4 — Protocole expérimental

> **Règle de lecture.** Chaque tableau de ce chapitre porte, juste au-dessus, un
> commentaire HTML qui nomme le fichier d'où viennent ses valeurs. Aucun chiffre
> n'est écrit de mémoire, et aucun n'est arrondi autrement que ne le fait le
> fichier source.

Ce chapitre décrit **comment** MatchMyCV est évalué : les données, l'annotation
humaine, les métriques, les méthodes comparées, la procédure de réglage et les
garde-fous qui séparent le développement du test. Les résultats eux-mêmes sont au
chapitre 5, et les réserves qu'ils appellent au chapitre 7.

Le protocole a été fixé **avant** de voir le moindre résultat de test. C'est son
unique raison d'être : sur un corpus de cette taille, un choix fait après coup —
une métrique ajoutée, un seuil déplacé, un CV écarté — suffirait à produire la
conclusion qu'on espère.

---

## 4.1 L'ordre des opérations, et pourquoi il est contraignant

Le protocole impose un ordre, suivi sans exception :

```text
DONNÉES → ANNOTATION → DÉVELOPPEMENT → RÉGLAGE → frozen.yaml → GEL DU CODE → TEST
```

Chaque flèche est irréversible. L'annotation s'achève **avant** que le moteur
hybride ne soit conçu, pour qu'aucune note ne puisse être influencée par un score.
Le réglage ne voit **que** les CV de développement. La configuration est figée dans
un fichier versionné, le code du moteur est gelé à un tag Git, et l'évaluation sur
le test est exécutée **une seule fois**.

Ce que cet ordre interdit, nommément :

- transmettre les compétences de référence d'une offre au moteur — il ne lit que
  le titre et la description ;
- regarder un résultat de test avant le gel ;
- enrichir le dictionnaire de compétences à partir d'un CV de test ;
- régler le seuil sémantique, les poids ou la calibration sur le test ;
- modifier le moteur après avoir vu le test.

La dernière interdiction a une exception, écrite **avant** l'exécution du test et
décrite en 4.8 : un **bug avéré**, c'est-à-dire un écart démontrable entre ce que
la spécification décrit et ce que le code fait.

---

## 4.2 Les données

### 4.2.1 Le corpus d'offres

Le corpus scientifique compte **30 offres de stage réelles** en informatique,
destinées aux étudiants, collectées manuellement en novembre 2026. Les offres sont
stockées une par fichier JSON, validées par un schéma qui **refuse** toute offre
qui ne soit pas simultanément d'origine « corpus » et de type « stage ».

La collecte suit six critères d'inclusion écrits avant de commencer, dont un
plafond d'offres par entreprise et un contrôle d'unicité qui écarte les
quasi-doublons. Le journal de collecte indique **26 offres retenues sur 44
examinées** lors des deux premières sessions ; il est tenu dans
`dataset/README.md`, avec les motifs de rejet.

Une description d'offre est recopiée **telle quelle**, à l'exception des éléments
de la page web qui ne font pas partie de l'annonce : nombre de candidats, date de
publication relative, liens, boutons, salaire. L'adresse de la source n'est
conservée que pour la traçabilité : **l'application ne visite jamais cette
adresse**, et aucune colonne d'URL n'existe en base de données.

Un second ensemble d'offres existe dans le dépôt — le **catalogue de
démonstration**, qui alimente l'application. Il n'entre **jamais** dans
l'évaluation. Le cloisonnement n'est pas un filtre d'affichage mais un **refus**
côté serveur, vérifié par cinq tests dédiés : charger une offre du corpus dans
l'application fait échouer le chargement, et une offre du corpus demandée par son
identifiant rend une erreur indistinguable de celle d'une offre inexistante.

### 4.2.2 Les CV

**Les 22 CV du projet sont synthétiques, développement et test.** C'est une
décision assumée et non un état de fait qu'on découvrirait à la lecture : le plan
initial prévoyait 12 vrais CV anonymisés, et il a été abandonné parce que la
collecte exigeait un consentement écrit et un formulaire validé, incompatibles
avec le calendrier. Le statut synthétique est **déclaré partout** — dans le
découpage, dans les métadonnées, dans le journal des décisions, et ici. Le
présenter autrement serait une falsification de données.

Deux précautions atténuent — sans l'annuler — l'effet de ce choix :

1. **Les générateurs sont distincts.** Les CV de développement et les CV de test
   n'ont pas été produits par le même modèle, et le générateur du test n'a eu accès
   **ni aux offres ni au dictionnaire de compétences**. Le moteur ne peut donc pas
   avoir été réglé sur un style d'écriture qu'il retrouverait au test.
2. **Des pièges volontaires.** Écritures variées d'une même compétence,
   compétences citées uniquement dans la description d'un projet, intitulés de
   sections inhabituels, et mises en page sur deux colonnes.

Le préfixe `CVT`, et non `CV`, signale ce statut dès le nom du fichier. Ces CV ne
contenant aucune donnée personnelle, ils sont **versionnés** : l'évaluation est
reproductible depuis un clone propre, ce qui aurait été impossible avec de vrais
CV. La conséquence attendue sur les résultats est écrite au chapitre 7.

### 4.2.3 Le découpage développement / test

Le découpage est figé le 30 novembre 2026, dans un fichier versionné, **avant toute
extraction et toute annotation**, et il n'a pas changé depuis.

<!-- Source : dataset/metadata/split.json -->

| Ensemble | CV | Effectif | Rôle |
|---|---|---|---|
| Développement | `SYN-01` … `SYN-10` | 10 | construction du pipeline, réglage |
| Test | `CVT-01` … `CVT-12` | 12 | une seule exécution, après le gel |

Trois CV de développement (`SYN-05`, `SYN-06`, `SYN-10`) ne sont **pas annotés**,
à la suite d'une réduction de périmètre décidée en cours de projet. Ils restent
utilisés pour le développement et les contrôles de robustesse, mais n'entrent dans
aucune moyenne.

### 4.2.4 Les vérités terrain, et leur cloisonnement

Trois vérités terrain distinctes, écrites **à la main** et **avant** toute
exécution de l'extracteur :

<!-- Sources : dataset/jobs/JOB-*.json (champ gold_skills, comptage des listes
     required et preferred) ; evaluation/gold/cv_skills_gold.json ;
     evaluation/annotations/relevance.csv -->

| Vérité terrain | Où | Effectif | Sert à |
|---|---|---|---|
| Compétences attendues des offres | dans chaque fichier d'offre | **276** (267 requises, 9 souhaitées) sur 30 offres | F1 d'extraction côté offres |
| Compétences attendues des CV de test | `evaluation/gold/cv_skills_gold.json` | 12 CV | F1 d'extraction, QR3 |
| Pertinence CV × offre | `evaluation/annotations/relevance.csv` | **570 paires**, 19 CV | P@5, R@5, NDCG@5 |

Les compétences attendues des CV sont stockées **à part** de celles des offres,
pour qu'on ne puisse pas les confondre. Et surtout : **aucune de ces listes n'est
transmise au moteur.** Le moteur lit le titre et la description d'une offre, le
texte d'un CV, et rien d'autre.

Le déséquilibre de la colonne « effectif » mérite d'être noté : **9 marqueurs
« souhaité » seulement sur 276 compétences attendues**. Le paramètre qui pondère
une compétence requise deux fois plus qu'une compétence souhaitée est donc presque
inerte sur ce corpus, et la règle qui tranche les compétences portant les deux
marqueurs ne s'applique qu'à un cas documenté. C'est une limite, reprise au
chapitre 7.

---

## 4.3 L'annotation humaine

### 4.3.1 La question posée et l'échelle

L'annotatrice répond à une question unique, volontairement étroite :

> *Quel niveau de pertinence est justifié par les informations **explicitement
> présentes** dans ce CV, au regard des exigences de cette offre ?*

<!-- Source : docs/annotation/ (guide v1.1), repris dans la spécification du projet §19.1 -->

| Note | Repère |
|---|---|
| 0 | Domaine différent, aucune exigence principale présente |
| 1 | Quelques éléments transférables, exigences principales absentes |
| 2 | Partie importante présente, plusieurs exigences essentielles absentes |
| 3 | Majorité des exigences importantes, plus un projet ou une formation pertinente |
| 4 | Exigences principales couvertes, plus des projets ou un contexte directement liés |

### 4.3.2 Les règles, et ce qu'elles écartent

Six règles encadrent la notation. Les trois premières portent sur ce qu'on n'a pas
le droit de déduire, les trois suivantes sur ce qu'il faut ignorer :

- **ne jamais déduire une compétence absente** — maîtriser Docker n'implique pas
  Kubernetes ;
- **proche n'est pas présent** — Angular n'est pas React ;
- **requis avant souhaité** ;
- **ignorer** la localisation, la durée, la rémunération, les qualités
  personnelles et la langue de rédaction du CV ;
- **ne pas pénaliser l'absence d'expérience professionnelle** — le corpus est
  constitué d'offres de stage ;
- **les conditions d'éligibilité** (niveau de diplôme, années d'expérience,
  séniorité, niveau de langue) **ne modifient pas la note**.

En cas d'hésitation entre deux notes, la **plus basse** est retenue, avec un
commentaire. Les annotatrices n'ont vu **aucun score produit par MatchMyCV**, ni
aucune vérité terrain des offres.

La règle « proche n'est pas présent » s'adresse aux annotatrices, **pas au
moteur** : c'est précisément ce qu'une correspondance sémantique doit savoir
capturer. La distinction a son importance au moment du réglage (4.7).

### 4.3.3 Le protocole en trois temps

1. **Calibration.** 20 paires de développement notées **ensemble** par les deux
   annotatrices, pour fixer la lecture de l'échelle. Ces 20 paires sont **exclues
   de la mesure d'accord** : les inclure gonflerait artificiellement le kappa.
2. **Double annotation.** 100 paires supplémentaires, tirées au hasard dans les
   deux ensembles, notées **indépendamment** et conservées dans deux fichiers
   séparés. Les notes brutes ne sont jamais écrasées.
3. **Résolution.** Écart nul : la note. Écart de 1 : la moyenne. Écart de 2 ou
   plus : discussion jusqu'au consensus.

<!-- Source : evaluation/annotations/relevance.csv, colonne « source » -->

| Provenance de la note | Paires |
|---|---|
| Calibration, notée ensemble | 20 |
| Double annotation, les deux notes identiques | 81 |
| Double annotation, moyenne après un écart de 1 | 19 |
| Annotation simple | 450 |
| **Total** | **570** |

### 4.3.4 L'accord inter-annotatrices

L'accord est mesuré par le **kappa de Cohen pondéré quadratiquement**, calculé sur
les 100 paires doublement annotées, calibration exclue. Le seuil d'alerte était
fixé d'avance à 0,60 : en dessous, le guide d'annotation devait être revu.

<!-- Source : evaluation/results/kappa.json -->

| Pondération | κ |
|---|---|
| Quadratique | **0,8613** |
| Linéaire | 0,7800 |
| Non pondérée | 0,7070 |

<!-- Source : evaluation/results/kappa.json, champ « ecarts » -->

| Écart entre les deux notes | Paires |
|---|---|
| 0 | 81 |
| 1 | 19 |
| ≥ 2 | 0 |

**Aucun écart de 2 ou plus n'a été observé**, ce qui explique la distance entre les
trois pondérations : le kappa non pondéré traite un désaccord de 1 comme un
désaccord total, alors que les 19 cas concernés sont des hésitations entre deux
notes voisines. La pondération quadratique est celle qui correspond à une échelle
ordinale, et c'est elle qui est rapportée ; les deux autres sont données pour ne
pas choisir la plus flatteuse en silence.

### 4.3.5 Les contrôles automatiques

Quatre contrôles sont passés sur l'annotation **avant** le réglage, sans qu'aucun
score du moteur n'intervienne. Ils ont levé deux alertes, toutes deux traitées :

<!-- Source : evaluation/results/annotation_checks.json -->

- `CVT-02` et `CVT-08` n'ont **aucune offre pertinente** (aucune note ≥ 3). La
  conséquence sur les métriques est tranchée en 4.4.
- Une contradiction de saisie sur une paire de développement — deux notes
  différentes pour la même paire — a été résolue en retenant la **note la plus
  basse**, conformément à la règle d'hésitation. La paire n'étant pas doublement
  annotée, le kappa n'en dépend pas.

### 4.3.6 La rareté des correspondances pertinentes

<!-- Source : evaluation/annotations/relevance.csv -->

| Grandeur | Valeur |
|---|---|
| Paires annotées | 570 (210 développement, 360 test) |
| CV annotés | 19 |
| Paires de note ≥ 3 | **37**, soit 6,5 % |
| CV portant au moins une offre pertinente | 16 sur 19 |

Cette rareté n'est pas un défaut de l'annotation : elle décrit le corpus. Un CV
d'étudiant correspond rarement à plus de trois ou quatre offres sur trente. Elle a
une conséquence directe et mécanique sur la précision à 5, discutée en 4.4 puis au
chapitre 7.

---

## 4.4 Les métriques

Une offre est dite **pertinente** lorsque sa note est **≥ 3**. Les trois métriques
sont calculées au rang 5 :

```text
P@5    = (offres pertinentes dans le top 5) / 5
R@5    = (offres pertinentes dans le top 5) / (offres pertinentes pour ce CV)
DCG@5  = Σ_{i=1..5} rel_i / log₂(i + 1)
NDCG@5 = DCG@5 / IDCG@5
```

Le NDCG utilise les notes 0 à 4 comme **gains linéaires**, et non exponentiels :
c'est la convention de la fonction `ndcg_score` de scikit-learn, et
l'implémentation du projet lui est comparée par des tests, ainsi qu'à des exemples
calculés à la main.

### 4.4.1 L'unité statistique est le CV, pas la paire

Les 570 paires ne sont **pas indépendantes** : les mêmes 30 offres sont notées pour
chaque CV. Traiter chaque paire comme une observation surestimerait gravement la
taille de l'échantillon. **Toutes les moyennes de ce rapport sont donc des moyennes
sur les CV**, chaque CV comptant pour une observation.

### 4.4.2 Deux prédicats de sélection, et deux effectifs

Un CV n'entre pas dans toutes les moyennes :

- **P@5 et R@5** excluent un CV qui n'a **aucune offre pertinente** : le
  dénominateur de R@5 serait nul, et une précision nulle ne dirait rien du moteur ;
- **NDCG@5** n'exclut un CV que si son IDCG@5 est nul, c'est-à-dire si **toutes**
  ses notes sont nulles.

Les deux prédicats sont écrits dans le code sous la forme de deux fonctions
distinctes, et non recalculés à chaque usage.

<!-- Sources : evaluation/results/annotation_checks.json et
     evaluation/annotations/relevance.csv -->

| Métrique | CV de test retenus | Exclusions |
|---|---|---|
| NDCG@5 | **12** | aucune : les notes ne sont pas toutes nulles |
| P@5, R@5 | **10** | `CVT-02` et `CVT-08`, sans offre pertinente |

Un tableau qui mélangerait ces deux effectifs serait faux ; ils sont donc rapportés
séparément au chapitre 5.

### 4.4.3 Ce que P@5 peut atteindre sur ce corpus

Avec au plus 4 offres pertinentes par CV, **P@5 ne peut structurellement pas
dépasser 0,8**, et vaudra le plus souvent 0,2 à 0,4. Les valeurs absolues de P@5 et
de R@5 décrivent donc d'abord la rareté des bonnes correspondances dans ce corpus,
et non la qualité du moteur. **Le NDCG@5 est la métrique principale**, conformément
aux hypothèses H1 et H2.

### 4.4.4 Aucune métrique n'a été ajoutée après coup

La liste des métriques est **fixée avant toute exécution**. Un NDCG@30 avait été
envisagé puis écarté : avec au plus 4 offres pertinentes sur 30, il serait dominé
par le rang des offres non pertinentes, donc élevé et peu discriminant. La décision
a été prise **avant** de voir les résultats, et notée comme réversible jusqu'au
gel, jamais après. Ajouter une métrique après avoir vu les chiffres serait un choix
a posteriori, et c'est exactement ce que ce protocole cherche à rendre impossible.

### 4.4.5 Le test statistique est indicatif, et rien de plus

Un test de Wilcoxon apparié est calculé entre la méthode hybride et chaque méthode
de comparaison. **Il est présenté comme indicatif.** Avec 12 CV, une valeur de p
inférieure à 0,05 ne démontre pas une supériorité générale : elle décrit un écart
sur douze observations issues d'un corpus d'un seul domaine. Le rapport donne
systématiquement, à côté de la moyenne, le **décompte CV par CV** — gagnés, à
égalité, perdus — plus informatif que la moyenne sur un si petit échantillon.

---

## 4.5 Les méthodes comparées

Trois méthodes classent les mêmes 30 offres pour les mêmes CV :

| Code | Méthode | Description |
|---|---|---|
| **B1** | Lexicale | Cosinus TF-IDF (unigrammes et bigrammes) entre le texte du CV et celui de l'offre, **sans dictionnaire de compétences** |
| **B2** | Sémantique | Cosinus entre l'embedding du CV et celui de l'offre, c'est-à-dire **le sous-score global seul** |
| **Hybride** | Proposée | Le score complet, avec la configuration gelée |

Deux précisions qui engagent l'interprétation :

- **B2 est exactement le sous-score global seul.** La calibration qui lui serait
  appliquée étant monotone, elle ne changerait aucun classement ; elle est donc
  omise sans conséquence.
- **B2 n'est pas « la similarité d'embeddings » en général.** Le modèle utilisé
  tronque les textes au-delà d'une longueur fixe, ce que le chapitre 5 mesure et
  que le chapitre 7 reprend. B2 est donc, plus précisément, *la similarité des
  premiers tokens*. Sans cette précision, la conclusion de QR1 face à B2 serait
  surinterprétée.

Les deux méthodes de comparaison sont **écrites et testées avant le gel**, comme le
protocole l'exige : une méthode de comparaison écrite après avoir vu le résultat de
la méthode proposée ne serait pas une comparaison.

---

## 4.6 L'ablation

L'ablation répond à QR2 : quelle est la contribution de chaque composant ? Elle
part de la **configuration gelée** — et non des poids initiaux — et n'introduit
**aucun nouveau réglage**. Le poids du sous-score retiré est redistribué
proportionnellement entre les autres.

| Variante | Ce qui change |
|---|---|
| Hybride complet | rien |
| `− normalisation` | identifiants canoniques et alias retirés ; comparaison du texte brut en minuscules. Le seuil, la branche sémantique et les poids sont **inchangés** |
| `− similarité globale` | poids redistribué |
| `− score projets` | poids redistribué |

La variante sans normalisation est la plus délicate à interpréter, et le chapitre 5
montre pourquoi : elle ne mesure que l'effet sur le **classement**, alors que la
normalisation reste indispensable au F1 d'extraction et aux preuves affichées à
l'utilisateur. Une dégradation du classement ne signifierait donc pas que la
normalisation est inutile — et une amélioration ne signifierait pas qu'elle nuit.

---

## 4.7 La procédure de réglage

Le réglage se fait **exclusivement sur les CV de développement**, en cinq étapes
ordonnées. Il n'y a **ni optimisation automatique ni recherche exhaustive** : la
grille est petite, écrite d'avance, et chaque choix est justifié.

### Étape 1 — Les bornes de calibration

Deux sous-scores passent par une fonction de calibration affine bornée, dont les
deux extrémités sont les **centiles 5 et 95** des similarités mesurées sur le
développement. Les bornes sont **séparées** pour les deux échelles concernées
(CV × offre d'une part, projet × offre d'autre part) : des bornes communes
écraseraient l'une des deux distributions.

<!-- Sources : evaluation/results/calibration.json et config/frozen.yaml -->

| Borne | Valeur |
|---|---|
| a global | 0,2868 |
| b global | 0,5596 |
| a projets | 0,1093 |
| b projets | 0,4207 |

**Coût assumé** : quatre paramètres estimés sur dix CV, donc des centiles
instables. La réserve est au chapitre 7.

### Étape 2 — Le seuil sémantique

Le seuil au-dessus duquel une similarité donne un crédit partiel est choisi dans
une grille **écrite avant toute mesure** :

```text
τ ∈ {0,50 ; 0,55 ; 0,60 ; 0,65 ; 0,70 ; 0,75 ; 0,80 ; 0,85}
```

Les deux dernières valeurs ont été ajoutées à la grille **avant toute mesure**,
après qu'un premier appariement réel eut produit un rapprochement manifestement
faux au-dessus du seuil initial. Le critère est le NDCG@5 moyen ; en cas d'égalité,
**le seuil le plus élevé** est retenu, c'est-à-dire le plus prudent.

<!-- Source : evaluation/results/tau_sweep.json, champs « cv_retenus » et
     « regle_de_selection » -->

Le réglage porte sur les **7 CV de développement annotés** dont le NDCG@5 est
défini — `SYN-01`, `SYN-02`, `SYN-03`, `SYN-04`, `SYN-07`, `SYN-08`, `SYN-09` —
c'est-à-dire **exactement la règle de sélection utilisée pour les résultats
publiés**. Régler sur un sous-ensemble différent de celui qu'on rapporte
optimiserait le seuil pour une métrique qui n'est pas celle du rapport. En
particulier, `SYN-02` est conservé bien qu'il n'ait aucune offre pertinente : c'est
le seul profil faible du développement, et l'écarter reviendrait à régler sur de
bons profils uniquement.

### Étape 3 — L'inspection manuelle des rapprochements sémantiques

Le protocole demandait de vérifier à la main une vingtaine de rapprochements
étiquetés « sémantique » au seuil retenu, pour repérer les rapprochements
manifestement faux. **La règle de correction a été écrite avant de les voir** :
s'il en subsiste au seuil retenu, on prend **le plus petit seuil de la grille qui
les élimine tous**. Décider après coup reviendrait à choisir la correction qui
arrange le résultat.

Est « faux » un rapprochement **sans lien de sens**. Deux outils proches de la même
famille ne constituent **pas** une erreur : c'est ce qu'une correspondance
sémantique doit capturer.

<!-- Source : evaluation/results/semantic_tau_0.55.csv, colonne « verdict » -->

| Verdict porté à la main | Rapprochements |
|---|---|
| Acceptable (`ok`) | 36 |
| Faux (`faux`) | 65 |
| **Total jugé** | **101** |

Les 101 rapprochements ont été jugés, et non les vingt demandés. La conséquence sur
le seuil retenu est rapportée au chapitre 5.

### Étape 4 — Les jeux de poids

Trois jeux de poids sont comparés, écrits d'avance, et le meilleur NDCG@5 moyen est
retenu :

<!-- Source : config/matching.yaml (jeu A) et evaluation/results/weights_sweep.json -->

| Jeu | Compétences | Projets | Formation | Global |
|---|---|---|---|---|
| A | 0,60 | 0,20 | 0,10 | 0,10 |
| B | 0,70 | 0,15 | 0,05 | 0,10 |
| C | 0,50 | 0,25 | 0,10 | 0,15 |

Les poids sont des **hyperparamètres initiaux**, pas des vérités : le jeu A est
celui de la spécification, et les deux autres explorent un déplacement du poids
entre les compétences et le contexte.

### Étape 5 — Le gel

Les bornes, le seuil et les poids retenus sont écrits dans `config/frozen.yaml`,
versionné **avant** l'exécution du test. Le détail du gel est en 4.8.

---

## 4.8 Le protocole anti-fuite et le gel

C'est la partie du protocole la plus exposée à l'erreur humaine, et c'est pourquoi
elle est **mécanisée** plutôt que confiée à la discipline.

### 4.8.1 Ce que `frozen.yaml` contient et vérifie

Le fichier gelé porte le seuil, les quatre poids, les quatre bornes, le nom du
modèle d'embeddings **et sa révision exacte**, une empreinte de l'environnement
d'exécution, et les empreintes SHA-256 des deux fichiers de données du moteur — le
dictionnaire de compétences et la table des domaines de formation.

Le chargement du moteur en mode gelé **échoue** si l'un de ces fichiers a changé.
Cela a été vérifié en modifiant volontairement le dictionnaire : le moteur refuse
de démarrer. Le dictionnaire est donc figé **avec** la configuration, et non à côté
d'elle.

### 4.8.2 Le gel du code

Le code du moteur est figé à un tag Git. Un manifeste liste les **16 fichiers** du
moteur évalué avec leurs empreintes, et cinq tests échouent si l'un d'eux est
modifié, ajouté ou supprimé — par comparaison des empreintes, par un contrôle
`git diff` contre le tag, et par relecture du seuil, des poids et des bornes depuis
le fichier gelé.

Conséquence pratique, et c'est elle qui compte pour la soutenance :
**l'application de démonstration tourne sur exactement ce code**. Un test vérifie
que le score rendu par le service web est **égal à celui du trajet d'évaluation**
pour la même paire, sous-scores et étiquettes compris. Sans ce test, rien ne
garantirait que l'application montrée au jury corresponde aux chiffres du rapport.

### 4.8.3 Le journal d'accès au test

L'accès aux CV de test passe par une fonction qui exige une **raison écrite** et
journalise chaque ouverture dans un fichier versionné
(`evaluation/results/test_access_log.jsonl`). Le script d'évaluation refuse de
s'exécuter sur le test sans cet argument et sans la configuration gelée. Les
quelques lectures faites avant l'exécution — un inventaire des avertissements de
segmentation, par exemple — sont donc **tracées**, et peuvent être relues.

### 4.8.4 Ce qu'on fait d'un bug découvert après le test

Cette règle a été écrite **avant** de voir le moindre résultat, parce qu'écrite
après elle n'aurait plus aucune valeur.

Un **bug avéré** — le code ne fait pas ce que la spécification décrit — peut être
corrigé et l'évaluation relancée, à **trois conditions** : les deux résultats sont
rapportés (avant et après), le commit du correctif est cité, et le premier tag
d'évaluation **reste en place**, les nouveaux résultats étant publiés sous un
second tag.

Tout le reste est interdit et devient une perspective : un résultat décevant, une
idée d'amélioration, un seuil ou des poids « meilleurs », un alias manquant repéré
dans un CV de test. **Le départage est écrit d'avance** : c'est un bug si l'on peut
écrire un test qui échoue **en citant une phrase de la spécification**, sans
invoquer aucun résultat du test.

### 4.8.5 Les deux lectures du F1 d'extraction, fixées d'avance

Le F1 d'extraction est publié en **deux lectures**, décidées avant l'exécution :

1. **F1 d'extraction** : ce que l'extracteur trouve de ce que le dictionnaire sait
   exprimer. C'est la mesure de l'hypothèse H4.
2. **F1 de bout en bout** : ce que la chaîne trouve de ce qu'une lectrice humaine a
   relevé, les termes absents du dictionnaire étant comptés comme des faux
   négatifs.

**L'écart entre les deux est la réponse à QR3** : il chiffre la part des lacunes du
dictionnaire face à celles de l'extracteur. Choisir une seule lecture après avoir vu
les chiffres aurait été un choix a posteriori ; les publier toutes les deux évite la
question.

---

## 4.9 L'analyse de sensibilité préenregistrée

Une dernière décision a été prise avant d'avoir vu un seul chiffre du test, et elle
porte sur la robustesse de la conclusion.

L'exécution unique sur le test calcule les mêmes métriques avec **les trois jeux de
poids** A, B et C, le seuil et les bornes restant inchangés. Ces deux jeux
supplémentaires ne servent **jamais** à choisir : ni les poids, ni le résultat à
rapporter, ni une hypothèse. La configuration gelée reste celle de l'étape 4, et
elle seule produit les résultats principaux.

Ce que cette analyse permet d'écrire est fixé d'avance : si la méthode hybride
dépasse les deux méthodes de comparaison **avec les trois jeux**, la conclusion de
QR1 est *robuste au choix des poids* — un argument plus fort que l'écart mesuré au
développement entre deux jeux. Si elle change selon le jeu, il faut l'écrire tel
quel.

---

## 4.10 La reproductibilité

Le pipeline est **déterministe** : à entrée et configuration identiques, le résultat
est identique. Aucun tirage aléatoire n'intervient, et aucun modèle de langage n'est
utilisé dans les expériences.

Quatre garanties concrètes :

- **Versions figées** : dépendances Python et Java verrouillées, image de base de
  données épinglée, et modèle d'embeddings épinglé **par sa révision**, téléchargé
  à la construction de l'image.
- **Exécution vérifiée identique** : deux exécutions consécutives du script
  d'évaluation produisent des fichiers de résultats **identiques octet pour
  octet**, y compris avec deux graines de hachage différentes.
- **Bruit numérique mesuré, et non supposé.** L'encodeur met ses vecteurs en cache
  par texte, et la composition des lots diffère d'une méthode à l'autre : les scores
  se déplacent de l'ordre de 10⁻⁹ **entre méthodes**. Le décompte des CV gagnés et
  perdus déclare donc l'égalité en dessous de 10⁻⁶. La mesure a montré que l'écart
  le plus serré entre deux scores consécutifs d'un même classement vaut
  1,38 · 10⁻⁵, soit plusieurs milliers de fois ce bruit : **aucun classement ne
  peut basculer** à cause du découpage des lots.
- **Démarrage depuis un clone propre** : la pile complète démarre par une seule
  commande, et le classement obtenu est identique à celui du dépôt de travail, aux
  mêmes pourcentages.

Une réserve subsiste, signalée dans le fichier d'installation : des écarts minimes
en virgule flottante restent possibles **d'une machine à l'autre**, les
bibliothèques d'algèbre linéaire sous-jacentes n'étant pas identiques partout.

---

## 4.11 Ce que ce protocole ne garantit pas

Un protocole discipliné ne rend pas un petit corpus grand. Trois limites sont posées
dès maintenant, et développées au chapitre 7 :

1. **Les hyperparamètres sont réglés sur sept CV.** Le seuil, les quatre bornes et
   les poids sont tous estimés sur le même petit ensemble de développement. Le
   risque de surapprentissage est réel, et c'est précisément pourquoi le test reste
   intouché jusqu'au gel.
2. **Les CV sont synthétiques, développement et test.** Le protocole garantit
   qu'aucun CV de test n'a servi au réglage ; il ne garantit pas que des CV générés
   ressemblent à de vrais CV.
3. **L'annotation est le fait de deux étudiantes, pas de recruteurs.** L'accord
   mesuré dit que l'échelle est appliquée de façon cohérente ; il ne dit pas qu'elle
   reflète le jugement d'un professionnel du recrutement.

Aucune de ces trois limites n'invalide les comparaisons du chapitre 5 : toutes les
méthodes sont évaluées sur les mêmes données, avec le même protocole. Elles bornent
la **portée** de ce qu'on peut en conclure, et c'est pour cela qu'aucune conclusion
de ce rapport n'est formulée comme un résultat général.

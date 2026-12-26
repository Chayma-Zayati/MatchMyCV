# Reports à faire dans le cahier des charges Word — D-014 à D-052

> **À quoi sert ce fichier.** Le cahier des charges v2.0 (Word) est le document académique ;
> la spécification du projet en est la version opérationnelle, et c'est lui qui a suivi les décisions. Trente-
> cinq décisions ont été prises depuis, et le Word ne les porte pas. Ce fichier dit, pour
> chacune, **quelle section réécrire** et **ce qu'il faut y mettre**.
>
> **ÉTAT : LA v3.0 EST ÉCRITE — 2026-12-24.** `MatchMyCV-cahier-des-charges-v3.docx`,
> **26 pages, 11 348 mots** (v2.0 : 23 pages, 8 903 mots). La v2.0 est conservée telle quelle,
> sans une retouche. Ce fichier
> reste la liste de travail d'origine ; ce qui suit dit ce qui a été fait et ce qui ne l'a
> pas été.
>
> **L'hypothèse de numérotation était FAUSSE, et c'était bien la première chose à vérifier.**
> Le Word ne numérote pas comme la spécification du projet : il est en **01 à 09 plus deux annexes**, et non
> en §1 à §37. Correspondance relevée dans le document :
>
> | Spécification | Word v2.0 / v3.0 | | Spécification | Word v2.0 / v3.0 |
> |---|---|---|---|---|
> | §1 à §3 identité, problématique, QR | 1.1 à 1.5 | | §20 à §24 méthodes, protocole | 6.1 |
> | §4 hypothèses | 2.1 | | §21, §22 métriques, extraction | 6.2 |
> | §5 périmètres | 2.2, 2.3 | | §23 ablation | 6.3 |
> | §6 données | 2.3 | | §25 reproductibilité | 7.4 |
> | §19 annotation | 2.4 | | §26 tests | 7.3 |
> | §7 pipeline | 3.1 | | §27 sécurité, confidentialité | 7.1, 7.2 |
> | §8 cascade | 3.2 | | §34 planning | 8.1 |
> | §9 à §13 formules, réglage, explication | 3.3 | | §29 critères d'acceptation | 8.3 |
> | §15 architecture | 4.1 | | §30 risques | 8.4 |
> | §12 modèle, technologies | 4.2 | | §31 limites | 9.1 |
> | §16 base de données | 4.3 | | §32 perspectives | 9.2 |
> | §17 API | 4.4 | | §33 MVP de secours | annexe B |
> | §18, §28 interface, priorités | 5.1 à 5.3 | | D-013 à D-052 | **annexe C (nouvelle)** |
>
> **Ce que porte la v3.0.** Un chapitre **« Historique des versions »** en tête — tableau
> v2.0 / v3.0, et les deux règles qui valent partout (version non encore soumise à la
> validation de l'encadrant et aucune validation sur les éléments du projet, aucun CV
> réel) —, **49 paragraphes réécrits** dans le corps, une **annexe C** qui énumère les
> 40 décisions avec la section qu'elles touchent, et un **sommaire remis à jour**, ses
> 45 lignes renumérotées d'après la pagination réelle.
>
> **Les 49, par nature de l'erreur — décompte RELU DANS LE DOCUMENT FINAL le 2026-12-24,
> et non d'après des notes.** Un premier décompte publié le même jour annonçait 49 mais
> n'en détaillait que 33 : il nommait cinq catégories et en oubliait deux, et sous-comptait
> les écrans. Le voici complet, les index étant ceux de la v3.0 finale.
>
> | nature de l'erreur | nb | paragraphes |
> |---|---|---|
> | « vrais CV », alors que développement **et** test sont synthétiques (D-013) | 12 | 207–209, 221, 229, 972, 1216, 1238, 1382, 1383, 1390, 1391 |
> | comptes faux : « neuf tables », « onze endpoints », « quatre pages » → **dix tables, quinze endpoints, un accueil et six écrans** | 8 | 542, 582, 650, 795, 844, 1057, 1322, 1426 |
> | un réglage décrit autrement qu'il n'a eu lieu (quatre bornes, grille de τ, règle de correction, jeu B, modèle non comparé, k = 2) | 8 | 458, 471–474, 476, 578, 1232 |
> | les écrans ajoutés après la v2.0, décrits (D-044, D-048, D-050, D-051, D-052) | 8 | 845–848, 850–853 |
> | un périmètre abandonné annoncé comme à venir (LLM, module de conditions, recherche vectorielle, graphiques) | 7 | 803, 807, 811, 815, 819, 827, 1394 |
> | « le CV **entier** comparé à l'offre **entière** », que la troncature à 128 tokens dément (D-047) | 4 | 360, 437, 463, 466 |
> | deux autres : le cloisonnement corpus / catalogue et la session exigée pour publier (699) ; la taille de l'échantillon et la rareté des paires pertinentes (1226) | 2 | 699, 1226 |
>
> **Deux de ces passages sont une vraie trouvaille** : ¶360 (embeddings) et ¶463 (score
> global) affirmaient encore la comparaison des textes entiers. La correction du
> 2026-12-09 (D-047) ne portait que sur la spécification du projet et sur l'interface, donc la phrase
> fausse vivait dans le document académique depuis quinze jours.
>
> **HUIT PASSAGES DE PLUS, CORRIGÉS LE 2026-12-24 : le corps suivait encore D-014 seule
> alors que l'annexe C portait D-052.** Contrôle demandé après coup, et il a trouvé six
> affirmations devenues fausses le 21 décembre — le périmètre disait « formulaire de
> publication (sans compte entreprise) » (¶189) et mettait « comptes entreprises et
> authentification » hors périmètre M1 (¶194) ; le tableau des fonctionnalités P0 disait
> « sans compte entreprise » (¶787) ; **le chapitre Sécurité affirmait « il n'a pas
> d'authentification »** (¶940) et « le formulaire de publication, sans compte » (¶957) ;
> et les limites disaient « la publication sans compte ne vérifie pas l'identité »
> (¶1244). La conclusion de cette dernière reste vraie, sa prémisse non : le compte
> établit la **propriété** d'une offre, pas l'identité d'une société. ¶940 et ¶957 portent
> désormais les quatre protections (BCrypt, cookie `HttpOnly` + `SameSite=Strict`,
> identifiant de session changé, message de refus indifférencié, huit caractères).
> **C'est le même défaut que D-047**, dans un document au lieu d'un écran. Plus la page de
> garde (¶9) et la règle sur l'encadrant (¶104). **Et la couverture annonçait encore
> « Version 2.0, octobre 2026 »** (¶1) : la vérification du matin cherchait « version 3.0 »,
> la trouvait dans le corps de la page 4, et concluait à tort. **Total : 58 paragraphes de
> contenu**, plus 4 de forme (¶45 et ¶87, numéros de page ; ¶89 et ¶1435, typographie de
> l'annexe C).
>
> **Pagination revérifiée CONTRE LE PDF le 2026-12-24 : 45 lignes sur 45, zéro écart.**
> Deux numéros étaient faux avant correction — l'historique des versions (4 au lieu de 3) et
> l'annexe A (22 au lieu de 23, décalée par l'allongement des passages corrigés le jour même).
>
> **Ce qui N'A PAS été fait, et qu'il faut savoir.** Les passages de la v2.0 qui ne sont pas
> faux mais seulement incomplets n'ont pas été enrichis un par un : les limites mesurées
> après coup (§31 de la spécification du projet, une quarantaine) ne figurent dans la v3.0 que pour les plus
> structurantes — troncature, τ = 0,85, CV synthétiques, 7 CV de réglage, rareté des paires
> pertinentes. Les autres vivent dans la spécification du projet §31 et dans le compte rendu. **La page de
> garde porte désormais « Chayma Zayati », mais « À compléter » reste à la ligne
> Encadrant** (¶15) — le seul « à compléter » des deux documents avec celui du compte
> rendu : à remplir **à l'identique dans les deux** avant l'envoi.
>
> **Forme du document : une version 3.0, pas une v2.0 réécrite** (demandé le 2026-12-08).
> Garder le fichier v2.0 **tel quel** et créer une **v3.0**, ouverte par un tableau
> « Historique des versions » : v2.0 = la spécification initiale, v3.0 = les décisions D-014 à
> D-046 et les écarts de réalisation. Raison : le jury voit alors un projet qui a évolué de
> façon **tracée**, au lieu d'une spécification qui pourrait sembler arrangée après coup.
>
> **Deux règles qui valent partout dans ce travail.**
> 1. **Ne jamais écrire que l'encadrant a validé quoi que ce soit** (D-016). Aucune validation
>    n'a eu lieu.
> 2. **Ne jamais présenter les CV comme réels** (D-013) : développement *et* test sont
>    synthétiques, et c'est déclaré partout.
>
> Partie A : décision par décision, rien d'omis. Partie B : le même travail réordonné par
> section, qui est l'ordre dans lequel éditer le Word. Partie C : des écarts qui ne portent pas
> de numéro de décision et qu'il faut pourtant reporter.

---

## Partie A — décision par décision

Colonne « effort » : **R** = réécriture d'un passage, **A** = ajout d'un paragraphe,
**S** = suppression d'une promesse qui n'a pas été tenue, **0** = aucune modification du Word
(décision interne au code ou aux données ; elle a sa place dans le rapport, pas dans le cahier
des charges).

| Déc. | Section(s) du Word | Ce qu'il faut y mettre | Effort |
|---|---|---|---|
| **D-014** | §12, §14, §18, §28 | Les coupes de périmètre du 2026-11-30 : le **module de conditions** et le **LLM local** sont **abandonnés**, pas reportés — les retirer des priorités P1 et les déplacer en perspectives. Publication des offres **par script**. Attention : la coupe de l'interface a été **réinterprétée par D-044**, voir plus bas. | R + S |
| **D-015** | §19.3, §24 | Les règles anti-fuite de l'annotation, à écrire comme un dispositif et non comme une intention : colonnes des fichiers limitées à `pair_id, cv, job, split, annotator, score, comment` — **aucune** colonne de score, de similarité ni de classement ; les offres désignées par identifiant, l'annotatrice lisant la `description` et **jamais** les `gold_skills` ; ordre des offres tiré au hasard **par CV**, par hachage SHA-256 de la graine `matchmycv-annot-2026`, donc reproductible et **sans** générateur pseudo-aléatoire ; le fichier de la seconde annotatrice ne contient que ses 100 paires, sans aucune note de la première. | A |
| **D-016** | §9.3, §19.3, §31, **et partout** | **Aucune validation par l'encadrant n'aura lieu.** Supprimer toute phrase du type « validé par l'encadrant », « à valider avec l'encadrant » — y compris pour `education_domains.yaml`, figé en **brouillon v0.1 non relu**, et pour le guide d'annotation, utilisé tel quel. Ajouter en §31 les deux faiblesses connues de la matrice : la colonne « autre » vaut 0,0 partout, et « un domaine par offre » ne peut pas exprimer un poste à cheval. | R + S |
| **D-017** | §9.1, §31, §32 | La formule de `S_skills` est **inchangée** : aucune détection de groupe « l'un ou l'autre ». Dire le biais et son **sens** : un candidat qui ne maîtrise qu'une alternative est **sous-estimé**, jamais surestimé. Ne pas généraliser l'argument : ailleurs, un rapprochement `SEMANTIC` erroné peut au contraire gonfler un score. Perspective : pondérer les compétences selon leur centralité. | A |
| **D-018** | §7.6, §31 | Une compétence portant **les deux** marqueurs est comptée **requise** (wᵢ = 2) ; la règle du marqueur le plus proche est écartée parce qu'elle dépendrait de la mise en page. Ajouter « **apprécié** » à la liste des marqueurs `preferred`. En limites : **8 offres sur 30** seulement portent un marqueur `preferred`, donc `skill_weights` est presque inerte et la règle ne s'applique qu'à un cas documenté (`JOB-21`). | A |
| **D-019** | §9.5, §10, §31 | **Quatre** bornes et non deux : `(a_global, b_global)` pour CV × offre et `(a_proj, b_proj)` pour projet × offre, les deux distributions étant d'échelles différentes. Mettre à jour le bloc `calibration` de la configuration. En limites : quatre paramètres estimés sur 10 CV, donc des centiles 5 et 95 instables. | R |
| **D-020** | §11 étape 4 | L'étape 4 (jeux de poids A, B, C) est **rétablie** après la coupe de D-014. Les autres coupes de D-014 sont maintenues. | R |
| **D-021** | §12, §31 | **Supprimer la promesse** de comparer le modèle d'embeddings à une alternative en semaine 5 : elle n'a pas été tenue, et c'est assumé — ce serait un quatrième réglage sur les mêmes CV de développement. Révision figée `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, vérifiée au chargement. En limites : on ne sait donc pas quelle part des performances revient au modèle. | S + A |
| **D-022** | §21 | Les **effectifs** : NDCG@5 sur **12** CV de test, P@5 et R@5 sur **10**. `CVT-02` et `CVT-08` n'ont aucune offre notée ≥ 3 — donc exclus de P@5 et R@5 —, mais leurs notes ne sont pas toutes nulles, leur IDCG@5 est positif et leur NDCG@5 est bien défini. Un tableau qui mélangerait les deux effectifs serait faux. | R |
| **D-023** | §21 | **Pas de NDCG@30**, et la raison compte plus que le choix : la liste des métriques est figée **avant toute exécution**, donc en ajouter une après avoir vu les résultats serait un choix a posteriori. | A |
| **D-024** | §7.6, §5.2 | Le seuil des **3 compétences** s'applique à la **publication** et à l'**analyse ponctuelle**, pas au corpus figé, chargé avec `exiger_minimum=False`. `JOB-04` est donc évaluée avec ses 2 compétences : l'extracteur y trouve exactement ses deux `gold_skills`, l'extraction est juste, c'est l'offre qui est pauvre. Différence de **politique**, pas de calcul. | A |
| **D-025** | — | Note contradictoire de `SYN-09` × `JOB-19` tranchée à **0**, selon la règle « hésitation → note la plus basse » de §19.2. Paire de développement non doublement annotée, donc le kappa est inchangé. Rien à réécrire : la règle du Word s'applique déjà. À mentionner dans le rapport, section annotation. | 0 |
| **D-026** | §10, §11 étapes 2 et 3 | Grille de τ **étendue à {0,50 … 0,85}**, et surtout : la **règle de correction est écrite d'avance** — s'il reste des faux rapprochements au τ retenu, prendre le **plus petit τ qui les élimine tous**. Définir « faux » : un rapprochement **sans lien de sens** (`aws` ← `UML`) ; deux compétences **proches** (`github` ← `gitlab`) ne sont pas des erreurs. | R + A |
| **D-027** | §7.2, §31 | La segmentation doit traiter les CV **sur deux colonnes** : `pdfplumber` entrelace les colonnes et les projets se mélangent avec la colonne voisine. Donner le décalage mesuré, qui justifie l'effort : **2 CV de développement sur 10** sont à deux colonnes contre **8 sur 12** au test (7 à deux colonnes, 1 mixte). Préciser que l'information vient du champ `layout` des métadonnées, pas du contenu des CV — ce n'est pas une fuite, et l'accès est journalisé. | A |
| **D-028** | §26, §31 | Les **fixtures de mise en page** : 6 CV de développement regénérés en deux colonnes + 1 en mise en page mixte, l'extraction devant y retrouver mêmes sections, mêmes projets, mêmes compétences. Citer les **trois défauts réels** trouvés par ce contrôle (fuite entre colonnes, échec total quand les colonnes sont alignées ligne à ligne, faux titres de projet). En limites : le contrôle est **relatif** — il compare une mise en page à une autre — et reste non couvert : trois colonnes, changement de mise en page entre deux pages, continuation de ligne sans retrait. | A |
| **D-029** | §11 étape 2, §31 | Le réglage porte sur les **7** CV de développement annotés, selon la règle de D-022 : un CV entre dans la moyenne dès que son NDCG@5 est **défini**, et non seulement s'il a une offre notée ≥ 3. `SYN-02` en fait donc partie, et c'est voulu : c'est le seul profil faible du développement. Nuance à garder : **6 des 7** seulement portent une offre pertinente. | A |
| **D-030** | §9.3, §31 | `S_education` était **inerte** : rien ne rattachait le diplôme d'un CV à un domaine de formation. Des mots-clés sont lus dans `education_domains.yaml` (jamais recopiés ailleurs). Tracer l'ajustement : huit mots retirés, dont « analyse de données », parce qu'il rattachait `SYN-08` à `informatique-data` alors que §5.4 en fait un profil **voisin** — permis, puisque CV de développement, mais c'est un ajustement sur l'ensemble de réglage. | R + A |
| **D-031** | §9.6, §10, §11, §31 | **τ = 0,85** dans toutes les valeurs de configuration. Et la conséquence, qui est un résultat et non un échec : la branche `SEMANTIC` ne laisse passer que **5 rapprochements**, tous entre outils des familles Git ou SQL, donc **la similarité sémantique au niveau des compétences est pratiquement désactivée**. La part sémantique passe par `S_global` et `S_projects`. Cause mesurée : un libellé très court encodé seul ne porte pas assez de contexte. Coût chiffré : **−0,052** de NDCG@5 au développement, accepté d'avance par D-026. À discuter avec **QR1**. | R + A |
| **D-032** | §9.6, §31 | Les poids retenus sont le **jeu B** : `0.70·S_skills + 0.15·S_projects + 0.05·S_education + 0.10·S_global`. **Garder l'exemple chiffré du jeu A** en disant qu'il illustre la formule, pas la configuration. En limites, la phrase exacte pour **QR2** : non que A, B et C se valent, mais que **7 CV ne permettent pas de les séparer** — B dépasse A de 0,0051, et **tout** cet écart vient de `SYN-09`. B est retenu parce que la règle était écrite avant la mesure. | R + A |
| **D-033** | §21, §23 | L'**analyse de sensibilité préenregistrée** : l'exécution unique calcule aussi les métriques avec A et C, τ et bornes inchangés. Ces jeux ne servent **jamais** à choisir — ni les poids, ni le résultat rapporté, ni une hypothèse. Écrire ce qu'on en fera, décidé avant d'avoir vu un chiffre : si l'hybride dépasse les baselines avec les trois jeux, la conclusion de QR1 est **robuste au choix des poids**. | A |
| **D-034** | §4 (H3), §23, §31 | L'ablation `- normalization` : au développement elle **bat** le moteur complet (0,8911 contre 0,8849) alors qu'elle perd 43 correspondances `ALIAS`, et **tout** l'écart vient de `SYN-03`. Mécanisme mesuré : la normalisation profitait surtout aux **concurrents** notés 1 et 2. Formulation à retenir : **H3 n'est pas séparable du bruit d'un CV**, et non « la normalisation dégrade le classement ». Rappeler que l'ablation ne mesure que le classement — ni le F1 d'extraction, ni les preuves affichées, auxquels la normalisation reste indispensable. | A |
| **D-035** | §21, §25, §31 | Le **bruit flottant entre méthodes** est mesuré : 2 à 5·10⁻⁹, dû au cache de l'encodeur et à la composition des lots. Le moteur reste déterministe à entrée et configuration identiques ; c'est la **comparaison entre deux méthodes** qui porte ce bruit. Le décompte gagnés / perdus déclare donc l'égalité sous **10⁻⁶**. Ajouter la mesure qui rassure : l'écart le plus serré entre deux scores consécutifs vaut **1,38·10⁻⁵**, soit 2 766 fois le bruit. | A |
| **D-036** | §24 | **Ce qu'on fait d'un bug découvert après l'exécution sur le test**, écrit avant d'avoir vu un résultat. Un **bug avéré** peut être corrigé et l'évaluation relancée à trois conditions : les **deux** résultats rapportés, le commit cité, `eval-test-v1` conservé et les nouveaux tagués `eval-test-v2`. Tout le reste est **interdit** et devient une perspective. Donner le départage : c'est un bug si l'on peut écrire un test qui échoue **en citant une phrase de la spécification**, sans invoquer aucun résultat du test. | A |
| **D-037** | §22, §21 | Le F1 d'extraction est publié en **deux lectures**, fixées avant l'exécution : (1) **extraction** (`skills` seul) — ce que l'extracteur trouve de ce que le dictionnaire sait exprimer, et **c'est la mesure de H4** ; (2) **bout en bout** (`unresolved_terms` comptés en faux négatifs). **L'écart entre les deux est la réponse à QR3.** Dire pourquoi deux : choisir une lecture après avoir vu les chiffres aurait été un choix a posteriori. | R + A |
| **D-038** | §7.2, §24 | Les puces `(cid:N)` non décodables sont un **bug avéré** et corrigé : `pdfplumber` rend `(cid:N)` quand un glyphe n'a pas de table `ToUnicode`, et **10 des 12 CV de test** en portent contre **aucun** CV de développement. Correctif **minimal** : `(cid:N)` **en début de ligne** vaut une puce, rien d'autre. Mentionner le tag `eval-test-v2` et le fait que **les métriques sont identiques à v1**, donc le choix entre les deux est sans objet. | A |
| **D-039** | §24, §26, §35 | **L'évaluation est close** et le moteur **figé** au tag `eval-test-v2` : `matching_engine/`, `config/`, `ai-engine/data/`, 16 fichiers. Tout défaut trouvé ensuite va dans les **limites** ou les **perspectives**, jamais dans une relance. Ajouter le dispositif qui le tient : manifeste d'empreintes, contrôle git, relecture de τ / poids / bornes. Et la conséquence pour la démonstration : elle tourne sur **exactement** ce code. | A |
| **D-040** | §29 | **Réécrire le critère d'acceptation** : « 30 offres classées pour un CV » devient « **le catalogue entier est classé pour un CV, quel que soit son effectif** ». Le « 30 » décrivait l'effectif du corpus, pas une propriété du produit, et le catalogue en compte 7 — les 30 offres du corpus ne doivent **jamais** entrer dans l'application (R12). | R |
| **D-041** | §13, §15, §31 | Quatre choix d'enveloppe. (1) Les **preuves sont transportées structurées**, champ par champ, sinon la réserve « section incertaine » serait perdue et une section incertaine s'afficherait comme certaine. (2) **Python 3.14** dans l'image, là où §15 annonce 3.11 : c'est la version qui a produit les résultats (`environment.python` dans `frozen.yaml`) — **écart à déclarer**. (3) **torch CPU**, variante non celle du gel, réserve **levée par mesure** (300 paires identiques dans l'image). (4) Les scores sont rendus **arrondis à 4 décimales** : le classement reste juste, mais deux offres séparées de moins de 5·10⁻⁵ portent le **même nombre** à l'écran — cas réel, l'écart le plus serré mesuré vaut 1,38·10⁻⁵. | R + A |
| **D-042** | §6.2, §9.3, §31 | La valeur `domain: autre` est un **piège** : dans `education_domains.yaml` la colonne « autre » vaut 0,0 pour les 7 domaines de formation, donc toute offre classée `autre` donne `S_education = 0` à **tous** les candidats. La règle « ne jamais l'utiliser par commodité » est maintenue, et le seul cas du dépôt (`JOB-101`, support technique chez un hébergeur) la **garde**, aucune des 12 valeurs ne décrivant honnêtement ce poste. `reseaux` a été écarté délibérément : l'offre ne demande aucune compétence réseau. | A |
| **D-043** | §17.2, §26, §18 | Deux exigences du cahier des charges se **contredisaient** : §26 demandait qu'un texte collé et la même offre enregistrée donnent le même score, alors que §17.2 fixait le corps de `/api/analyses` à `{cvId, jobText}` — sans domaine, donc `S_education = 0` et égalité inatteignable. **Réécrire les deux** : `/api/analyses` accepte un `domain` **facultatif** (une des 12 valeurs du schéma, **validé** et non accepté tel quel), et §26 se lit « même score **si le même domaine est fourni** ». Sans domaine, la réponse marque la formation **non évaluable**, ce qui ne doit **jamais** être confondu avec le vrai zéro de `autre`. | R |
| **D-044** | §18 (réécriture complète), §32 | **Réécrire §18 en quatre écrans, tous côté candidate**, plus une vue « Mon CV ». D-014 réduisait le **périmètre fonctionnel** — un seul type d'utilisateur — et non la **surface**. **Aucune fonction entreprise ne revient** : `POST /api/jobs` existe mais le front ne l'appelle pas, et authentification, comptes, espace entreprise et publication restent des **perspectives**. Reporter les six choix de la validation, dont les deux qui engagent : **les preuves sont écrites en clair** sous chaque compétence (une preuve qu'il faut survoler est invisible à la projection) et le panneau de détail **ne fait aucun second appel** (deux appels pourraient afficher deux nombres différents pour la même offre). | R |
| **D-045** | §5.3, §26 | Déclarer l'**exception** : un seul CV de test, **`CVT-01`**, entre dans `demo/`, parce que c'est le seul des douze qui fait apparaître le badge « section incertaine » — 6 CV sur 12 portent un avertissement, un seul porte une preuve à `section_fiable = false`. Dire pourquoi ce n'est pas une infraction à §24 : l'évaluation est close, le moteur gelé, et **afficher un résultat n'est pas régler**. Et la conséquence, qui est favorable : **les scores affichés sur ce CV sont ceux de l'évaluation**. | A |
| **D-046** | §25, §31, §32 | Trois phrases suffisent, dans la partie **reproductibilité**, où c'est un bon exemple plutôt qu'un aveu : (1) le gel a été fait sous Windows et les empreintes portent sur les octets **CRLF** effectivement lus ; (2) un `.gitattributes` ajouté plus tard livrait ces fichiers en **LF** sur un clone neuf, et le garde-fou l'a **détecté** ; (3) plutôt que de modifier l'attestation, c'est la **livraison** qui a été corrigée. En limites : deux fichiers en CRLF au milieu d'un dépôt en LF, prix d'une empreinte prise sur des octets non normalisés. Perspective : hacher un contenu normalisé. | A |
| **D-047** | §9.4 surtout, puis §9.6, §13, §18, §31 | **L'interface affirmait « votre CV entier comparé à l'offre entière »**, ce que la troncature à 128 tokens démentait depuis le 2026-12-05 — corrigé le 2026-12-09. Deux reports. (1) Partout où le Word décrit `S_global`, écrire qu'il compare un **début** de texte, pas deux textes ; **§9.4 est l'endroit principal**. Attention en §9.6 : « pas de double comptage » reste **vrai**, seul le mot « entier » est faux. (2) En §13 et §18, dire que l'interface **nomme le plafond** d'un sous-score calibré — « 100 % (maximum de l'échelle) » — et pourquoi : au-delà de la borne haute, `cal()` confond toutes les valeurs, donc 100 % ne signifie pas « textes identiques ». Deux sous-scores seulement sont concernés, `S_projects` et `S_global` ; un `S_skills` ou un `S_education` à 1 est une **mesure**. | R + A |
| **D-047 bis / D-048** | §18, §17.2, §29 | **Un CINQUIÈME écran, « Catalogue »**, ajouté le 2026-12-09 : les offres publiées, par `GET /api/jobs`, **sans exiger de CV**. §18 passe donc de quatre à **cinq** écrans plus « Mon CV » — c'est la **seconde** réécriture de §18 après D-044, à faire d'un seul tenant. En §17.2, noter que `GET /api/jobs` est désormais appelé par le front (ce n'était pas le cas). Ce qu'il faut écrire et qui est testé : **aucun score** — il n'en existe pas sans CV —, l'ordre de l'API jamais retrié, aucune adresse (§28), aucune offre du corpus (R12). Aucune fonction entreprise ne revient : `POST /api/jobs` reste hors du front. | R |
| **D-049** | §18, §28, §29, §32 | **Le filtre du Catalogue**, et le **refus du lien vers l'offre**. En §18, ajouter au cinquième écran que le filtre (recherche, type, domaine) **masque** sans réordonner, et qu'il n'existe **que là** — le classement reste exhaustif (D-040). Surtout : écrire que le catalogue **ne porte aucun lien vers l'offre**, et pourquoi — la donnée n'existe pas (`source_url: null` partout, aucune colonne d'adresse dans `jobs`), §28 met l'URL hors périmètre, §29 en fait un critère d'acceptation, et un test échoue sur la seule chaîne « url ». Le besoin est déjà en perspective (§32). | R |
| **D-050** | §17.2, §18, §28, §34 | **Le formulaire de publication est écrit, les comptes restent dehors.** D'abord corriger une AFFIRMATION FAUSSE : §17.2 comptait `POST /api/jobs` parmi ses sept endpoints et il n'existait pas — six étaient écrits. §18 passe de cinq à **six** écrans (troisième réécriture, à faire d'un seul tenant avec D-044 et D-048) : le 6ᵉ est « Publier une opportunité », le seul destiné à une entreprise, **sans compte**. Écrire ce qui n'est PAS demandé et pourquoi : aucune compétence saisie (le moteur les extrait), aucun identifiant (généré — protection contre l'écrasement sans comptes), aucune origine (forcée, R12 structurel), aucune adresse. En §28, préciser que « publication par formulaire » est désormais réalisée, et que authentification / comptes / rôles restent hors périmètre. | R |
| **D-051** | §18 | **Refonte de l'interface : identité d'une maquette, organisation de l'autre.** §18 prend un **accueil** en tête de liste, à `/`, et le dépôt passe à `/depot` — c'est le seul changement de périmètre, et l'accueil n'appelle aucune API. Écrire la règle du pourcentage : un score n'existe qu'au regard d'un CV (§9), donc le seul `%` de cet écran est celui d'une **illustration annoncée comme un exemple**, dont les chiffres sont **ceux de l'exemple de §13** — recopiés, jamais calculés — et dont la mention « exemple » précède le nombre. Le reste est de la présentation : barre de navigation horizontale en deux groupes (candidate / entreprise), palette jaune où le jaune est toujours un **fond** — un jaune qui porterait du texte à 4,5:1 ne serait plus jaune —, et 28 couples de contraste mesurés au lieu de 26. **Quatrième réécriture de §18** : la faire d'un seul tenant avec D-044, D-048 et D-050. | R |
| **D-052** | §16, §17.2, §18, §27, §28, §31, §32 | **Comptes entreprise pour publier — la première règle de `V2` qui soit amendée.** Dire d'abord qui l'a décidé : l'étudiante, le 2026-12-21, après que la contradiction lui a été signalée (§0.3, §27, §28, `V2`, et D-050 qui était sa propre décision du 9 décembre). §16 passe de **9 à 10 tables** — et « pas de table `users` » **reste vrai**, `companies` portant le compte d'une **entreprise** ; `jobs.company_id` est **nullable**, les sept offres du catalogue n'ayant pas de propriétaire. §17.2 passe de **8 à 12 endpoints**. §18 prend un **7ᵉ écran** (connexion / inscription) et le 6ᵉ exige désormais une session — **cinquième réécriture de §18**, à faire d'un seul tenant avec D-044, D-048, D-050 et D-051. §27 cesse d'écrire « pas d'authentification » et décrit les **quatre protections**, chacune avec son test : cookie `HttpOnly` + `SameSite=Strict`, changement d'identifiant de session à la connexion, message indifférencié entre adresse inconnue et mot de passe faux, 8 caractères vérifiés côté serveur. **Le point à ne pas rater** : le compte prouve la **propriété** d'une offre, **pas l'identité** d'une société — §31 est donc **réécrite, pas levée**, et l'écran le dit à qui s'inscrit. §32 perd « comptes entreprises » et gagne « vérification de l'entreprise » et « modification d'une offre par son propriétaire ». | R |
---

## Partie B — ordre d'édition, section par section

C'est l'ordre dans lequel travailler : on ouvre une section une fois et on y porte toutes ses
décisions, au lieu de la rouvrir dix fois.

| Section du Word | Décisions à y porter | Nature du travail |
|---|---|---|
| **§4** hypothèses | D-034 | Nuancer H3 : non séparable du bruit d'un CV |
| **§5** périmètres | D-024, D-045 | Le seuil ne s'applique pas au corpus ; l'exception `CVT-01` |
| **§6.2** offres | D-042 | Le piège de `domain: autre` |
| **§7.2** extraction et segmentation | D-027, D-038 | Deux colonnes ; puces `(cid:N)` |
| **§7.6** required / preferred | D-018, D-024 | « apprécié » ; les deux marqueurs ; le seuil des 3 compétences |
| **§9.1** compétences | D-017 | Pas de regroupement des alternatives |
| **§9.3** formation | D-016, D-030, D-042 | Matrice non relue ; mots-clés ; `autre` |
| **§9.5** calibration | D-019 | Quatre bornes |
| **§9.6** score final | D-031, D-032 | τ = 0,85 ; jeu B ; garder l'exemple du jeu A |
| **§10** configuration | D-019, D-026, D-031 | Bornes, grille de τ, valeur retenue |
| **§11** réglage | D-020, D-026, D-029, D-031, D-032 | Étape 4 rétablie ; règles écrites d'avance ; 7 CV |
| **§12** embeddings et LLM | D-014, D-021 | LLM abandonné ; supprimer la comparaison promise |
| **§13** explicabilité | D-041 | Preuves structurées ; score arrondi |
| **§14** conditions | D-014 | Module **abandonné** → perspectives |
| **§15** architecture | D-041 | Python 3.14, écart déclaré |
| **§17.2** API | D-043 | `domain` facultatif ; et le **8ᵉ endpoint** (partie C) |
| **§18** interface | **D-044**, D-043 | **Réécriture complète** : quatre écrans côté candidate |
| **§19** annotation | D-015, D-016, D-025 | Dispositif anti-fuite ; guide non relu |
| **§21** métriques | D-022, D-023, D-033, D-035, D-037 | Effectifs ; liste figée ; sensibilité ; tolérance |
| **§22** extraction | D-037 | Les deux lectures du F1 |
| **§23** ablation | D-033, D-034 | Sensibilité ; lecture de `- normalization` |
| **§24** protocole | D-015, D-036, D-038, D-039 | Anti-fuite ; bug après test ; clôture et gel |
| **§25** reproductibilité | D-035, D-046 | Bruit flottant ; les trois phrases sur les fins de ligne |
| **§26** tests | D-028, D-039, D-043, D-045 | Fixtures ; gel ; « si le même domaine est fourni » |
| **§28** priorités | D-014 | Conditions et LLM hors périmètre, pas en P1 |
| **§29** critères | **D-040** | **Réécrire** : le catalogue entier, quel que soit son effectif |
| **§31** limites | presque toutes | La section la plus longue ; reprendre §31 de la spécification du projet, qui est à jour |
| **§32** perspectives | D-014, D-017, D-044, D-046 | Conditions, LLM, comptes entreprises, pondération par centralité, empreintes normalisées |
| **§34** planning | — | Constater l'avance : intégration et Docker prévus les 12–13, faits le 8 |

**Le plus gros morceau est §31.** Ne pas la réécrire de mémoire : la section §31 de la spécification du projet
est à jour et contient déjà chaque limite avec sa mesure. La recopier et l'adapter au style du
Word est plus sûr et plus rapide que de la reconstruire.

---

## Partie C — écarts à reporter qui ne portent pas de numéro de décision

Ils n'ont pas de « D-xx » parce qu'ils sont nés de l'écriture du code, mais ce sont de vrais
écarts avec le cahier des charges, et un jury qui lit le Word puis le dépôt les verrait.

**Ces écarts ont leur place dans les DEUX documents** (demandé le 2026-12-08) : dans le Word,
**une ligne chacun**, puisque c'est la spécification à jour ; dans le rapport, une section
« Écarts entre la spécification et la réalisation », avec leurs raisons — elle montre qu'on sait
ce qu'on a construit.

| Écart | Section | Ce qu'il faut écrire |
|---|---|---|
| **Un 8ᵉ endpoint**, `GET /api/config` | §17.2 | §17.2 annonce 7 endpoints ; il y en a 8 — **et 12 depuis D-052**. L'écart est assumé parce qu'il **n'ajoute aucune fonction et empêche une duplication** : sans lui, τ et les quatre poids seraient écrits en dur dans le front, donc dans une **seconde source** qui pourrait diverger de `frozen.yaml` — et le jury lirait à l'écran des poids que le moteur n'applique pas. Il ne lit ni n'écrit aucune donnée, et l'application **refuse de démarrer** sans le fichier gelé. |
| **`jobs.source_url` n'est pas créée** | §16 | Le tableau des 9 tables la mentionne ; la migration ne la crée pas. `source_url` ne sert qu'à la traçabilité du corpus (§6.2) et l'application ne visite jamais d'URL (§28) : une colonne d'URL en base serait une invitation. |
| **`cvs.warnings` est ajoutée** (`V5`) | §16 | §16 a été écrite avant qu'on sache que le moteur émet des **avertissements de segmentation**, et avant de mesurer que **6 CV de test sur 12** sont signalés non fiables. Sans la colonne, `POST /api/cvs` les rendrait une fois et `GET /api/cvs/{id}` ne les retrouverait jamais ; les recalculer en Java serait une seconde segmentation. |
| **Une similarité peut accompagner `MISSING`** (`V6`) | §8, §13 | §8 interdit le **crédit partiel** sous τ, pas la **traçabilité de la mesure** : le moteur gelé rend la similarité mesurée (`ci-cd` à 0,2973). L'exemple de §13 omet le champ, ce qui n'est pas une interdiction. Reste refusé ce qui tromperait : une similarité à côté d'`EXACT` ou d'`ALIAS`, et un `SEMANTIC` sans similarité. |
| **`cv_section_reliable` est persisté** (`V7`) | §13, §16 | La réserve « section incertaine » est transportée au niveau de la **compétence** sur le trajet du matching, et persistée pour que `GET /api/matches/{id}` rende la même réponse que le classement. Limite à déclarer : sur ce trajet, le moteur **aplatit** les preuves en chaînes, donc la réserve n'est **pas** rattachable à une preuve précise — elle ne l'est que sur « Mon CV », via `GET /api/cvs/{id}`. |
| **Le CORS n'était écrit nulle part** | §27 | §27 exige « CORS limité au frontend » ; la règle n'existait pas dans le code avant le 2026-12-08. Elle est désormais écrite, limitée à une liste courte et explicite — **jamais** un joker, puisque sans authentification une origine autorisée peut lire et écrire par l'API. À noter : elle n'est **exercée dans aucun des deux modes prévus**, où un relais fait que le navigateur ne voit qu'une seule origine. |
| **La suite complète ne tourne que dans un conteneur** | §25, §26 | **30 des 159 tests Java** exigent PostgreSQL et FastAPI, dont §15 interdit de publier les ports : depuis l'hôte, ils sont inatteignables **par construction**. Le conteneur Maven, branché sur le réseau interne, est donc la **route normale** de la suite complète, et non un secours. |

---

## Ce que ce fichier ne dit pas

Il ne dit pas **comment rédiger le rapport** — c'est un autre travail, et le plan chapitre par
chapitre viendra de l'encadrement. Il ne contient **aucun résultat qui n'ait été mesuré** : tous
les chiffres cités viennent de la spécification du projet §36, de `docs/decisions.md` ou de
`evaluation/results/`. Et il ne remplace pas la relecture du Word : une décision peut toucher une
section que ce tableau n'a pas prévue, parce que le Word dit parfois les choses à un endroit où
la spécification du projet ne les dit pas.

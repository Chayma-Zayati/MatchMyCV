# Journal des décisions — MatchMyCV

Une ligne par décision : **date, décision, raison**. Annoncé par la section 35 du
la spécification du projet. Ne consigner ici que ce qui engage le projet : un choix qu'on pourrait
remettre en cause plus tard et qu'il faudra pouvoir justifier devant l'encadrant ou
le jury.

Les décisions encore **ouvertes** restent dans la section 36 de la spécification du projet ; elles
ne descendent ici qu'une fois tranchées.

---

## 2026-12-15 — l'interface

### D-051 — refonte visuelle : identité d'une maquette, organisation de l'autre

**Demande.** Deux vidéos de maquette, à combiner sans copier ni l'une ni l'autre : l'**identité
visuelle** de la première (« SurLigne », jaune surligneur) et l'**organisation des
fonctionnalités** de la seconde (« Affinité » : une page par fonction, navigation en haut,
pages en deux colonnes).

**Décision.** Les deux références sont appliquées **séparément**, chacune sur ce qu'elle
apporte, et non mélangées écran par écran.

- **Couleur et typographie** : fond crème, encre sombre pour les actions, et un jaune qui est
  toujours un **fond** — surlignage d'un mot du titre, pastille du logo, puce d'une étape — et
  jamais une couleur de texte. Un jaune assez foncé pour porter du texte à 4,5:1 ne serait plus
  un jaune ; c'est la raison technique, et elle est vérifiée par
  `src/test/contrastes.test.ts`, passé de 26 à **28 couples mesurés**.
- **Organisation** : barre de navigation **horizontale** à la place de la barre latérale
  sombre, **deux groupes séparés par un filet** (parcours candidate / espace entreprise,
  D-050), et une **page d'accueil** distincte du dépôt.

**Ce qui change dans le périmètre : un écran, et un seul.** `/` portait le **dépôt du CV** :
la première chose que voyait une personne arrivant sur l'application était une zone de dépôt
de document personnel, avant qu'aucune page n'ait expliqué ce qui en serait fait. L'accueil
prend `/`, le dépôt passe à `/depot`. **Aucun appel d'API n'est ajouté** : l'accueil ne lit
rien et n'appelle rien.

**La contrainte principale de l'accueil est de NE RIEN INVENTER.** Les deux maquettes y
montrent une carte de résultat avec des scores d'exemple (« 94 % », « 92 », « 84 »). Un score
n'existe qu'au regard d'un CV (§9) : en afficher un sur une page qui n'en a aucun serait
montrer une valeur que le moteur n'a jamais calculée. La carte de droite montre donc ce qu'il
y a de vrai à montrer sans CV — **le vocabulaire des quatre étiquettes de §8**, lu dans la
même table que les écrans de résultat. Un test vérifie qu'aucun `%` n'apparaît sur cet écran.

**Architecture.** Douze composants partagés sont extraits, dont trois qui refermaient des
recopies déjà divergentes : `champs.tsx` (onze copies de champ, trois hauteurs et deux rayons
différents), `etiquettes.tsx` (la table de §8 était écrite à trois endroits) et `libelles.ts`
(« internship → Stage » l'était à deux). `Disposition` ne fait plus que composer : la
navigation et le pied de page sont des composants à part.

**Un déplacement de module, pour une raison de test.** `TYPES_OFFRE` et `DOMAINES` passent de
`api/matchmycv.ts` à `api/referentiels.ts`, et sont ré-exportés. Ce sont des **données**, pas
des appels : un test d'écran qui simule le module réseau les perdait, et un composant partagé
qui les lit n'a aucune raison d'être affecté par cette simulation.

**Ce que la refonte ne touche pas.** Aucun fichier hors de `frontend/src/`. Le moteur reste
gelé (D-039), aucun appel d'API n'est modifié, et les règles qui ont une moitié fonctionnelle
sont toutes tenues par les tests qui les gardaient déjà : aucun score sur le catalogue, aucun
retri côté client, rang affiché (D-041), preuves en clair (D-044), aucun champ d'adresse
(§28, D-049), domaine facultatif et « non évaluable » distinct d'un zéro (D-043). **139 tests
Vitest** (134 → 139), `npm run build` vert.

**Complément du 2026-12-15 (soir) — l'illustration animée de l'accueil.** Demande suivante :
rendre l'illustration vivante (carte centrale flottante, cartes satellites en apparition
décalée, barre qui se remplit, pourcentage compté depuis zéro). Fait, et **la règle « aucun
pourcentage sur l'accueil » est remplacée**, pas contournée : elle devient « aucun pourcentage
qui puisse passer pour un résultat ». Les chiffres de l'illustration sont **ceux de l'exemple
de §13 du cahier des charges** — déjà écrits dans la spécification, donc non inventés —, la
carte porte la mention « exemple » **avant** le nombre dans l'ordre du document, et le test
vérifie les deux moitiés. Une phrase de l'accueil affirmant « aucun score n'apparaît sur cette
page » est devenue fausse dans l'opération : corrigée dans le même commit, c'est le défaut de
D-047 repéré à temps. Les animations sont en CSS pour que `prefers-reduced-motion` les
neutralise, `animation-delay` compris ; le compteur lit la même préférence. **146 tests**
(139 → 146).

**Complément du 2026-12-15 — la zone de dépôt, et la barre de progression qui n'en est pas une.**
Demande suivante : survol, glisser-déposer, carte du fichier choisi, barre de progression, coche de
validation. Tout est fait **sauf le pourcentage**, et c'est une mesure qui l'a tranché. Dépôt
complet par l'interface, chronométré sur la pile réelle : **0,059 s**, **0,129 s**, et **0,158 s**
pour le premier dépôt suivant un redémarrage du service `ai` — le modèle étant chargé au démarrage
du conteneur, il n'y a pas de « premier appel lent ». `POST /api/cvs` est de plus une requête
unique : le serveur ne renvoie aucun état d'avancement, et il n'y en a pas à renvoyer. Une barre
graduée aurait donc affiché un nombre **inventé** (§0.2), la faute exacte que D-047 a déjà coûté
une fois. La barre est **indéterminée**, sans `role="progressbar"`, et un test vérifie qu'aucun
chiffre ni aucune durée ne l'accompagne. Conséquence : la phrase « cela prend quelques secondes »
est retirée de l'écran, et §18 en est corrigée — elle n'est pas vraie conteneur sain. La zone est un
`<label htmlFor>` et non un `<div onClick>` : le clic ouvre le sélecteur parce que le navigateur le
fait, et le champ fichier reste la commande atteignable au clavier. **154 tests** (146 → 154).

**Complément du 2026-12-15 — les cinq étapes du traitement.** Demande : une interface de
progression en étapes, « connectée aux véritables réponses du backend », sans pourcentage inventé.
Faite. Ce que le serveur confirme réellement, ce ne sont pas cinq étapes mais **deux groupes** : le
dépôt (`POST /api/cvs` → lecture, compétences, projets et formation) et le classement
(`POST /api/matches` → similarités, rang). À l'intérieur d'un appel, rien n'est transmis. Donc :
les étapes d'un même appel passent « en cours » **ensemble**, les coches ne tombent qu'à la
réponse, elles portent les **effectifs lus dans cette réponse**, et la ligne de progression ne se
colore qu'en sortie d'une étape confirmée (contrôlé par mutation). Aucun minuteur, aucun compteur,
aucun pourcentage. **Écart signalé** : l'étape « analyse des expériences » est renommée « Projets
et formation », le moteur ne tirant rien de la section Expérience — §9 n'a pas de sous-score
d'expérience et le module de conditions est abandonné (D-014). **166 tests** (154 → 166).

**Complément du 2026-12-15 — les résultats animés, et la valeur qui ne bouge pas.** Demande :
compteur sur le score, barre qui se remplit jusqu'au score réel, compétences progressives, style
distinct pour les absentes, cartes en fondu montant, détail dépliable, aucun saut de page. Fait, et
la contrainte « ne jamais modifier artificiellement les valeurs » est tenue par construction : le
compteur (`useCompteur`, extrait de l'illustration) rend **exactement** la cible sur sa dernière
image, et la barre est une animation **CSS** qui finit sur `--decalage`, c'est-à-dire sur la
position que Radix pose déjà pour la valeur reçue — un compteur JavaScript pilotant la largeur
pourrait, lui, s'arrêter sur une valeur approchée. Le dépliant de la carte montre les **pastilles**
et non les preuves, qui restent en clair dans le panneau (D-044 les a sorties d'un popover pour
cette raison même), et ne déclenche **aucun appel**. Deux défauts corrigés au passage : un hook
appelé après une sortie anticipée (règles des hooks, vrai bug), et une recopie de la cible dans
l'état sous `prefers-reduced-motion`. **179 tests** (166 → 179), contrôle par mutation sur le
score de la carte.

**Complément du 2026-12-15 — le catalogue interactif, et le tri refusé.** Demande : apparition
progressive, surélévation au survol, transitions d'ombre, états de bouton cohérents, filtres
immédiats, état vide illustré, « les filtres et le tri doivent rester réellement fonctionnels ».
Tout est fait **sauf le tri** : il n'existe pas, et §18 comme D-049 interdisent de retrier côté
client — un test fournit une liste non triée pour le prouver. Le filtre masque sans réordonner, et
il reste réel. La pièce qui rend le filtrage supportable est la **clé de liste** : fondée sur
l'identifiant de l'offre, elle conserve le nœud d'une offre qui survit au filtre, donc la liste ne
rejoue pas son apparition à chaque frappe. Le premier test de cette propriété **ne discriminait
pas** (l'offre observée était déjà en tête, donc son index ne changeait pas) ; reformulé sur une
offre en deuxième position, puis contrôlé par mutation. Trois boutons restylés à la main passent
désormais par `Button`, où survol, appui et focus sont écrits une fois. L'illustration de l'état
vide est `aria-hidden` : c'est la phrase qui informe, et elle rappelle l'effectif réel.
**183 tests** (179 → 183).

**Complément du 2026-12-15 — la navigation, et la barre latérale qui n'existe plus.** Demande :
indicateur animé de l'entrée courante, transitions douces, micro-animation des icônes, état actif
net, **barre latérale repliable**, tiroir mobile. Les quatre premiers sont faits ; le tiroir mobile
existait déjà depuis la refonte du matin. **La barre latérale, non** : la refonte l'a remplacée par
la barre horizontale, à la demande de l'étudiante, et la rebâtir en silence reviendrait à défaire
sa propre décision — la question lui est posée. L'indicateur est une **barre propre à chaque
entrée**, ouverte par `scale-x` en CSS : un indicateur qui glisse devrait mesurer la position des
liens après chaque changement de route, ce que la consigne « ne pas ralentir le changement de
page » interdit. Il est décoratif ; l'état courant est porté par `aria-current="page"`. Les icônes
ajoutées ne sont jamais seules (WCAG 1.4.1). Deux défauts dans mes propres tests corrigés
(« Mon CV » contenu dans « Déposer mon CV », et la pastille du nombre d'offres dans le nom
accessible de « Classement »). **188 tests** (183 → 188), contrôle par mutation sur l'indicateur.

**Complément du 2026-12-15 — le formulaire de publication, et les tags de compétences refusés.**
Demande : transition de bordure au focus, mise en évidence des champs obligatoires, messages de
validation progressifs, **ajout de compétences sous forme de tags**, **suppression des tags avec
transition**, état de chargement du bouton, succès animé après confirmation réelle du backend, le
tout « sans modifier les règles métier du formulaire ». **Les deux points sur les tags contredisent
cette dernière phrase** : §18.6 et D-050 écrivent « aucune compétence saisie — le moteur les
extrait (§7.6) », et un test le vérifiait déjà. Retirer un tag irait plus loin : ce serait corriger
à la main ce que le moteur a extrait, donc publier une offre qui ne dit plus ce que le moteur en a
compris. Pour corriger une offre, on corrige son **texte**. Les tags animés sont ceux que le moteur
**rend**, et un test vérifie qu'il n'existe ni champ de compétence ni bouton d'ajout ou de retrait.
Trois des cinq autres points étaient **déjà tenus** (libellé du bouton, succès conditionné à la
réponse réelle, message de refus rendu tel quel) et c'est dit plutôt que refait. La transition et
l'astérisque sont écrits **dans `champs.tsx`**, donc sur les quatre écrans : les écrire pour un
seul aurait recréé la divergence refermée le matin même. L'astérisque est visible et reste
`aria-hidden` — `required` porte l'information. **192 tests** (188 → 192), deux contrôles par
mutation (astérisque rendu partout ; décalage des souhaitées remis à zéro). **L'aléa Vitest a
frappé quatre fois de suite sur la suite complète**, cache vidé compris, alors que chaque fichier
passait isolément : la conduite à tenir devient « relancer, et vérifier qu'un fichier seul passe
avant d'enquêter ».

**Réserve.** La refonte intervient après le gel des fonctionnalités du 2026-12-08. Elle est
une demande explicite de l'étudiante et ne porte que sur la présentation — hormis l'accueil,
qui n'ajoute aucune fonction. Le risque est réel et assumé : à cinq jours du rendu, le temps
passé ici ne l'est pas sur le rapport.

## 2026-12-09 — l'interface

### D-050 — le formulaire de publication est écrit, les comptes restent hors périmètre

**Demande.** « Un profil pour utilisateur et un autre pour les sociétés, où les sociétés
remplissent un formulaire des jobs ou de stages qui sera affiché dans catalogue, et les jobs à
tester pour les compétences. »

**Décision.** La demande est coupée en deux, parce que ses deux moitiés n'ont pas le même statut.

1. **Le formulaire de publication est écrit** : `POST /api/jobs` et un sixième écran
   « Publier une opportunité ». **Sans compte**, comme §17.1 l'écrit déjà (« démonstration
   locale »).
2. **Les comptes et les profils sont refusés.** §28 met « authentification, comptes entreprises,
   rôles » hors périmètre M1, §27 justifie l'absence d'authentification par le caractère local du
   MVP, `V2__schema_initial.sql` porte en commentaire « **PAS DE TABLE `users`**, et ce n'est pas
   un oubli », et §0.3 interdit d'ajouter une authentification sans validation. À onze jours du
   rendu, avec le rapport comme plus gros travail restant, ouvrir ce chantier — table, hachage,
   rôles, session, filtrage par propriétaire sur sept endpoints, tests de sécurité — serait le
   risque le plus mal placé du projet.

**Pourquoi le formulaire, lui, ne rouvre rien.** Il **referme un écart** : §28 le classe en
**P0** (« publication par formulaire »), §17.1 en fait le **parcours 4**, et la rédaction
d'origine de §18 portait une page « Publier une opportunité ». Surtout, §17.2 **comptait déjà**
`POST /api/jobs` parmi ses sept endpoints — et il n'existait pas. **Deux textes du dépôt
l'affirmaient à tort** : §17.2 dans sa liste, et D-044 (« `POST /api/jobs` existe dans le
backend mais le front ne l'appelle pas »). Seuls six endpoints étaient écrits. L'écrire rend
§17.2 **vraie** au lieu d'ajouter une fonction.

**Trois champs n'existent pas, et chacun pour une raison mesurable.**
- **Aucun identifiant d'offre** : le serveur le génère (`JOB-1xx`, à partir de 101). C'est la
  **seule protection possible sans comptes** : l'upsert étant idempotent, un identifiant reçu
  permettrait de publier sous `JOB-103` et d'**écraser** l'offre d'une autre entreprise. Un test
  vérifie la **forme** du record — un champ d'identifiant ajouté un jour ferait échouer le test
  avant que le trou ne soit exploitable.
- **Aucune origine** : forcée à `PUBLISHED`. **R12 devient structurel** — aucune requête HTTP ne
  peut poser une offre `CORPUS` en base, donc le cloisonnement ne dépend plus d'une validation
  qu'on pourrait oublier.
- **Aucune adresse** : D-049, inchangé.

**Aucune compétence n'est saisie non plus**, et c'est le cœur du volet « les jobs à tester pour
les compétences » : le moteur les **extrait** du texte (§7.6). Les faire saisir ferait du
formulaire une seconde source, et la même offre serait décrite différemment selon qu'elle vient
du script ou du formulaire.

**Un seul endroit écrit une offre.** `PublicationService` est extrait de `ChargeurCatalogue`,
qui délègue désormais et ne garde que ce qui lui est propre : lire un fichier et refuser une
offre du corpus. Deux upserts concurrents, c'est le « deux implémentations, deux résultats » que
§15 interdit — même raison qui avait fait regrouper les charges utiles du moteur dans
`match/Payloads.java`. Le test du chargeur reçoit un **vrai** `PublicationService` branché sur
les mêmes simulacres : simuler la délégation aurait vidé ses sept assertions.

**Le refus est une fonction, pas une panne.** Une offre dont le moteur extrait moins de trois
compétences est refusée en **422**, avec **son** message. Vérifié en vrai sur un texte de chef de
projet : « ne nomme que 0 compétence(s) reconnue(s) […] décrit probablement un poste en termes de
missions ou d'architecture plutôt qu'en nommant des technologies ». Sans ce refus, l'offre
recevrait `S_skills = 0` pour tout le monde et figurerait au classement sans qu'aucun score ne
veuille dire quoi que ce soit.

**Après succès, l'écran montre ce que le moteur a compris** — compétences requises avant
souhaitées. C'est la contrepartie du refus et le seul moyen de corriger une annonce mal rédigée ;
la réponse de `POST /api/jobs` étant déjà l'offre que le catalogue rendra, il n'y a **aucun
second appel** (même raison que D-044 pour le panneau de détail).

**Mesuré** : **135 tests Java** (109 → 135), **130 tests Vitest** (118 → 130), build vert,
`test_gel_moteur.py` passe — le moteur n'est pas touché (D-039). Vérifié **en vrai** contre la
pile : 201 et `JOB-108` généré avec 5 compétences extraites, 422 sur une offre pauvre, 400 sur
`fullstak` en nommant les douze valeurs, route `/publier` servie. L'offre d'essai a été retirée
de la base ensuite.

**Observation à garder pour la soutenance**, constatée sur ce passage et **non supposée** : le
texte d'essai contenait « Docker est apprécié », et le moteur gelé a classé **les cinq**
compétences en `PREFERRED`, pas seulement Docker. Le marqueur agit donc sur le segment et non sur
la seule compétence qui le porte. Ce n'est pas un défaut introduit ici — le moteur est gelé
(D-039) — mais c'est à savoir avant de rédiger une offre de démonstration, et cela éclaire la
limite de §31 sur la distinction `required` / `preferred` « peu éprouvée » : 8 offres du corpus
seulement portent un marqueur `preferred`.

### D-049 — un filtre sur le Catalogue, et sur lui seul ; pas de lien d'inscription

**Décision.** Le Catalogue (D-048) porte un filtre — recherche libre, type d'opportunité,
domaine — qui agit **uniquement sur cet écran**. Le classement n'en reçoit aucun, ce que D-044
avait déjà tranché et que D-040 exige : le classement montre le catalogue **entier**. La demande
d'un **lien d'inscription** sur chaque offre est **refusée**, et c'est le point qui engage.

**Raison du filtre.** Il n'ajoute aucune fonction au produit et ne touche pas le serveur :
`GET /api/jobs` rend la liste, le tri reste celui de l'API, et le filtre ne fait que **masquer**
des lignes. Un écran de consultation sans moyen de chercher est inutilisable dès que le
catalogue grandit — et il grandira hors M1 (§32). Trois règles sont **testées** plutôt que
promises : filtrer ne **réordonne** pas (un filtre écrit avec un tri serait la seconde
implémentation du classement que §15 interdit, et la mutation le confirme : un `sort` glissé
dans la fonction fait échouer le test d'ordre), le filtre n'introduit **aucun pourcentage**, et
un filtre qui ne laisse rien passer **le dit** en rappelant l'effectif réel du catalogue — sans
quoi une liste vide se lirait comme « l'application ne contient rien ».

**Raison du refus du lien.** Ce n'est pas un choix de périmètre, c'est **l'absence de la
donnée**, mesurée : les **sept** graines de `database/seeds/jobs/` portent `source_url: null`, et
la table `jobs` **n'a aucune colonne d'adresse** (`id`, `external_id`, `title`, `company`,
`description`, `offer_type`, `domain`, `location`, `origin`, `created_at`, `embedding`). L'ajouter
ne serait pas un petit travail d'affichage mais une infraction à quatre endroits : §28 met l'URL
d'offre **hors périmètre M1**, §29 pose « publication sans URL · aucune récupération depuis une
URL » en **critère d'acceptation**, §6.2 réserve `source_url` à la **traçabilité du corpus** —
jamais à l'application —, et trois tests de `ContratTypeScriptTest` échouent sur la seule
**chaîne** « url » dans `types.ts`, ce qui a déjà été constaté le 2026-12-07 sur un simple
commentaire. Le besoin reste légitime et il est déjà écrit en **perspective** (§32, « analyse
d'une offre à partir de son URL ») avec sa raison d'être reportée : structures web variées, pages
dynamiques, contraintes d'accès.

**Ce que cela coûte à la démonstration** : une offre du catalogue ne renvoie nulle part. C'est
cohérent avec ce que l'outil est — une aide au candidat pour **comprendre** une correspondance,
pas un agrégateur d'annonces (§31, dernière clause).

**Mesuré** : 118 tests Vitest (112 → 118), `npm run build` vert, le serveur et la base
**inchangés**, aucune migration.

### D-048 — un cinquième écran, « Catalogue », qui s'ouvre sans CV

**Décision.** Ajouter une route `/offres` qui liste les offres publiées dans l'application, par
`GET /api/jobs`, **sans exiger de CV**. §18 est donc portée à **cinq écrans** plus la vue
« Mon CV ». Aucun score n'y figure, et aucun ne pourra y figurer : un score n'existe qu'au
regard d'un CV (§9).

**Demande.** L'étudiante, le 2026-12-09 : « il y a une page où je vois toutes les offres
disponibles sur l'app ». Le besoin est réel et il n'était pas couvert : le classement montre bien
le catalogue **entier** — D-040 l'exige — mais seulement **après** le dépôt d'un CV. Rien ne
permettait de voir ce que l'application contient avant d'y déposer un document personnel.

**Ce que la décision coûte, et pourquoi elle a quand même été prise.** Elle rouvre §18 une
seconde fois après D-044, et elle contredit le gel des fonctionnalités du 2026-12-08. Les deux
points ont été signalés **avant** d'écrire une ligne, avec les deux autres issues possibles — ne
rien ajouter, ou glisser une liste compacte sur l'écran de dépôt — et l'étudiante a choisi
l'écran. C'est sa décision, et elle est tracée ici pour cette raison.

Trois choses rendent le coût faible : **le serveur ne change pas** (`GET /api/jobs` existait
depuis le jour 3 du backend, c'est le front qui ne l'appelait pas), aucune migration n'est
nécessaire, et l'écran est en **lecture seule**. Aucune fonction du côté entreprise ne revient :
`POST /api/jobs` reste hors du front (D-014, D-044).

**Quatre règles que cet écran ne pouvait pas enfreindre, et qui sont testées.**

1. **Aucun score, aucun pourcentage.** Un test vérifie que le caractère `%` n'apparaît nulle
   part dans l'écran. En afficher un — même un « 0 % » — serait inventer une valeur que le
   moteur n'a pas calculée, la même faute que D-043 évite entre un zéro mesuré et une absence
   d'information.
2. **L'ordre de l'API est respecté, jamais retrié côté client** (§15). Le test fournit une liste
   volontairement ni alphabétique ni ordonnée par identifiant : avec des données déjà triées, il
   passerait quoi qu'il arrive.
3. **Aucune adresse, aucun lien** (§28) : un test cherche `a[href^="http"]` et la chaîne `http`
   dans le rendu.
4. **Aucune offre du corpus** (R12) : `GET /api/jobs` ne rend que l'origine `PUBLISHED`, et le
   cloisonnement est un **refus côté serveur**, pas un filtre d'affichage.

**UN TROU TROUVÉ DANS LE TEST DE CONTRAT, et c'est le gain inattendu de la journée.**
`ContratTypeScriptTest` — la contrepartie de D-044 — ne parcourait que **sa propre table** de
correspondances. Les deux interfaces ajoutées pour cet écran (`Offre`, `CompetenceOffre`)
auraient donc été la **seule couche du contrat que rien ne vérifie**, précisément ce que D-044
voulait empêcher. Un test est ajouté : **toute** interface déclarée dans `types.ts` doit avoir
un `record` Java en face, sinon la suite échoue en la nommant. **Contrôlé par mutation** :
l'entrée `Offre` retirée comme un oubli, le test tombe et nomme l'interface ; fichier restauré.

C'est la **même famille** que le garde-fou d'image périmée du 2026-12-07 : un contrôle qui ne
voit que ce qu'on lui déclare ne peut pas détecter ce qu'on a **oublié** de lui déclarer.

**Un second test a eu raison contre moi.** Le commentaire que j'avais écrit dans `types.ts`
mentionnait littéralement le nom de la colonne d'adresse du corpus, pour expliquer qu'elle
n'existe pas. `ContratTypeScriptTest` cherche cette chaîne dans le **fichier**, commentaires
compris, et a donc échoué — à juste titre : un champ d'adresse commence souvent par être
mentionné. Commentaire reformulé sans le mot.

**Mesuré** : **112 tests Vitest** (103 → 112), **109 tests Java** (108 → 109), `npm run build`
vert, route `/offres` servie en 200 depuis l'image reconstruite, les 7 offres affichées.

---

## 2026-12-09 — l'interface

### D-047 — l'interface disait « votre CV entier comparé à l'offre entière », et c'était faux

**Décision.** Corriger le texte de l'interface, et seulement le texte : la description du
sous-score « Profil global » devient « ressemblance d'ensemble entre le **début** de votre CV et
le début de l'offre. Le modèle ne lit qu'environ les **128 premiers mots** de chaque texte : ce
sous-score donne une tendance générale, pas une comparaison complète. C'est pour cela qu'il pèse
peu. » Une phrase est ajoutée sur l'échelle, et un sous-score **calibré** exactement égal à 1
porte la mention « **100 % (maximum de l'échelle)** » dans les vues de détail.

**Ce qui s'est passé.** L'étudiante a déposé un vrai CV dans l'application et a vu « Similarité
globale **100 %** ». Le nombre est **juste** — la calibration de §9.5 plafonne tout cosinus brut
supérieur à `b_global = 0,5596` — mais son objection l'était aussi : « l'utilisateur ne peut pas
comprendre ça ». En cherchant comment mieux l'expliquer à l'écran, on a trouvé **pire
qu'obscur** : la seule phrase qui l'expliquait affirmait que le moteur compare les textes
**entiers**, alors que §31 mesure depuis le 2026-12-05 qu'il tronque à **128 tokens** en silence
(25 à 31 % d'un CV encodé, 30 offres sur 30 tronquées). **L'interface affirmait au jury le
contraire de ce que le rapport écrit, et aucun test ne tombait.**

**Ce que ce n'est pas.** Ce n'est **pas** un cas de **D-036** : D-036 encadre un bug du **moteur**
découvert après l'exécution sur le test, et décide s'il faut relancer l'évaluation. Ici rien du
moteur ne change, aucun score ne bouge, aucune métrique n'est recalculée — seul un texte
d'interface est corrigé. Ce n'est **pas** une fonctionnalité non plus, donc le gel du 2026-12-08
ne s'y oppose pas : c'est une correction de bug, et le bug est que l'application **mentait sur ce
qu'elle fait**.

**Deux choix dans la mise en œuvre, à assumer.**

1. **La mention de plafond vaut pour `S_projects` AUSSI, pas seulement pour `S_global`.** La
   consigne ne nommait que `S_global`, mais §9.2 passe par le même `cal()` : un `S_projects` à 1
   est donc tout autant un plafond d'échelle. Ne nommer que l'un des deux aurait laissé croire
   que l'autre est une vraie valeur. À l'inverse, `S_skills` et `S_education` n'y ont **pas**
   droit : un `skills` à 1 veut dire que toutes les compétences demandées sont là, un
   `education` à 1 que les domaines coïncident (§9.3) — ce sont des **mesures**, et les nommer
   « maximum » serait la faute symétrique de celle que **D-043** évite entre un zéro mesuré et
   une absence d'information.
2. **Le journal n'est pas réécrit.** La même formulation figure dans **D-019**
   (« un CV entier face à une offre entière ») et **D-031** (« qui comparent des textes
   entiers »), tous deux écrits **avant** la découverte du 2026-12-05. Ce sont des traces datées
   de ce qu'on croyait alors : les corriger après coup effacerait précisément ce que le journal
   sert à montrer. La présente entrée dit comment les lire. En revanche la spécification du projet est la
   spécification **en vigueur** : §9.6 et §31 sont corrigées, en signalant la correction.

**Garde-fou.** `DepotCv.test.tsx` échoue si « cv entier », « offre entière » ou « textes
entiers » réapparaît dans cette fenêtre, et vérifie que « 128 premiers mots » y est. Le contrôle
porte sur le **mot**, pas sur la phrase entière : une reformulation reste permise, pas celle qui
réaffirmerait la comparaison complète. **Contrôlé par mutation** : la phrase fausse remise, le
test échoue en citant `cv entier`. `BarresSousScores.test.tsx` (7 tests) vérifie les deux moitiés
de la règle du plafond, dont la plus importante — qu'un `education` à 1 ne la porte **pas** — et
qu'un 0,9996, qui s'affiche pourtant « 100 % » par l'arrondi de §9.6, ne la porte pas non plus.

**Pour le rapport.** L'épisode a sa place dans « menaces à la validité et outillage », à côté du
garde-fou d'image périmée : **une limite écrite dans le rapport n'empêche pas l'interface
d'affirmer le contraire**, et seul un test l'empêche. C'est la même famille de silence, trouvée
cette fois par un utilisateur qui regardait l'écran — pas par une mesure.

---

## 2026-12-08 — la démonstration

### D-046 — les fins de ligne des deux fichiers gelés sont corrigées dans `.gitattributes`, pas dans `frozen.yaml`

**Décision.** `ai-engine/data/skills.yaml` et `ai-engine/data/education_domains.yaml` sont fixés
en **CRLF** à la sortie du dépôt (`.gitattributes`, `text eol=crlf`), à contre-courant de la
règle `*.yaml text eol=lf` qui vaut pour tout le reste. `config/frozen.yaml` n'est **pas**
modifié.

**Ce qui s'est passé.** L'essai de clone neuf du 2026-12-08 a échoué : dans un clone propre,
`docker compose up` s'arrête, le service `ai` refusant de démarrer sur
« Un fichier de données a changé depuis le gel de la configuration ». **Le garde-fou faisait
exactement son travail** ; ce sont les octets qui différaient. Cause mesurée : dans la copie de
travail où le gel a eu lieu, ces deux fichiers sont en CRLF (431 et 120 fins de ligne), donc les
empreintes de `frozen.yaml` décrivent des octets CRLF ; la règle `*.yaml text eol=lf`, ajoutée
**après** le gel (2026-12-05), les fait sortir en LF à tout nouveau clone. Même contenu, autres
octets, autre SHA-256.

**Pourquoi là et pas ailleurs.** Les deux autres issues sont fermées :

- `matching_engine/config.py` hache les **octets bruts** (ligne 148) et il est **gelé** au tag
  `eval-test-v2` (D-039). On n'y touche pas, même pour une normalisation juste en soi. À noter :
  `test_gel_moteur.py`, écrit plus tard, normalise **déjà** les fins de ligne — la leçon avait
  été apprise, mais après l'écriture de `config.py`.
- Réécrire les deux empreintes de `frozen.yaml` modifierait le fichier gelé **après**
  l'évaluation. Et ce serait faux au fond : ces empreintes **attestent des octets que
  l'évaluation a réellement lus**. Les remplacer ferait dire à l'attestation autre chose que ce
  qui s'est passé.

**Ce que la décision obtient**, et c'est la raison de fond : toute machine, quel que soit son
système, retrouve par un simple `git checkout` les octets **exacts** sur lesquels le moteur a été
évalué. C'est la reproductibilité de §25, et non un contournement du garde-fou — celui-ci reste
armé, et il vérifie désormais quelque chose de vrai partout. Vérifié : le clone reconstruit rend
le **même classement aux mêmes pourcentages** que le dépôt d'origine.

**Décision confirmée le 2026-12-08** : on ne regèle pas `frozen.yaml`. **Les trois phrases à
écrire au rapport**, dans la partie reproductibilité, où c'est un bon exemple plutôt qu'un aveu —
le garde-fou a prouvé son utilité sur un cas réel :

1. Le gel a été fait sous Windows, et les empreintes portent sur les octets **CRLF**
   effectivement lus.
2. Un `.gitattributes` ajouté plus tard livrait ces fichiers en **LF** sur un clone neuf, et le
   garde-fou l'a **détecté**.
3. Plutôt que de modifier l'attestation, c'est la **livraison** qui a été corrigée, pour
   restituer les octets d'origine.

**Ce que la décision coûte.** Deux fichiers de données en CRLF au milieu d'un dépôt en LF est une
bizarrerie, et c'est le prix d'une empreinte prise sur des octets non normalisés. À écrire dans
les limites (§31). Elle est tenue par `ai-engine/tests/test_fins_de_ligne_gelees.py`, qui
contrôle **deux** choses et non une : que la règle Git est posée (`git check-attr` — l'intention)
et que les octets sur le disque la respectent (le fait). Une règle juste sur un fichier jamais
recoché laisserait passer précisément le cas qui a échoué.

### D-045 — un seul CV de test entre dans `demo/`, pour rendre le badge visible

**Décision.** `dataset/cvs/test/CVT-01.pdf` est copié dans `demo/` sous le nom
`CV-demo-section-incertaine.pdf`. C'est le **seul** `CVT-*` autorisé dans ce dossier ;
`ai-engine/tests/test_demo.py` le nomme explicitement, vérifie qu'il est identique à
l'octet à son original, et refuse tout autre CV de test — contrôle fait sur le
**contenu** des fichiers, pas sur leurs noms, donc un `CVT-*` renommé ne passe pas.
`demo/README.md` déclare son découpage et dit que **ses scores sont ceux de
l'évaluation**.

**Raison — et c'est une mesure, pas une préférence.** Le badge « section incertaine »
est l'un des meilleurs arguments d'explicabilité du projet, et il était **invisible**
avec les trois seuls CV de développement : `SYN-07`, la mise en page sur deux colonnes,
rend 11 compétences, 2 projets, 1 formation et **aucun** avertissement. L'inventaire du
2026-12-08 sur les douze CV de test donne le reste :

| | CV concernés |
|---|---|
| avertissement **au niveau du CV** | 6 sur 12 : `CVT-01`, `05`, `06`, `07`, `10`, `12` |
| au moins une preuve à `section_fiable = false`, donc **badge par compétence** | **1 sur 12 : `CVT-01`** (`java`, `sql`, `javascript`, `python`) |

Les deux proposées à la discussion ne conviennent pas : **`CVT-03` ne porte aucun
avertissement du tout**, et `CVT-10` en porte deux au niveau du CV mais **aucune preuve
douteuse**, donc ne montre pas le badge. Seul `CVT-01` le montre. Il apporte deux
limites de §31 en prime : mise en page **mixte** (le cas que D-028 a dû couvrir en plus
des deux colonnes) et **0 projet détecté**, donc `S_projects = 0`.

**Pourquoi ce n'est pas une infraction à §24.** L'anti-fuite interdit de **régler** sur
le test : enrichir `skills.yaml`, créer un alias, choisir τ, les poids ou les bornes,
modifier une règle, ou regarder des résultats avant le gel. Ici l'évaluation est
**close** (D-039), le moteur est gelé au tag `eval-test-v2`, son chargement vérifie les
empreintes de ses données, et afficher ce CV ne modifie **aucune** de ces choses.
Afficher un résultat n'est pas régler. La lecture des douze PDF pour cet inventaire est
passée par `split.unlock_test` avec sa raison, donc elle est tracée dans le journal
d'accès.

**Ce que la décision coûte.** Une exception à une règle simple — « les `CVT-*` ne
servent pas à la démonstration » — et une exception s'élargit si on la laisse sans
garde-fou. D'où la forme retenue : **un fichier nommé**, pas un motif ; un test qui
échoue si un second apparaît ; et un contrôle par contenu, pour que renommer ne suffise
pas. L'alternative écartée était de montrer le badge en vidéo ou par une capture dans
le rapport : c'est moins convaincant en direct, et une capture ne se vérifie pas.

---

## 2026-12-06 — le front end

### D-044 — D-014 réduisait le périmètre, pas la surface : quatre écrans, tous côté candidate

**Décision.** L'interface compte **quatre écrans** — dépôt du CV, classement, détail
d'une offre en panneau latéral, analyse d'une offre collée — plus une vue « Mon CV ».
**Tous relèvent du parcours candidate.** Restent hors périmètre, et ce sont des
perspectives (§32) : l'authentification, les comptes, l'espace entreprise et la
publication d'offres.

**Raison.** Trois textes du dépôt ne disaient pas la même chose, et un lecteur du
rapport qui les compare trouverait trois périmètres sans explication :

| Source | Ce qu'elle dit |
|---|---|
| §18 de la spécification du projet | **4 pages**, dont « Publier une opportunité » (formulaire entreprise) |
| D-014 | réduction à **1 page**, publication par script, côté entreprise abandonné |
| L'application | **4 écrans, tous côté candidate**, aucune publication |

D-014 réduisait le **périmètre fonctionnel** — un seul type d'utilisateur — et non la
**qualité** ni la surface : la contribution notée est le moteur et son évaluation, et
trois jours de front ne suffisaient pas pour deux parcours complets. La contrainte qui
imposait « une seule page » était le temps, et elle est levée : les jours 1, 2 et 3 du
backend ont été faits les 5 et 6 décembre, soit près de deux jours d'avance sur
l'échéance du 20.

Ce que la décision ne change pas : **aucune fonction du côté entreprise ne revient**.
`POST /api/jobs` existe dans le backend (§17.2) mais le front ne l'appelle pas, et le
catalogue se charge par script. Ajouter des écrans au parcours candidate n'est pas
rouvrir le périmètre de D-014, c'est en soigner la part retenue — et l'écran qui en
profite le plus est celui du détail, qui montre les étiquettes et les preuves,
c'est-à-dire le cœur scientifique du projet.

**Trois choix techniques tranchés avec elle**, parce que §0.3 interdit d'ajouter une
dépendance en silence :

- **`react-router-dom` retenu** : les quatre écrans ont une URL, donc le bouton
  « retour » du navigateur fonctionne et un lien direct vers une offre s'ouvre.
- **`@tanstack/react-query` écarté** : pour sept appels, deux ou trois `hooks` écrits à
  la main suffisent, et c'est une dépendance de moins à figer dans `package-lock.json`
  (§25).
- **Types TypeScript écrits à la main**, en miroir des DTO Java, plutôt que générés
  depuis `springdoc-openapi` : même arbitrage que `AiContracts.java` face à
  `schemas.py`, avec un test de contrat côté Java comme garde-fou (parade R9).

**Deux choix d'interface qui engagent plus qu'ils n'en ont l'air :**

1. **Les preuves sont écrites en clair sous chaque compétence**, pas dans un popover au
   survol. Une preuve qu'il faut survoler est invisible à la projection et dans la
   vidéo, or c'est la démonstration même de l'explicabilité ; et elle est accessible
   par construction, sans dépendre d'un déclencheur au focus.
2. **Le panneau de détail ne fait aucun second appel** : `POST /api/matches` rend déjà,
   pour chaque offre, les sous-scores, les étiquettes et les preuves. Un second appel
   avec `jobId` pourrait rendre des valeurs à 1e-6 près des premières (D-035,
   composition des lots d'encodage), donc **la carte et son panneau afficheraient deux
   nombres différents pour la même offre**. L'appel avec `jobId` sert uniquement au
   lien direct ouvert sans passer par le classement.

**Et une suppression** : pas de filtres type ni domaine sur le classement. Avec sept
offres ils n'apportent rien, et ils entrent en tension avec D-040, qui exige que le
catalogue **entier** soit classé. Perspective si le catalogue grandit.

Plan complet : `docs/architecture/plan-frontend.md`.

### À reporter dans le cahier des charges

§18 « Interface (4 pages) » décrit encore la page « Publier une opportunité ». À
reformuler en quatre écrans du parcours candidate, semaine du 14 au 20 décembre, avec
les autres reports de D-014 à D-044.

---

## 2026-12-06 — l'enveloppe REST

### D-043 — `/api/analyses` reçoit un domaine facultatif, et §26 est reformulée

**Le problème, trouvé en écrivant le contrôle d'identité.** La §26 exigeait qu'« un texte
collé et la même offre enregistrée donnent exactement le même score ». Cette égalité était
**inatteignable**, et pas par maladresse d'implémentation : la §17.2 fixait le corps de
`POST /api/analyses` à `{cvId, jobText}`, un texte collé ne portait donc **aucun domaine**, et
la §9.3 fait alors `S_education = 0` — ce qu'elle qualifie elle-même de comportement prévu.
Dès que l'offre a un domaine et le CV une formation reconnue, trois sous-scores sur quatre
coïncidaient et le quatrième ne **pouvait** pas. Deux exigences du cahier des charges se
contredisaient.

**Décision.** `POST /api/analyses` accepte un champ `domain` **facultatif**, l'une des douze
valeurs de `job.schema.json`. Et la §26 est reformulée : « même score **si le même domaine est
fourni** ».

- **Avec le domaine** : l'identité est **exacte**. Mesuré le 2026-12-06 sur `JOB-103` — score,
  quatre sous-scores et étiquettes identiques à 10⁻⁶ près (tolérance D-035, les deux parcours
  ne soumettant pas les mêmes lots d'encodage).
- **Sans le domaine** : `S_education` vaut 0 comme avant, mais la réponse porte
  `educationEvaluable = false`, et l'interface affiche « **non évaluable : domaine non
  précisé** » au lieu d'un zéro.

**Pourquoi cette distinction est le cœur de la décision, et pas un détail d'affichage.** Un
**vrai** zéro de `S_education` existe : celui du domaine `autre`, dont la colonne vaut 0,0 pour
les sept domaines de formation (D-042). Confondre les deux ferait passer une **absence
d'information** pour une **mesure** — exactement le genre de confusion que l'explicabilité du
projet est censée empêcher. Les deux cas sont donc distingués dans la réponse, et un test
vérifie que `JOB-101` (domaine `autre`) se déclare bien `educationEvaluable = true` avec un
sous-score nul.

**Pourquoi facultatif et non obligatoire.** L'exiger forcerait la candidate à deviner le
classement d'une offre qu'elle vient de trouver. Une valeur devinée vaut moins qu'une absence
déclarée : la première se mélange aux mesures, la seconde s'annonce.

**Pourquoi le domaine est validé et non accepté tel quel.** Le moteur rend `S_education = 0`
pour un domaine **inconnu** exactement comme pour un domaine **absent**. Sans validation, une
faute de frappe (« fullstak ») passerait donc pour une mesure, et c'est précisément la
confusion qu'on vient d'écarter. Les douze valeurs sont recopiées dans
`backend/.../job/DomainesOffre.java` et **comparées au schéma par un test** — même discipline
que la table `skills` face à `skills.yaml`.

**La fixture de §26 ne convenait pas, et c'est une seconde correction.** §26 désignait
`ai-engine/tests/fixtures/pasted_offers/avidea_qa_automatisation.txt` ↔ `JOB-103.json`. Or
cette fixture porte une ligne de bandeau — « AVIDEA - Tunis, Tunisie » — que la §6.2 fait
retirer d'une description enregistrée. Comparer les deux comparerait donc **deux textes
différents**, et §17.1 ne promet l'identité que pour le **même** texte ; un écart n'aurait rien
prouvé d'autre que cette différence. Le contrôle utilise désormais
`backend/src/test/resources/offres-collees/avidea_qa_automatisation.txt`, sans bandeau, et un
test vérifie que ce fichier est **au caractère près** `title` + `description` de `JOB-103` —
sinon la fixture pourrait dériver et retendre le même piège en silence.

**Ce que cette décision ne change pas.** Ni le moteur, ni la configuration, ni
`education_domains.yaml` — tous gelés (D-039). Le champ est transporté jusqu'à `JobPayload`,
qui le portait **déjà** : `/ai/match` acceptait un domaine depuis le premier jour, c'est
l'enveloppe REST qui n'avait pas de quoi le lui donner.

---

## 2026-12-06 — le catalogue de démonstration

### D-042 — `JOB-101` garde `domain: autre`, et c'est la lecture honnête de son texte

**Décision.** L'offre `JOB-101` (Oxahost, « Agents de Support Technique (Niveau I) »)
**reste classée `autre`**, bien que §36 signale cette valeur comme un piège : dans
`education_domains.yaml`, la colonne `autre` vaut 0,0 pour les sept domaines de formation,
donc **tout candidat obtiendra `S_education = 0` sur cette offre**, quel que soit son
profil.

**Raison, tirée du texte de l'offre et non de son effet sur le score.** Les douze valeurs de
`domain` sont `backend`, `frontend`, `fullstack`, `data`, `ia`, `cybersecurite`, `mobile`,
`devops`, `genie-logiciel`, `reseaux`, `embarque`, `autre`. Aucune ne décrit honnêtement ce
poste :

- Les trois domaines de développement web sont écartés parce que **le poste n'est pas un
  poste de développement**. Les cinq missions énumérées sont du support : accompagner par
  ticket, téléphone ou prise en main à distance, diagnostiquer des incidents, rédiger de la
  documentation, conseiller les clients. HTML, PHP et MySQL y sont explicitement des
  « notions de base », pas le travail.
- `devops` est écarté parce que l'offre ne nomme ni intégration continue, ni conteneurs, ni
  infrastructure as code — rien de ce qui fait ce domaine.
- `reseaux` était le candidat le plus sérieux, et c'est celui que j'ai écarté le plus
  délibérément : l'offre ne demande **aucune compétence réseau**. Ni TCP/IP, ni routage, ni
  pare-feu, ni télécoms. Ce qu'elle nomme, ce sont trois systèmes d'exploitation et trois
  CMS. Le mot « réseaux » n'apparaît que dans la ligne de formation admise (« diplôme en
  informatique, réseaux, systèmes, développement web ou tout domaine équivalent »), c'est-à-dire
  dans une liste d'équivalences **larges**, ce qui est l'inverse d'une spécialité exigée.
  Classer l'offre `reseaux` affirmerait une spécialité que l'offre ne demande pas.

`autre` n'est donc pas choisi **par commodité**, ce que §36 interdit : c'est la seule valeur
exacte. L'offre est à cheval sur trois familles (web, systèmes, relation client) et sur
aucune en particulier — exactement le cas que §31 déclare déjà comme une faiblesse du modèle
« un domaine par offre », qui ne peut pas exprimer les cas à cheval.

**Conséquence assumée, et retournée en argument de démonstration.** `S_education = 0` pour
tous les candidats sur cette offre, avec son étiquette affichée. C'est un bon moment de
démonstration plutôt qu'un défaut à cacher : le système dit honnêtement « domaine de l'offre
non rattaché » au lieu d'inventer une correspondance, et l'effet reste borné — `S_education`
pèse **0,05** dans le jeu de poids gelé B (D-032), pas 0,10. À dire au jury avec la limite
de §31 sur la matrice non relue (D-016).

**Ce que cette décision ne fait pas.** Elle ne touche ni le moteur, ni la configuration, ni
`education_domains.yaml` — tous gelés (D-039). Le catalogue de démonstration n'est ni le
moteur ni des données d'évaluation : il était donc modifiable, et c'est le contenu de
l'offre qui a décidé qu'on ne le modifierait pas.

---

## 2026-12-05 — l'enveloppe FastAPI (jour 1 du plan, avancé d'un jour)

### D-041 — Quatre choix de l'enveloppe FastAPI, dont trois écarts avec le plan

Le plan du backend a été écrit le 5 décembre, avant d'avoir lu le code du moteur gelé.
Son exécution a fait apparaître quatre points qu'il fixait mal ou pas du tout. Aucun ne
touche le moteur (D-039) : ce sont des choix d'**enveloppe**, et c'est précisément la
règle que le plan posait — « si un comportement du moteur gêne l'intégration, on adapte
l'enveloppe ».

**1. Les preuves sont transportées STRUCTURÉES, pas mises en forme.** Le plan donnait pour
`/ai/extract-cv` un champ `evidence` fait de chaînes déjà rédigées (« Projet : Gestion de
stock »). C'est insuffisant : `/ai/match` doit reconstruire les objets du moteur à partir
de ce JSON, et une preuve déjà mise en forme ne peut plus l'être correctement une seconde
fois — le préfixe de section apparaîtrait deux fois, et surtout la réserve « section
incertaine » serait perdue, donc une section incertaine serait affichée comme certaine, ce
que la section 13 interdit. Le contrat porte donc les six champs de `skills.Preuve`, ce qui
rend le trajet extraction → base → matching **sans perte** et s'enregistre tel quel dans la
colonne JSONB que la section 16 prévoit. À noter honnêtement : les preuves ne changent
**aucun score**. Elles décident de l'étiquette `EXACT` contre `ALIAS`, qui valent toutes
deux mᵢ = 1 (section 8). Le transport fidèle protège l'explication, pas le chiffre.

**2. L'image Docker utilise Python 3.14, là où la section 15 annonce Python 3.11.** C'est
la version qui a produit les résultats du rapport (`environment.python: 3.14.0` dans
`config/frozen.yaml`) et pour laquelle `requirements.txt` est épinglé. Faire tourner la
démonstration sur un autre interpréteur que celui de l'évaluation ajouterait une source
d'écart sans aucun bénéfice, alors que la reproductibilité est exactement ce que le gel
protège. Écart à signaler au rapport.

**3. `torch` est installé depuis l'index CPU de PyTorch.** La **version** reste 2.11.0,
celle du gel ; seule la variante du paquet change (pas de CUDA, aucun GPU n'intervient dans
ce projet, et l'image passe de plusieurs gigaoctets à une taille tenable). Conséquence
énoncée sans la minimiser : la bibliothèque numérique sous-jacente n'est pas forcément
identique à celle de la machine d'évaluation, donc des écarts en virgule flottante de
l'ordre de 10⁻⁹ restent possibles. C'est la réserve que la section 25 impose déjà de
signaler, et la mesure du 2026-12-05 la borne : l'écart le plus serré entre deux scores
consécutifs vaut 1,38·10⁻⁵, soit 2 766 fois ce bruit, donc aucun classement ne peut
basculer.

**4. L'API rend les scores arrondis à 4 décimales, comme `Resultat.explication()`.** Ce
n'est pas une mise en forme ajoutée : c'est la sortie de la section 13, déjà écrite et
testée dans le moteur gelé, et en produire une seconde version dans l'enveloppe serait
exactement le « deux implémentations, deux scores » que la section 15 interdit.
**Conséquence à écrire en limite** : deux offres dont les scores diffèrent de moins de
5·10⁻⁵ s'affichent avec le même nombre. Le **classement** reste juste — le tri est fait par
le moteur sur les valeurs non arrondies, et départagé par l'identifiant d'offre — mais
l'interface pourra montrer deux offres « à 37 % » l'une au-dessus de l'autre sans que rien
n'explique l'ordre. Mesuré le 2026-12-05 : l'écart consécutif le plus serré du test vaut
1,38·10⁻⁵, donc le cas est réel et non théorique.

**Ce que le gel impose en plus, et qui n'était pas dans le plan.** `app/moteur.py` écrit
`config.charger(gelee=True)` **en dur**, sans variable d'environnement. Un interrupteur
serait un trou : l'application n'a aucun usage légitime de la configuration de réglage, et
l'obligation de montrer le moteur évalué ne doit pas dépendre d'un fichier `.env`. Un test
vérifie qu'aucune variable de `docker-compose.yml` ne permet de désactiver le gel.

---

## 2026-12-05 — clôture

### D-040 — Le critère d'acceptation « 30 offres classées » est reformulé

**La contradiction.** La section 29 exigeait « **30 offres classées pour un CV** ». Or le
catalogue de démonstration compte **7 offres** (`JOB-101` à `JOB-107`) et les 30 offres du
corpus ne doivent **jamais** entrer dans l'application : elles portent `origin: CORPUS` et
les `gold_skills`, que la section 6.3 interdit de transmettre au moteur, et les afficher
dans une démonstration inviterait à comparer le score du moteur à la note humaine sur une
paire isolée — ce qui ne prouve rien.

Le critère avait été écrit **avant** la séparation corpus / catalogue, laquelle figure
encore dans les « modifications en attente du cahier des charges » de la section 36. Les
deux textes n'ont jamais été remis en accord. Signalé le 2026-12-05 au titre de la
section 37, et tranché le même jour par l'étudiante.

**Décision : reformulation (option a).** Le critère devient :

> **le catalogue entier est classé pour un CV, quel que soit son effectif**

**Pourquoi c'est la bonne formulation et non un assouplissement de confort.** Ce qui doit
être vérifié, c'est que le classement est **exhaustif** — aucune offre du catalogue n'est
omise, aucune n'est écartée par un filtre implicite — et non qu'un nombre particulier soit
atteint. Le « 30 » décrivait l'effectif du corpus à un moment donné ; il ne décrivait
aucune propriété du produit. La nouvelle rédaction est **vérifiable par un test** (le
nombre de résultats rendus égale le nombre d'offres en base), ce que l'ancienne n'était
plus.

**Les deux autres issues sont écartées, et pour des raisons différentes.**

- **Étoffer le catalogue jusqu'à 30 offres réelles publiées** : du travail de collecte, sans
  aucun apport scientifique. Le catalogue est un décor de démonstration, pas une donnée
  d'évaluation.
- **Garder « 30 » et charger le corpus** : **exclu**. Ce serait contourner R12 en changeant
  la règle plutôt qu'en la respectant.

**Conséquence** : la section 29 est modifiée dans la spécification du projet, et la reformulation s'ajoute
à la liste des mises à jour du cahier des charges Word, prévues pour la semaine du rapport
(14 au 20 décembre). Le cloisonnement reste vérifié par `ai-engine/tests/test_catalogue.py`.

---

### D-039 — L'évaluation est close ; le moteur est figé à `eval-test-v2`

**Décision.** L'évaluation expérimentale est **terminée**. Il n'y aura pas de
`eval-test-v3`. Tout défaut découvert à partir de maintenant — pendant le développement du
backend, du front, ou en préparant la démonstration — va dans les **perspectives** (§32) et
les **limites** (§31), jamais dans une nouvelle exécution.

**Pourquoi maintenant, et pas plus tard.** D-036 autorisait la correction d'un bug avéré
après le test ; elle a servi **une fois** (D-038, et sans aucun effet sur les métriques). La
règle est utile mais elle n'a pas de fin naturelle : un projet logiciel produit des bugs
indéfiniment, donc « on corrige et on relance » signifie « on ne conclut jamais ». Le coût
d'une relance supplémentaire n'est pas le temps de calcul, c'est la crédibilité : plus il y
a d'exécutions, moins on peut affirmer que le résultat rapporté n'a pas été choisi.

**Second motif, aussi important : la démonstration doit être le moteur évalué.** L'application
montrée au jury doit tourner sur **exactement** le code de `eval-test-v2`, avec
`charger(gelee=True)`. Ajouter un alias à `skills.yaml` pour qu'une offre du catalogue
s'affiche mieux, ou retoucher un seuil pour une démonstration plus flatteuse, rendrait les
chiffres du rapport invérifiables — l'objet montré ne serait plus l'objet mesuré.

**Périmètre gelé** : `ai-engine/matching_engine/`, `config/`, `ai-engine/data/` — 16 fichiers.
**Périmètre libre**, où se fait tout le travail du 6 au 20 décembre : `ai-engine/app/`
(FastAPI), `backend/`, `frontend/`, `database/`, `ai-engine/tests/`, `evaluation/`, `docs/`.

**Contrôle automatique** : `ai-engine/tests/test_gel_moteur.py`, cinq tests, et le manifeste
`docs/moteur_fige.json`. Le manifeste est **volontairement hors des trois dossiers qu'il
surveille** : l'y placer modifierait ce qu'il mesure. Quatre verrous indépendants :

1. **empreintes par fichier** — SHA-256 des octets, fins de ligne normalisées, pour que le
   test dise « le moteur a changé » et non « vous n'êtes pas sur Windows » ;
2. **aucun fichier ajouté** — un `skills_extra.yaml` passerait sinon inaperçu, toutes les
   empreintes connues étant justes ;
3. **contrôle strict par git** — `git diff eval-test-v2` sur les trois dossiers, ignoré si le
   dépôt ou le tag manquent ;
4. **valeurs rapportées** — τ = 0,85, les poids B, les quatre bornes et la révision du modèle
   relus par `charger(gelee=True)`. Si le manifeste était régénéré par inadvertance, ce
   quatrième verrou continuerait d'échouer.

Vérifié en provoquant les trois atteintes : modification d'un module (verrous 1 et 3),
ajout d'un fichier de données (verrou 2), retouche de `threshold` dans `frozen.yaml`
(verrous 1, 3 et 4).

**Si ce test échoue un jour, ce n'est pas à lui de céder.** Soit la modification est
annulée, soit elle est assumée par une décision écrite, et le rapport doit alors dire que
l'application montrée n'est pas le moteur évalué. Régénérer le manifeste pour faire passer
le test serait précisément la fraude que cette décision empêche.

**Ce qui reste à faire ne touche pas au moteur** : FastAPI enveloppe le moteur gelé sans le
modifier, Spring Boot et PostgreSQL stockent ses sorties, le front les affiche. Le cahier
des charges Word reste à mettre à jour avec D-014 à D-039, prévu pour la semaine du rapport
(14 au 20 décembre).

---

## 2026-12-05 — après le test, premier et seul recours à D-036

### D-038 — Les puces non décodables `(cid:N)` sont un bug avéré, corrigé selon D-036

**Le défaut.** `pdfplumber` rend `(cid:N)` lorsqu'un glyphe du PDF n'a pas de table
`ToUnicode`. C'est le cas de la puce `•` dans les PDF produits par certains générateurs :
**10 des 12 CV de test en portent, aucun CV de développement**. L'étape 4 de `normaliser`
(section 7.2) ne reconnaissait pas ces lignes comme des lignes à puce. Or la puce est le
seul signal qui distingue une **description** de projet d'un **titre** de projet — aucune
longueur de ligne ne les sépare, c'est écrit dans le commentaire de `text.normaliser`
depuis le début. Conséquence : des descriptions devenaient de faux titres, le découpage de
`sections.projets` se trompait, et `S_projects` (section 9.2) changeait.

**Pourquoi c'est un bug avéré et non un résultat décevant.** Le critère de D-036, écrit
**avant** l'exécution sur le test : *un défaut est un bug si l'on peut écrire un test qui
échoue en citant une phrase de la spécification, sans invoquer aucun résultat du test.*
Ici la section 7.2 décrit le traitement des puces, le code ne le fait pas pour ce cas, et
le test le démontre sur une **fixture inventée**. Aucun chiffre du test n'intervient dans
la démonstration. La décision de corriger a été prise par l'étudiante.

**Le correctif, délibérément minimal.** Une seule règle : `(cid:N)` **en début de ligne**
vaut une puce. Rien d'autre n'est touché — ni la segmentation, ni la détection des titres
détachés, ni aucun seuil, ni aucun paramètre.

- Le **numéro n'est pas figé** : il dépend de la police du PDF, pas de la nature du
  caractère. Le figer à 127 ferait repasser le bug au premier générateur qui en choisit un
  autre.
- **Ailleurs qu'en début de ligne, `(cid:N)` est laissé intact** : il n'y porte aucune
  information de structure, et le retirer modifierait le texte soumis à l'extraction des
  compétences. Un test verrouille cette limite.

**Les deux autres constats de l'analyse d'erreurs NE sont PAS retenus comme bugs.**

- **Projets sur-découpés par des titres détachés** : limite **déjà déclarée** par D-028
  (« une continuation de ligne sans retrait » reste non couverte) et par la section 31. Le
  code fait ce que la spécification décrit, avec une réserve écrite d'avance. Perspective.
- **Troncature de `S_global` à 128 tokens** : le code applique exactement la section 9.4,
  qui ne spécifie aucune longueur, et la section 12 fige le modèle. **C'est la
  spécification qui était naïve**, pas le code. Ajouté à la section 31 comme limite non
  déclarée, découverte par l'analyse d'erreurs, et comme perspective.

**Contrôles exigés avant la relance, tous passés.**

1. **Test unitaire sur fixture inventée** : trois tests échouent avant le correctif, passent
   après ; un quatrième, qui vérifie qu'un `(cid:N)` au milieu d'une ligne **n'est pas** une
   puce, passait déjà et continue de passer — c'est le garde-fou du caractère minimal.
2. **Le développement est identique octet pour octet**, `evaluation_dev.csv` et
   `evaluation_dev.json` comparés avant et après. Le développement ne contient aucun
   `(cid:` : si un score y avait bougé, le correctif aurait fait plus que prévu et on se
   serait arrêté.
3. **Empreintes de `frozen.yaml` inchangées** : le correctif touche le code, pas les
   fichiers de données, donc `charger(gelee=True)` continue de vérifier les mêmes SHA-256.
   τ, les poids et les quatre bornes ne sont pas touchés.
4. 450 tests.

**CE QUI EST RAPPORTÉ, et c'est le point le plus important.** Conformément à D-036 :

- **`eval-test-v1` reste en place et reste le RÉSULTAT PRINCIPAL du rapport.** Le chiffre
  mis en avant est celui qui a été préenregistré, quel que soit l'effet du correctif.
- **`eval-test-v2` est rapporté à côté**, étiqueté « après correction d'un bug de décodage
  des puces », avec le commit du correctif cité.
- Les deux tableaux figurent côte à côte. C'est la position défendable : on ne choisit pas
  après coup celui qui arrange.

**CE QUE v2 A DONNÉ, mesuré le 2026-12-05 (tag `eval-test-v2`) : aucune métrique ne
change.** Les douze NDCG@5 de l'hybride, de B1 et de B2, les quatre variantes d'ablation,
les trois jeux de la sensibilité, les P@5, les R@5 et les deux F1 d'extraction sont
**identiques à v1**.

Le correctif agit pourtant, et on peut le mesurer : il consomme les `(cid:N)` de début de
ligne dans **six CV** — `CVT-01` 12 → 0, `CVT-06` 5 → 0, `CVT-08` 4 → 0, `CVT-09` 4 → 0,
`CVT-10` 4 → 0, `CVT-11` 5 → 0. Le seul effet observable est un déplacement des cosinus
TF-IDF de **B1** sur ces six CV (+0,002 environ, le texte portant moins de jetons
parasites), **sans aucune permutation de rangs**.

**Pourquoi rien ne bouge, et c'est le résultat à rapporter.** Le décodage des puces n'était
pas le facteur dominant. Les nombres de projets détectés sont inchangés (4 CV à 0, un à 19).
Deux causes subsistent, toutes deux **hors du périmètre volontairement minimal** du
correctif :

1. les **titres détachés** par la mise en page sur deux colonnes — limite déjà déclarée par
   D-028 et la section 31, et explicitement non retenue comme bug ci-dessus ;
2. les puces `(cid:N)` situées **en milieu de ligne** (`CVT-02`, `CVT-03`), conséquence du
   recollage des lignes en colonnes. Le correctif ne les touche pas, par construction, et ce
   choix était écrit avant de connaître son effet.

**Conséquence heureuse pour le rapport** : v1 et v2 coïncident, donc la question du choix
entre les deux est sans objet. Le bug était réel, il est corrigé, et il ne portait aucun
des résultats. C'est exactement l'issue qu'il fallait pouvoir écrire sans rougir, et la
règle préenregistrée de D-036 est ce qui rend cette phrase crédible.

---

## 2026-12-05 — le gel

### D-036 — Ce qu'on fait d'un bug découvert APRÈS l'exécution sur le test

**Pourquoi la règle s'écrit maintenant.** Après le tag `eval-test-v1`, toute modification du
code devient suspecte : rien ne distingue de l'extérieur une correction honnête d'un
ajustement destiné à améliorer un chiffre décevant. La seule façon de garder la
distinction crédible est de l'écrire **avant** de voir le moindre résultat du test.

**Règle, en deux cas et deux seulement.**

1. **Un bug avéré** — le code ne fait pas ce que la spécification décrit — **peut** être
   corrigé, et l'évaluation relancée. Alors :
   - **les deux résultats sont rapportés**, avant et après correction, côte à côte ;
   - le **commit du correctif** est cité dans le rapport, et le tag `eval-test-v1` reste en
     place sur les résultats d'origine ; les nouveaux sont tagués `eval-test-v2` ;
   - la nature du bug est décrite : quelle ligne de la spécification était violée.
   L'exigence de rapporter les deux est ce qui rend la correction vérifiable. Un résultat
   qui s'améliore après un correctif dont on montre le code et l'avant/après est un
   résultat ; le même correctif sans l'avant/après est une retouche.
2. **Tout le reste est interdit** et devient une perspective (section 32) : un résultat
   décevant, une idée d'amélioration, un τ ou un poids qui « semblerait meilleur », un
   alias manquant repéré dans un CV de test, une compétence que le dictionnaire ignore.
   Aucun de ces cas n'est un bug : le code y fait exactement ce que la spécification
   décrit. Les corriger après avoir vu le test reviendrait à régler le moteur sur le test,
   ce qu'interdit la section 24.

**Le départage, pour éviter de l'interpréter sur le moment.** Un défaut est un bug si l'on
peut écrire un test qui échoue **en citant une phrase de la spécification**, sans invoquer
aucun résultat du test. Si la seule raison de changer est « le chiffre serait meilleur »,
ce n'est pas un bug. Cas réels déjà rencontrés qui **auraient** été des bugs : les deux
défauts d'ablation du 2026-12-03 (crédit sémantique indû, sous-chaîne sans frontière de
mot), le décompte à 10⁻⁹ (D-035), les trois défauts de mise en page (D-028). Cas qui
**n'en seraient pas** : τ = 0,85 désactive presque la branche sémantique (D-031, c'est un
résultat), `S_education` repose sur une matrice non relue (D-016, c'est une limite), les
alternatives « X ou Y » sous-estiment un candidat (D-017, biais assumé).

### D-037 — Le F1 d'extraction est publié en deux lectures, fixées avant l'exécution

**Le problème.** `cv_skills_gold.json` distingue `skills` (compétences attendues, en
identifiants canoniques) de `unresolved_terms` (termes lus dans le CV qu'aucun alias du
dictionnaire ne reconnaît — « subnetting », « VLAN », « Cisco Packet Tracer »). Le gold les
déclare « faux négatifs attendus, à ne PAS corriger en enrichissant skills.yaml », ce qui
serait régler le dictionnaire sur le test. Mais les compter ou non change le F1, et
**choisir après avoir vu les deux chiffres serait du choix a posteriori**.

**Décision, prise avant toute exécution sur le test : on publie les deux, toujours.**

1. **F1 d'extraction** (`skills` seul) : ce que l'extracteur trouve de ce que le
   dictionnaire sait exprimer. **C'est la mesure de H4** (seuil F1 ≥ 0,80 fixé d'avance),
   parce que H4 porte sur l'extraction, pas sur la couverture du vocabulaire.
2. **F1 de bout en bout** (`skills` + `unresolved_terms` comptés en faux négatifs) : ce que
   la chaîne complète trouve de ce qu'une lectrice humaine a relevé. Nécessairement plus
   bas.

**L'écart entre les deux est la réponse à QR3** : il chiffre la part des erreurs qui vient
des **lacunes du dictionnaire** plutôt que de l'extracteur. C'est la question posée, et
aucune des deux lectures seule n'y répond.

`non_skills` (« Diagnostic réseau », intitulés qui ressemblent à des compétences sans en
être) ne portent aucun identifiant et ne sont donc pas comptés ; si l'extracteur en tirait
une compétence, elle apparaîtrait comme un faux positif ordinaire, ce qui est le
comportement voulu.

**Côté offres**, `required` et `preferred` sont réunis : la section 22 mesure quelles
compétences sont trouvées, pas comment elles sont pondérées. Mesurer ici le classement
required / preferred mélangerait deux erreurs de nature différente. Mesure déjà obtenue sur
le corpus, qui n'est pas du test : **F1 = 0,9527** (P 0,9220, R 0,9855, 272 TP / 23 FP /
4 FN). À lire avec la limite de la section 31 : le dictionnaire a été enrichi depuis ce
corpus, donc ce chiffre décrit un extracteur ajusté à ces offres.

---

## 2026-12-03 (suite — vérification d'avant-gel)

### D-034 — L'ablation `- normalization` est vérifiée : effet réel, mais porté par un seul CV

**Pourquoi cette vérification.** La répétition sur le développement donnait à
`- normalization` un NDCG@5 moyen **supérieur** au moteur complet (0,8911 contre 0,8849),
alors que la variante perd **43 correspondances `ALIAS`**, qui deviennent `MISSING`. Un
résultat qui s'améliore en perdant de l'information doit être prouvé, surtout sur une
ablation qui avait déjà eu **deux bugs** le même jour (crédit sémantique indû, puis
sous-chaîne sans frontière de mot). Vérification demandée avant le gel, sur un CV, offre
par offre.

**Ce que la mesure montre, sur `SYN-03`** (le seul vrai gain : 0,8259 → 0,9755).

Dix offres baissent, aucune ne monte, et chaque baisse vaut exactement les `ALIAS` perdus :

| offre | note | complet | sans | écart | alias perdus |
|---|---|---|---|---|---|
| JOB-02 | 2 | 0,5876 | 0,5001 | −0,0875 | `rest-api` |
| JOB-03 | 2 | 0,3999 | 0,3124 | −0,0875 | `rest-api` |
| JOB-13 | 2 | 0,3319 | 0,1569 | −0,1750 | `authentication`, `rest-api` |
| JOB-17 | 1 | 0,1183 | 0,0794 | −0,0389 | `authentication` |
| JOB-18 | 1 | 0,3916 | 0,3449 | −0,0467 | `authentication` |
| JOB-20 | 2 | 0,1970 | 0,0970 | −0,1000 | `rest-api` |
| JOB-21 | 2 | 0,3787 | 0,3087 | −0,0700 | `rest-api` |
| JOB-23 | 2 | 0,3898 | 0,3548 | −0,0350 | `rest-api` |
| JOB-24 | 2 | 0,1625 | 0,0925 | −0,0700 | `authentication`, `rest-api` |
| JOB-29 | 1,5 | 0,4182 | 0,3573 | −0,0609 | `rest-api` |

**Le mécanisme, et il est entier.** Deux compétences seulement expliquent tout :
`rest-api` figure dans **8 des 30 offres**, `authentication` dans **4**. Dans le CV elles
sont écrites « REST » et « authentication », donc elles ne sont reconnues **que par la
normalisation** — l'offre, elle, écrit « API REST », « API RESTful », « authentification ».
Or **`JOB-01`, la seule offre notée 4, ne change pas d'un millième** : ses neuf
correspondances sont toutes `EXACT` (`docker`, `express`, `git`, `github`, `javascript`,
`mongodb`, `nodejs`, `react`, `typescript`), elle n'a aucun `ALIAS` pour ce CV. Retirer la
normalisation dégonfle donc dix concurrents notés 1 et 2 **sans toucher la meilleure
offre**, qui passe du rang 2 au rang 1. Le NDCG@5 monte pour cette seule raison.

**Ce n'est donc pas un bug : c'est un artefact, et il faut l'écrire comme tel.** Les 43
`ALIAS` sont des correspondances **justes** (« REST » est bien `rest-api`). Elles sont
simplement réparties sur beaucoup d'offres moyennement pertinentes, où elles resserrent
les scores au lieu de les départager. L'amélioration ne dit rien en faveur du texte brut :
elle dit que, sur ce CV, l'information correcte apportée par la normalisation profitait
surtout aux concurrents de la bonne réponse.

**Et la moyenne ne tient qu'à ce CV.** Écarts par CV de `- normalization` face au complet :

| CV | complet | sans | écart |
|---|---|---|---|
| SYN-01 | 0,9546 | 0,9546 | 0,0000 |
| SYN-02 | 0,9121 | 0,8767 | −0,0354 |
| SYN-03 | 0,8259 | 0,9755 | **+0,1496** |
| SYN-04 | 0,9202 | 0,8960 | −0,0242 |
| SYN-07 | 0,9348 | 0,8884 | −0,0464 |
| SYN-08 | 0,9433 | 0,9433 | 0,0000 |
| SYN-09 | 0,7033 | 0,7033 | 0,0000 |

Trois CV baissent, trois ne bougent pas, **un seul monte** — et il porte à lui seul
+0,1496, d'où la moyenne de +0,0062. **Sans `SYN-03`, la normalisation gagne** (écart moyen
−0,0177 sur les six autres). C'est la même fragilité que celle de `SYN-09` pour les poids
(D-032), sur un autre CV.

**Conséquence pour le rapport.** Si le test reproduit ce profil, on n'écrira pas que « la
normalisation dégrade le classement », mais que **H3 n'est pas vérifiée sur cet échantillon
et que l'écart n'est pas séparable du bruit d'un CV**. La réfutation de H3 resterait un
résultat valide (section 4), mais un résultat porté par un CV sur sept n'en est pas une.
Il faut aussi rappeler que l'ablation ne mesure que le **classement** : la normalisation
reste indispensable au F1 d'extraction (section 22) et aux **preuves** affichées (section
13), que cette ablation ne mesure pas.

**Rien n'est changé au moteur** (demande explicite de l'étudiante) : ni τ, ni les poids, ni
la cascade. Modifier la conception parce qu'une variante gagne sur 7 CV serait un réglage
a posteriori.

### D-035 — Tolérance d'égalité du décompte gagnés / perdus portée à 1e-6

**Bug trouvé par la vérification de D-034.** Le diagnostic signalait, sur `SYN-01`, trois
offres dont le score **montait** sans normalisation — impossible par construction. Mesure :
les écarts valaient **2 à 5·10⁻⁹**. Cause réelle : l'encodeur met ses vecteurs en cache par
texte, et le contenu des **lots** passés à `encode` diffère d'une méthode à l'autre, ce qui
déplace les flottants au dernier bit. Le moteur reste déterministe à entrée et
configuration identiques (section 7) — c'est la comparaison **entre deux méthodes** qui
porte ce bruit.

`comparer`, dans `evaluation/run.py`, comptait un CV « gagné » dès 1e-9 d'écart de NDCG@5 :
il aurait donc pu compter du bruit flottant comme une victoire. Seuil porté à **1e-6**.
Toute différence réelle de NDCG@5 vient d'une permutation de rangs et vaut au moins 1e-3,
donc 1e-6 sépare sans risque. **Décomptes du développement inchangés** après correction
(5/0/2 face à B1, 5/1/1 face à B2) : le bug n'avait pas encore faussé de chiffre, il le
pouvait. Correction d'un défaut avant le gel, permise ; aucun paramètre du moteur touché.

**Contrôle de reproductibilité ajouté le 2026-12-05, avant le tag.** Puisque les vecteurs
bougent au dernier bit selon la composition des lots, il fallait prouver que deux
exécutions donnent le **même** fichier de résultats — sinon un tiers qui relance
`python -m evaluation.run` pourrait lire un décompte différent sur une égalité limite.
Trois mesures :

1. **Deux exécutions consécutives** sur le développement : `evaluation_dev.csv`,
   `evaluation_dev.json` et la sortie console sont **identiques octet pour octet**.
2. **Deux graines de hachage différentes** (`PYTHONHASHSEED=1` et `=4242`) : résultats
   identiques entre elles et à l'exécution par défaut. Le contrôle était nécessaire —
   la randomisation du hachage change l'ordre d'itération de certaines structures, donc
   la composition des lots, donc les derniers bits. Il ne la change pas ici.
3. **Marge des classements**, le risque réel : si deux offres voisines étaient séparées
   par moins que le bruit, leur ordre dépendrait du hasard des lots. Mesuré sur les
   7 CV de développement, l'écart le plus serré entre deux scores consécutifs vaut
   **1,38·10⁻⁵**, soit **2 766 fois** le bruit de 5·10⁻⁹ ; sur les rangs 1 à 6, ceux qui
   décident du NDCG@5, le plus serré vaut 7,65·10⁻⁴. Aucun classement n'est fragile.

**Rien n'est donc modifié** : ni l'ordre, ni la taille des lots, ni l'encodage texte par
texte. Le correctif envisagé n'est pas nécessaire, et la mesure dit pourquoi — ce qui vaut
mieux qu'un changement de code appliqué par précaution deux jours avant le gel. La réserve
reste valable **entre machines** (backend BLAS différent), et le README la porte.

---

## 2026-12-03

### D-033 — Analyse de sensibilité aux poids, préenregistrée avant le test

**Le problème que cette décision règle.** D-032 retient le jeu **B** parce que la règle de
la section 11 le désigne, tout en montrant que son avantage sur A (+0,0051 de NDCG@5
moyen) vient **entièrement de `SYN-09`** et disparaît sans lui. Le choix des poids est donc
défendable sur la procédure, mais faible sur la preuve. Présenter les résultats du test
avec le seul jeu B laisserait une objection sans réponse : « votre conclusion tient-elle
si vous aviez gardé A ? »

**Décision, prise le 2026-12-03, avant toute exécution sur le test.**

1. La **configuration gelée reste B** (70/15/5/10). C'est elle, et elle seule, qui produit
   les **résultats principaux** : l'hybride face à B1 et B2, les hypothèses H1 et H2,
   l'ablation.
2. Lors de l'exécution unique sur le test, on calcule **aussi** les mêmes métriques avec
   les jeux **A** (60/20/10/10) et **C** (50/25/10/15), τ et les quatre bornes restant
   ceux de `frozen.yaml`.
3. Ces deux jeux supplémentaires sont une **analyse de sensibilité**, et rien d'autre.
   **Ils ne peuvent en aucun cas servir à choisir** : ni à choisir les poids, ni à choisir
   quel résultat rapporter, ni à départager une hypothèse. Le jeu gelé est B, décidé le
   2026-12-03, et il ne change plus.

**Pourquoi c'est légitime et non du choix a posteriori.** La décision est écrite **avant**
d'avoir vu le moindre chiffre du test, et elle fixe à l'avance ce qu'on en fera :
constater si la conclusion change ou non. Ce qui serait interdit, et ne sera pas fait,
c'est de regarder les trois colonnes puis de rapporter la plus flatteuse — ou d'écrire
après coup que « les poids retenus sont ceux qui marchent le mieux sur le test ».

**Ce que chaque issue autorise à écrire.**

- Si l'hybride dépasse B1 et B2 **avec les trois jeux**, alors la conclusion de QR1 est
  **robuste au choix des poids**, et c'est un argument bien plus fort que l'écart de 0,005
  mesuré au développement. C'est l'apport principal de cette décision.
- Si la conclusion **change** d'un jeu à l'autre, il faut l'écrire tel quel : la
  comparaison aux baselines dépend alors d'un hyperparamètre réglé sur 7 CV, et la réponse
  à QR1 doit être formulée avec cette réserve. Ce serait un résultat défavorable, et la
  section 21 impose de le rapporter et de l'analyser.

**Ce que cela ne fait pas.** Ce n'est pas une ablation : les quatre sous-scores restent
présents dans les trois jeux, seule leur pondération change. L'ablation de la section 23
reste distincte, et elle part de la **configuration gelée B**, le poids retiré étant
redistribué proportionnellement.

**Conséquence sur le gel.** Le code gelé doit déjà contenir le calcul des trois jeux :
ajouter l'analyse de sensibilité après avoir vu le test serait modifier le code après le
gel, ce que la section 24 interdit. Elle est donc écrite maintenant, avant le tag.

---

### D-032 — Étape 4 : la règle désigne le jeu B, porté par un seul CV

**Mesure**, à τ = 0,85 et aux quatre bornes gelées, sur les 7 CV de D-029 :

| CV | A (60/20/10/10) | B (70/15/5/10) | C (50/25/10/15) |
|---|---|---|---|
| `SYN-01` | 0,9495 | 0,9546 | 0,9041 |
| `SYN-02` | 0,9121 | 0,9121 | 0,9121 |
| `SYN-03` | 0,8275 | 0,8259 | 0,8275 |
| `SYN-04` | 0,9253 | 0,9202 | 0,9477 |
| `SYN-07` | 0,9348 | 0,9348 | 0,9348 |
| `SYN-08` | 0,9433 | 0,9433 | 0,9165 |
| `SYN-09` | 0,6661 | **0,7033** | 0,6661 |
| **moyenne** | 0,8798 | **0,8849** | 0,8727 |
| médiane | 0,9253 | 0,9202 | 0,9121 |

**La règle de la section 11 — « retenir le meilleur NDCG@5 moyen » — désigne B**, qui
dépasse A de **+0,0051**.

**D'où vient ce gain, exactement.** Il vient d'**un seul CV**. Décomposition de l'écart
moyen de +0,0051 :

| CV | écart B − A | part du gain moyen |
|---|---|---|
| `SYN-09` | **+0,0372** | **+0,0053** |
| `SYN-01` | +0,0051 | +0,0007 |
| `SYN-02`, `SYN-07`, `SYN-08` | 0,0000 | 0,0000 |
| `SYN-03` | −0,0016 | −0,0002 |
| `SYN-04` | −0,0051 | −0,0007 |

Trois CV sur sept ne bougent pas, deux reculent. En retirant un CV à la fois, B l'emporte
dans six cas sur sept — mais **sans `SYN-09`, B perd** (−0,0003).

**Le mécanisme, et pourquoi il doit être écrit.** B passe le poids de `S_education` de 0,10
à 0,05. `SYN-09` est le profil **électronique et télécommunications** : son domaine de
formation ne correspond à presque aucune offre du corpus, qui est informatique. Diviser par
deux le poids de `S_education` allège donc précisément le sous-score qui pénalise — à bon
droit — un profil hors domaine. Le gain mesuré n'est pas une meilleure correspondance,
c'est un **affaiblissement du signal de domaine** qui profite au CV le plus éloigné.

**Décision : suivre la règle, et déclarer la fragilité.** On retient **B**, parce que la
règle était écrite avant la mesure. Écarter B après avoir vu qu'il gagne « pour une raison
qui ne nous plaît pas » serait précisément le choix a posteriori que D-023 et D-026
interdisent : la règle ne vaut que si elle s'applique aussi quand son résultat déplaît.

Le seuil `GAIN_MINIMAL = 0,005` de `tune_weights.py` — en dessous duquel A aurait été
conservé — a été fixé avant la mesure ; B le franchit de 0,0001. Ce seuil est une addition
du script, pas une règle de la section 11, qui dit simplement « le meilleur NDCG@5
moyen » ; il ne change donc rien ici, puisque les deux concordent.

**À écrire dans les limites et dans la discussion de QR2.** Le choix des poids repose sur
un écart de 0,005 de NDCG@5 moyen, dont la totalité vient d'un CV sur sept, et par un
mécanisme qui affaiblit le sous-score de domaine au bénéfice du profil le plus éloigné du
corpus. La réponse à QR2 doit donc dire que **la contribution des poids n'est pas
mesurable de façon fiable sur cet échantillon** : ce n'est pas que A, B et C se valent,
c'est que 7 CV ne permettent pas de les séparer. C'est un résultat sur la méthode, pas sur
le moteur.

**Non rouvert.** τ reste à 0,85 : régler τ et les poids ensemble aurait fait 24
combinaisons sur 7 CV, bien au-delà de ce que cet échantillon supporte.

Journal : `evaluation/results/weights_sweep.json`.

---

### D-030 — S_education était inerte ; mots-clés ajoutés, et un retrait tracé

**La panne.** La section 9.3 définit S_education comme le croisement « domaine de
formation du candidat × domaine de l'offre », et `scoring.Moteur.apparier` reçoit bien un
argument `domaines_cv`. Mais **rien ne le remplissait** : aucun composant ne rattachait
« Master 1 Statistique et analyse de données » à un domaine de formation.
`education_domains.yaml` portait la matrice de croisement, pas le moyen d'en choisir la
ligne. Conséquence : `domaines_cv` restait vide, S_education valait 0 pour tous les
candidats et toutes les offres, et **un dixième de S_match était inerte** — sans qu'aucun
test ne le signale, puisque la formule, elle, était juste.

Constaté le 2026-12-03 en préparant le balayage de τ. Régler τ sur un moteur dont un
sous-score est mort aurait réglé un autre moteur que celui qui sera évalué, et l'ablation
n'aurait eu aucun sous-score `education` à retirer.

**Correctif.** Un bloc `formation_keywords` dans `education_domains.yaml` — la section 9.3
en fait la **source unique**, donc les mots n'existent nulle part ailleurs, et
`test_education.py` vérifie qu'aucun n'est recopié dans le code. Nouveau module
`matching_engine/education.py` : comparaison en minuscules sans accents, sur chaque ligne
de la section Formation.

**Provenance des mots-clés, et le point à tracer.** Les mots viennent des **descriptions
des domaines déjà écrites** dans `formation_domains`, plus leurs équivalents anglais
(section 6.1 : CV en français ou en anglais). Ils n'ont pas été relevés dans les CV.

Mais une première rédaction contenait huit mots que ces descriptions ne portent pas :
« analyse de données », « data mining », « machine learning », « développement logiciel »,
« électrotechnique », « mécatronique », « comptabilité », « business administration ».
Ils ont été **retirés**, et ce retrait a été décidé **en regardant un CV de
développement** : « analyse de données » rattachait `SYN-08` à `informatique-data`, alors
que la section 5.4 en fait délibérément un **profil voisin** (statistique). Le classer
comme spécialiste data lui donnait 0,5 sur les offres backend au lieu de 0,0, et affaiblis-
sait précisément le CV qui sert à vérifier que le moteur distingue un profil voisin d'un
profil du domaine.

C'est **permis** — `SYN-08` est un CV de développement, et les sections 5.3 et 24
n'interdisent que l'usage des CV de test — mais c'est un ajustement sur l'ensemble de
réglage, donc il doit être tracé plutôt que passé sous silence. Après retrait, les dix
rattachements sont : `informatique` pour `SYN-01`, `02`, `03`, `06`, `07` ;
`informatique-securite` pour `SYN-05` ; `mathematiques` pour `SYN-08` ;
`electronique-telecoms` pour `SYN-09` ; `gestion` pour `SYN-10` ; et
`gestion` + `informatique` + `informatique-data` pour `SYN-04`, qui cumule un master data
et une licence d'informatique de gestion.

**Règle de précédence, et pourquoi elle est nécessaire.** Au sein d'**une même ligne** de
diplôme, une spécialité (`informatique-data`, `informatique-securite`) écarte
`informatique` générique. Sans cela, « Master Sécurité des systèmes informatiques »
serait rattaché aux deux, et comme la section 9.3 retient la **valeur la plus haute**, une
offre backend passerait de 0,5 à 1,0 : les lignes spécialisées de la matrice perdraient
tout effet. Entre lignes différentes, en revanche, tous les domaines sont conservés — un
CV qui cumule deux formations de natures différentes doit garder les deux.

**Ce qu'un échec de rattachement coûte, exactement.** Un diplôme non reconnu donne
`autre`, dont la ligne vaut 0.0 partout (piège de D-016). La perte est réelle mais
**neutre pour le classement** du CV concerné : S_education prend alors la même valeur pour
ses 30 offres, donc leur ordre ne change pas. Elle retire 0,10 à son score absolu sans
déplacer une seule offre. Un rattachement **faux**, lui, déplace des offres — d'où la
règle de précédence, qui préfère la spécialité à l'accumulation. Aucun CV de
développement ne tombe dans `autre`, et un test le vérifie.

**Limite à écrire au rapport.** Un diplôme formulé autrement que dans les descriptions
n'est pas rattaché. Les CV de test, écrits par un autre générateur, peuvent employer
d'autres formulations : le taux de rattachement y sera peut-être plus bas, et il faudra le
rapporter tel quel sans retoucher les mots-clés après le gel.

---

### D-031 — τ fixé à 0,85 par la règle de D-026, et ce que cela révèle

**Étape 2 (section 11).** Le balayage des huit valeurs de la grille sur les 7 CV de
développement retenus par D-029 donne :

| τ | 0,50 | 0,55 | 0,60 | 0,65 | 0,70 | 0,75 | 0,80 | 0,85 |
|---|---|---|---|---|---|---|---|---|
| NDCG@5 moyen | 0,9189 | **0,9316** | 0,8984 | 0,9010 | 0,8892 | 0,8785 | 0,8791 | 0,8798 |
| minimum | 0,8808 | 0,8520 | 0,7033 | 0,7033 | 0,6661 | 0,6661 | 0,6661 | 0,6661 |

Maximum à **τ = 0,55**, retenu provisoirement.

**Étape 3.** À τ = 0,55, la branche SEMANTIC produit **101 rapprochements distincts**, dont
beaucoup sans aucun lien de sens : `soar` ← `junit` (0,7302), `aws` ← `uml` (0,7293),
`llm` ← `uml` (0,7144), `owasp` ← `aws` (0,7120), `mlops` ← `r-lang` (0,7054),
`gdpr` ← `r-lang` (0,6948). La règle de D-026, fixée avant toute mesure, impose alors le
**plus petit τ de la grille qui les élimine tous**.

- À partir de **0,85** : 5 rapprochements, tous légitimes — `gitlab-ci` ← `gitlab`,
  `github` ← `gitlab`, `git` ← `gitlab-ci`, `gitlab-ci` ← `git`, `sql-server` ← `sql`.
- À **0,80** : les mêmes plus `pytest` ← `pytorch` (0,8283). Deux bibliothèques Python sans
  rapport de fonction, dont la similarité ne vient que du préfixe « py » : un faux
  rapprochement au sens de D-026.

**Le verdict appartient à l'étudiante**, comme toute décision d'annotation (section 0.2).

**VERDICTS ÉCRITS LE 2026-12-05 — τ = 0,85 CONFIRMÉ.** L'étudiante a jugé non pas les
vingt paires que demande l'étape 3, mais **les 101 rapprochements** de la feuille :
**36 `ok` et 65 `faux`**. `pytest` ← `pytorch` est jugé **`faux`**, donc τ reste à 0,85 et
ni la présente décision ni `config/matching.yaml` ne changent. La règle de D-026 appliquée
à l'ensemble des 101 verdicts donne la même réponse, et par une marge nette :

| τ | faux subsistants | ok conservés |
|---|---|---|
| 0,70 | 12 | 14 |
| 0,75 | 1 | 12 |
| 0,80 | **1** (`pytest` ← `pytorch`) | 7 |
| **0,85** | **0** | **5** |

Le plus petit τ de la grille qui élimine tous les `faux` est donc **0,85**, calculé sur
l'ensemble jugé et non sur un échantillon. Deux conséquences dépassent le choix de τ :

- **65 faux sur 101**, soit presque deux tiers. L'ampleur n'était pas connue avant cette
  saisie : elle mesure, et ne suppose plus, le fait que des libellés de compétences courts
  encodés seuls se rapprochent de n'importe quoi. C'est l'argument quantitatif de la limite
  écrite en section 31 et de la perspective de l'encodage contextuel.
- **Les 36 `ok` ne sont pas répartis au hasard** : ils forment des familles — Git
  (`github` ← `gitlab`, `gitlab-ci` ← `gitlab`, `github-actions` ← `github`), SQL
  (`sql-server`, `oracle-db`, `postgresql`, `mysql` ← `sql`), et quelques voisinages de
  sens (`machine-learning` ← `deep-learning`, `integration-testing` ← `unit-testing`,
  `spring-security` ← `spring-framework`). À τ = 0,85, cinq seulement survivent, tous des
  deux premières familles.

**Défaut corrigé au passage.** Les verdicts avaient été saisis dans
`semantic_tau_0.55.json`, que `inspect_semantic.py` **réécrivait sans sommation** : une
relance du script aurait effacé 101 jugements humains, le seul contenu de
`evaluation/results/` qu'une exécution ne sait pas reproduire. Les verdicts sont reportés
dans le CSV, la feuille officielle, et le script **relit désormais les verdicts existants
dans les deux fichiers et les conserve**. Vérifié par une relance.

**Décision : τ = 0,85.** Coût accepté d'avance : le NDCG@5 moyen passe de 0,9316 à 0,8798,
soit **−0,052** sur le développement. On renonce au seuil qui maximisait le score pour
éviter d'accorder du crédit à des compétences absentes.

**LE RÉSULTAT À ÉCRIRE FRANCHEMENT, et ce n'est pas un échec.** À τ = 0,85, la branche
SEMANTIC ne s'active presque plus : cinq rapprochements, tous entre outils de la famille
Git ou SQL. **La similarité sémantique au niveau des compétences est donc pratiquement
désactivée dans le moteur gelé** ; la part sémantique de l'hybride passe désormais par
`S_global` et `S_projects`, qui comparent des textes entiers, et non par des libellés
courts.

- **Le constat.** Un libellé de compétence très court, encodé seul, ne porte pas assez de
  contexte pour le modèle : « R », « C », « AWS », « UML », « SOAR », « LLM » se
  rapprochent de n'importe quoi. Les faux rapprochements de la liste viennent presque tous
  de là.
- **La mesure.** Le prix de la prudence est connu et chiffré : −0,052 de NDCG@5.
- **Ce que cela motive.** L'encodage contextuel (« AWS (cloud) ») devient la perspective
  principale, et elle est maintenant justifiée par une mesure et non par une intuition.

Ce n'est **pas** corrigé maintenant, à deux jours du gel : ce serait un nouveau choix de
conception réglé sur 7 CV, donc exactement ce que D-021 et D-026 ont refusé. Le constat va
dans les limites et dans la discussion de QR1.

---

### D-029 — Le réglage porte sur 7 CV de développement, selon la règle de D-022

**L'incohérence évitée.** Le réglage de τ allait porter sur les **6** CV de développement
ayant au moins une offre pertinente (note ≥ 3), alors que l'évaluation rapporte un
NDCG@5 calculé, par D-022, sur **tous** les CV dont les notes ne sont pas toutes nulles
— `CVT-02` et `CVT-08` compris, qui n'ont aucune offre notée ≥ 3. Deux règles
différentes pour la même métrique : τ aurait été optimisé pour une mesure que le rapport
ne publie pas.

**Décision : une seule règle, celle de D-022.** Un CV entre dans la moyenne de NDCG@5
dès que son NDCG@5 est défini, c'est-à-dire dès que la somme de ses notes est positive.
Le seuil « au moins une offre notée ≥ 3 » ne s'applique qu'à P@5 et R@5 (section 21), et
ni l'un ni l'autre ne sert à choisir τ : c'est le NDCG@5 moyen qui décide (section 11,
étape 2).

**Vérification des notes de `SYN-02`**, le cas qui tranche :

| CV | paires | répartition des notes | somme | NDCG@5 défini | offres pertinentes (≥ 3) |
|---|---|---|---|---|---|
| `SYN-01` | 30 | 0:5 1:13 1,5:1 2:9 3:1 4:1 | 39,5 | oui | 2 |
| `SYN-02` | 30 | **0:12 1:14 1,5:1 2:3** | **21,5** | **oui** | **0** |
| `SYN-03` | 30 | 0:3 0,5:2 1:9 1,5:1 2:14 4:1 | 43,5 | oui | 1 |
| `SYN-04` | 30 | 0:8 1:15 1,5:1 2:4 3:1 4:1 | 31,5 | oui | 2 |
| `SYN-07` | 30 | 0:16 0,5:1 1:10 2:1 4:2 | 20,5 | oui | 2 |
| `SYN-08` | 30 | 0:15 1:11 2:3 3:1 | 20 | oui | 1 |
| `SYN-09` | 30 | 0:15 1:11 1,5:2 2:1 4:1 | 20 | oui | 1 |

`SYN-02` porte 14 notes à 1, une à 1,5 et trois à 2 : son IDCG@5 est strictement positif,
son NDCG@5 est bien défini. Les **sept** CV annotés remplissent la condition, donc le
réglage porte sur **7 CV et non 6**. `SYN-05`, `SYN-06` et `SYN-10` restent hors
annotation (D-014).

**Pourquoi garder `SYN-02` compte doublement.** C'est le seul profil faible du
développement — aucune offre du corpus ne lui convient vraiment. L'écarter réglerait τ
sur de bons profils uniquement, alors que le test contient deux CV du même genre
(`CVT-02`, `CVT-08`). Un τ choisi sans aucun profil faible se comporterait de façon
inconnue sur un cinquième de l'ensemble de test.

**Conséquence sur les décisions antérieures.** D-020, D-021 et D-026 parlent de « 6 CV de
développement ». Leur **raisonnement est inchangé** — plusieurs familles
d'hyperparamètres réglées sur un très petit échantillon, donc risque de surapprentissage
— mais le compte juste est **7**. Les textes datés ne sont pas réécrits ; la section 31
de la spécification du projet porte la valeur corrigée, avec la nuance qui compte : 6 des 7 seulement
ont une offre pertinente, donc le signal qui guide le réglage reste mince.

**Note sur les notes fractionnaires.** La résolution produit des notes à 0,5 (écart de 1
entre annotatrices → moyenne, section 19.3). Les gains du NDCG les acceptent
directement, mais le seuil de pertinence de P@5 et R@5 reste **≥ 3** : une note de 2,5
n'est pas pertinente.

---

### D-028 — D-027 validée par des fixtures de mise en page, et trois défauts corrigés

**Le problème que cette décision règle.** D-027 n'a pu être développée que sur `SYN-07`
et `SYN-09`, les deux seuls CV de développement à deux colonnes, alors qu'elle comptera
sur **8 CV de test sur 12**. Et la section 24 interdit de modifier le moteur après le
gel : un défaut découvert au test ne serait plus corrigeable, seulement rapportable.
Deux CV ne suffisent pas à couvrir une fonctionnalité dont dépendent `S_projects` et
l'attribution des sections.

**Décision : un contrôle « même contenu, autre mise en page ».** Six CV de
développement **à une colonne**, dont le découpage est déjà correct, sont rendus à
nouveau en PDF dans d'autres mises en page : cinq sur deux colonnes, avec une
répartition des sections différente à chaque fois (`projets` tantôt à gauche, tantôt à
droite), et un en **mise en page mixte** — un bloc à deux colonnes entre deux blocs
pleine largeur, le cas de `CVT-01` que rien ne couvrait. L'extraction doit en retrouver
les mêmes sections, les mêmes projets et les mêmes compétences.

- Générateur : `ai-engine/tests/fixtures/layouts/generate_layouts.py` ; tests :
  `ai-engine/tests/test_layouts.py` (32 tests).
- Les PDF sont **commités**, donc `reportlab` n'est une dépendance **que** pour les
  régénérer, pas pour exécuter les tests ni le moteur.
- Ces fixtures ne sont **ni annotées, ni utilisées pour un réglage, ni comptées dans
  aucune métrique**. Elles ne vont pas dans `dataset/` : ce sont des entrées de test,
  pas des données du projet. Aucun CV de test n'a été lu.

**Trois défauts réels trouvés, tous invisibles sur `SYN-07` et `SYN-09`, tous corrigés.**

1. **Le texte de droite fuyait dans la colonne de gauche.** `BLANC_SEPARATEUR` exigeait
   un blanc de 8 % de la largeur de page (47,6 pt sur A4). Dans un CV dont la colonne
   de gauche est presque pleine, le blanc entre colonnes ne fait que 20 pt : la ligne
   « Outils : Git, Maven, IntelliJ, Postman » absorbait « PostgreSQL », mot de la
   colonne de droite. Le seuil est désormais calibré sur l'**espacement médian entre
   mots de la page** (`BLANC_SEPARATEUR = 4.0`, plancher `BLANC_MINIMAL = 6.0` pt), donc
   il s'adapte au corps de la police au lieu de supposer une géométrie.

2. **La détection échouait quand les colonnes sont alignées ligne à ligne.** La première
   méthode regroupait les **débuts de ligne** ; elle ne marchait que parce que les
   colonnes de `SYN-07` et `SYN-09` sont décalées verticalement. Dès que les deux
   colonnes se font face, chaque ligne visuelle commence à gauche, **aucune** ne commence
   à droite, et la détection rendait `None` — le correctif D-027 devenait entièrement
   inerte. C'est la disposition la plus courante, donc probablement celle de plusieurs
   CV de test : c'est le défaut le plus grave des trois. `_gouttiere` cherche maintenant
   l'abscisse où la colonne de droite **commence**, attestée par les débuts de ligne
   **et** par les mots qui suivent un blanc franc au sein d'une ligne.

3. **Les retours à la ligne créaient de faux titres de projet.** En colonne étroite une
   description revient à la ligne, et la suite est mise en retrait. Cette suite
   apparaissait comme une ligne nue, donc comme un nouveau projet : `SYN-01` passait de
   2 à 3 projets (« PostgreSQL »), `SYN-03` de 2 à 4 (« Express back end »,
   « TypeScript »). `S_projects` retenant les deux meilleurs projets (section 9.2), une
   liste polluée change le sous-score. Les continuations **en retrait** sont maintenant
   recollées à la ligne précédente (`_recoller_les_retours`).

**Garde-fous tenus.** Le texte des huit CV de développement à une colonne reste
identique **au caractère près** (garde-fou 2 de D-027), vérifié CV par CV ; la détection
ne se déclenche sur aucun d'eux ; les 540 paires projet × offre et les quatre bornes de
calibration sont **inchangées** (`a_global` 0,2868 ; `b_global` 0,5596 ; `a_proj`
0,1093 ; `b_proj` 0,4207), donc aucun recalcul n'était nécessaire. 366 tests passent.

**Ce que ce contrôle ne prouve pas, à écrire au rapport.**

- Il est **relatif** : il compare la mise en page B à la mise en page A. Si le découpage
  à une colonne était déjà faux, il passerait quand même. Il mesure la robustesse à la
  mise en page — le décalage dev / test visé par D-027 — pas la justesse du découpage.
- Le recollage des retours à la ligne **repose sur le retrait**. Un CV qui ramènerait ses
  continuations à la marge de la colonne n'est pas rattrapé : rien ne distingue alors une
  continuation d'un titre.
- Restent non couverts : trois colonnes, un CV sur deux pages dont la mise en page change
  d'une page à l'autre, une gouttière non rectiligne.

**Correction d'un comptage faux.** Le rapport du 2026-12-02 annonçait « exactement
2 projets par CV » **et** 540 paires projet × offre, ce qui est contradictoire
(10 × 2 × 30 = 600). Le chiffre juste : **9 CV ont 2 projets, `SYN-10` n'en a aucun**,
soit 18 projets et 540 paires. `SYN-10` est le CV hors domaine (gestion) et n'a pas de
section Projets du tout : `S_projects = 0` est le comportement prévu par la section 9.2,
pas une panne d'extraction. Les bornes étaient donc justes ; la phrase ne l'était pas.

**Faille de reproductibilité corrigée au passage.** `pypdf`, importé par
`test_text.py`, était installé mais absent de `requirements.txt` (section 25). Épinglé à
7.2.0.

---

## 2026-12-02

### D-027 — Extraction sensible aux colonnes, développée sur SYN-07 et SYN-09 seulement

**Le décalage constaté.** La mise en page des CV n'est pas répartie de la même façon
entre les deux ensembles. Vérifié le 2026-12-02 en ne lisant **que** le champ `layout`
des métadonnées, sans ouvrir aucun CV de test, et l'accès est journalisé :

| | une colonne | deux colonnes | mixte |
|---|---|---|---|
| Développement (10) | 8 | 2 (`SYN-07`, `SYN-09`) | 0 |
| Test (12) | 4 | **7** | **1** (`CVT-01`) |

Soit **20 % au développement contre 67 % au test**. Ce n'est pas une fuite : l'information
vient de la façon dont les PDF ont été produits, pas d'une analyse de leur contenu.

**Pourquoi il faut corriger avant l'étape 4.** `sections.py` découpe mal les CV à deux
colonnes — pdfplumber entrelace les colonnes, et `sections.projets` produit alors des
projets mélangés avec la colonne voisine. Régler le poids de `S_projects` sur un
ensemble où 80 % des CV sont proprement découpés, puis évaluer sur un ensemble où 67 %
ne le sont pas, donnerait un poids ajusté à une mise en page qui n'est pas celle du
test. Pire, l'ablation `- S_projects` de la section 23 mesurerait surtout l'effet de la
mise en page, et non la contribution des projets — elle répondrait à côté de QR2.

**Décision : option 1, rendre l'extraction sensible aux colonnes.** pdfplumber fournit
la position de chaque mot ; on détecte une gouttière verticale par les coordonnées
horizontales et on lit chaque colonne séparément, dans l'ordre.

**Garde-fous du développement de ce correctif.**
1. Il est développé et validé **uniquement sur `SYN-07` et `SYN-09`**, jamais sur un CV
   de test. Le garde-fou de `split.py` l'empêche par construction.
2. **Contrôle de non-régression obligatoire** : le texte extrait des 8 CV à une colonne
   doit rester **identique au caractère près**. Pour cela, la reconstruction par
   coordonnées ne s'active QUE si deux colonnes sont détectées ; sinon on garde
   `extract_text()` inchangé. Un correctif qui améliorerait deux CV en abîmant les huit
   autres serait une perte nette.
3. Le correctif ne supprime pas les avertissements de `sections.py` : si une
   segmentation reste mixte après correction, elle continue d'être signalée.

**Conséquence sur les bornes.** Les projets de `SYN-07` et `SYN-09` changent, donc les
600 similarités projet × offre changent. Les quatre bornes de calibration sont
**recalculées** après le correctif, et `calibration.json` est remplacé. Les bornes du
2026-12-02 d'avant correctif ne doivent pas servir.

**Bénéfice au-delà de l'évaluation.** Beaucoup de vrais CV sont sur deux colonnes.
C'est donc aussi une amélioration du produit, pas seulement une correction
méthodologique — et elle atténue en partie la limite R13 (CV synthétiques trop
propres), puisque le moteur saura lire une mise en page réelle courante.

**Ce que la décision ne résout pas.** Même sensible aux colonnes, l'extraction reste
dépendante de la régularité du PDF. Si le correctif échouait sur un CV de test, on ne
le découvrirait qu'à l'évaluation finale, après le gel, et il faudrait le rapporter
tel quel sans retoucher le moteur (section 24).

### D-026 — Grille de τ étendue à 0,85, et règle de correction des faux rapprochements

**Contexte.** Le premier appariement réel, `SYN-01 × JOB-01`, a produit un faux
rapprochement franc : `aws` apparié à `UML` avec une similarité de **0,7293**, donc
au-dessus du τ initial de 0,70. Cause identifiée : deux sigles de trois lettres,
encodés hors contexte, se ressemblent par leur forme et non par leur sens.

**Le trou que ce cas révèle.** L'étape 3 de la section 11 dit de « vérifier à la main
une vingtaine de paires étiquetées SEMANTIC pour repérer les faux rapprochements
évidents », mais elle ne dit **pas ce qu'on fait quand on en trouve**. Décider après
avoir vu les paires reviendrait à choisir la correction qui arrange le score. La règle
est donc fixée **maintenant**, avant le calcul des bornes et avant toute mesure de τ.

**Décision, en trois points.**

1. **La grille de τ est étendue** de `{0,50 ; 0,55 ; 0,60 ; 0,65 ; 0,70 ; 0,75}` à
   `{0,50 ; 0,55 ; 0,60 ; 0,65 ; 0,70 ; 0,75 ; 0,80 ; 0,85}`. Justification écrite
   d'avance : sur le développement, des sigles courts atteignent des similarités de
   l'ordre de 0,73 sans aucun lien de sens, et une grille qui s'arrêtait à 0,75
   n'aurait pas permis de les éliminer.

2. **Règle de l'étape 3.** Si la vérification à la main trouve, au τ retenu par le
   NDCG@5, des faux rapprochements évidents, on retient **le plus petit τ de la grille
   qui les élimine tous**. Chaque paire jugée et chaque décision sont consignées, avec
   la similarité mesurée, dans `evaluation/results/`.

3. **Ce qui compte comme « faux ».** Deux compétences **sans lien de sens** —
   `aws` et `UML`. Deux compétences **proches** — `github` et `gitlab` — ne sont **pas**
   des erreurs : c'est exactement ce que l'étiquette `SEMANTIC` doit capturer, avec un
   crédit partiel mᵢ = simᵢ. La règle « proche n'est pas présent » de la section 19.2
   s'adresse aux **annotatrices**, pas au moteur ; les confondre viderait la branche
   sémantique de sa raison d'être et ferait perdre d'avance la question QR1.

**Option écartée pour l'instant : l'encodage contextuel.** Encoder « AWS (cloud) »
plutôt que « AWS », en utilisant la catégorie déjà présente dans `skills.yaml`, serait
plus juste sur le fond. Mais c'est un **nouveau choix de conception**, qui demanderait
d'être testé, et le tester ferait un cinquième réglage sur 6 CV (voir D-021). Reporté
en perspective, ou variante à essayer **seulement** s'il reste du temps après le
13 décembre, et **sur le développement uniquement**.

**Ce que la décision coûte.** Un τ élevé réduit le nombre d'étiquettes `SEMANTIC`,
donc rapproche l'hybride d'un matching exact et alias. Si le τ retenu était 0,85,
il faudrait l'écrire au rapport : la branche sémantique contribuerait peu, et la
réponse à QR1 porterait alors surtout sur la normalisation. C'est un résultat
possible, à rapporter tel quel, pas à éviter.

### D-025 — Note gardée pour SYN-09 × JOB-19 : 0

**Contexte.** `annotations_A1.csv` a contenu deux lignes pour `SYN-09__JOB-19` avec des
notes **différentes**, 0 et 1, et deux commentaires distincts. Le conflit a été détecté
le 2026-12-02 par le contrôle de complétude, et non au moment de la saisie.

**Décision.** La note **0** est retenue, avec son commentaire : « Aucune compétence
C#/.NET, SQL Server, Git, développement web ou automatisation du déploiement n'est
mentionnée. »

**Raison.** `SYN-09` est un profil électronique (C/C++, MATLAB, traitement du signal) ;
`JOB-19` est un stage DevOps .NET centré sur le packaging et le déploiement. Aucune
exigence principale de l'offre n'est présente dans le CV. L'échelle de la section 19.1
réserve la note 1 au cas « quelques éléments transférables » : la seconde ligne
invoquait « C/C++ et systèmes connectés », qui ne sont transférables vers aucune des
exigences nommées par `JOB-19`. La règle de la section 19.2 — en cas d'hésitation,
retenir la note la plus basse — conduit au même choix.

**Point de méthode.** Cette résolution est postérieure à la campagne d'annotation.
Elle porte sur **une** paire de développement, qui n'entre dans aucune mesure d'accord
(la paire n'est pas doublement annotée) et ne change donc pas le kappa de 0,8613. Les
deux lignes d'origine sont conservées dans l'historique Git, conformément à la section
19.3 qui veut que les notes brutes ne soient jamais perdues.

### D-024 — JOB-04 est évaluée dans le corpus bien qu'elle ne nomme que 2 compétences

**Décision.** `JOB-04` (stage WordPress / Elementor) reste dans les 30 offres du
corpus et sera classée comme les autres, alors que le même texte, collé dans
l'analyse ponctuelle, serait **refusé** par la règle des 3 compétences.

**Lecture de la règle.** La section 7.6 écrit : une offre de moins de 3 compétences
« est refusée **à la publication**, ou **l'analyse ponctuelle** renvoie un message ».
Elle ne parle pas du corpus, qui est figé et chargé par script. Le moteur applique
donc le seuil sur les deux parcours nommés, et le chargement du corpus passe
explicitement `exiger_minimum=False`.

**Pourquoi c'est défendable.** L'extracteur trouve sur `JOB-04` **exactement** ses
deux `gold_skills`, `wordpress` et `elementor` : précision et rappel valent 1 sur
cette offre. Le seuil des 3 compétences n'est pas un contrôle de qualité de
l'extraction, c'est un garde-fou d'expérience utilisateur — il évite de rendre un
score trompeur à quelqu'un qui a collé une offre non technique. Retirer `JOB-04` du
corpus pour satisfaire une règle qui ne la visait pas ferait passer le corpus à 29
offres et changerait toutes les métriques, sans gain de validité. L'offre était déjà
signalée comme « offre frontière » dans la section 36.

**Incohérence apparente assumée, à écrire au rapport.** La règle d'identité de la
section 17.1 — même texte, même score, quel que soit le parcours — n'est pas violée :
quand `JOB-04` est scorée, elle l'est de façon identique dans les deux cas. Ce qui
diffère, c'est l'autorisation de la scorer. C'est une différence de **politique**, pas
de calcul. Un test le vérifie : `JOB-04` est la seule offre du corpus sous le seuil,
et si une autre s'y ajoutait, c'est que le dictionnaire ou les frontières auraient
dérivé.

### D-023 — Pas de métrique supplémentaire : NDCG@5 reste la seule métrique de rang

**Décision.** On **renonce** au NDCG sur le classement complet (NDCG@30), envisagé
comme métrique supplémentaire. Les métriques restent exactement celles de la section
21 : P@5, R@5, NDCG@5.

**Raison.** Avec 30 offres par CV et au plus 4 offres pertinentes, un NDCG@30 est
dominé par le rang des 26 offres non pertinentes, dont les notes sont massivement 0 et
1 (72 % du corpus annoté). Il mesurerait donc surtout la capacité à ordonner des
offres qui ne conviennent pas, question qui n'intéresse pas un candidat et qui ne
figure dans aucune des questions de recherche. Il serait aussi mécaniquement très
élevé et très peu discriminant, ce qui donnerait une impression de succès sans
contenu.

**Raison de forme, au moins aussi importante.** La décision est prise **avant toute
exécution**. Ajouter une métrique après avoir vu les résultats de P@5, R@5 et NDCG@5
serait du choix de métrique a posteriori, c'est-à-dire la façon la plus simple de
fabriquer un résultat favorable. Fixer la liste maintenant et ne plus y toucher est ce
qui rend les trois chiffres interprétables.

**Réversible jusqu'au gel seulement.** Si l'étudiante veut finalement un NDCG@30, la
décision doit être prise et consignée **avant** `frozen.yaml`, jamais après.

### D-022 — NDCG@5 sur 12 CV de test, P@5 et R@5 sur 10

**Décision.** Les trois métriques de la section 21 ne portent pas sur le même nombre
de CV, et les tableaux du rapport doivent l'écrire explicitement :

| Métrique | CV de test | Raison |
|---|---|---|
| NDCG@5 | **12** | calculable dès qu'une note est non nulle |
| P@5 | **10** | `CVT-02` et `CVT-08` exclus (section 21) |
| R@5 | **10** | idem |

**Vérification du 2026-12-02.** `CVT-02` et `CVT-08` n'ont aucune offre de note ≥ 3,
donc aucune offre « pertinente » au sens de P@5 et R@5, et la section 21 les exclut de
ces deux moyennes. Mais leurs notes ne sont pas toutes nulles — `CVT-02` porte des 1 et
des 2, `CVT-08` des 0,5 à 2 — donc leur IDCG@5 est strictement positif et **NDCG@5 est
bien défini**. Vérifié par le calcul : `ndcg_score` rend 1,000 sur leur classement
idéal, ce qui confirme que le dénominateur n'est pas nul.

Les exclure du NDCG@5 serait une perte d'information : pour ces deux CV, la question
« le moteur met-il en tête les offres notées 2 plutôt que celles notées 0 ? » a un sens
et une réponse. Côté développement, `SYN-02` est dans le même cas.

**Conséquence sur la lecture.** Les comparaisons avec B1 et B2, le décompte des CV
gagnés / à égalité / perdus et le test de Wilcoxon indicatif portent sur **12 CV** pour
le NDCG@5 et sur **10** pour P@5 et R@5. Un tableau qui mélangerait les deux effectifs
serait faux.

### D-021 — Aucune comparaison de modèle d'embeddings : le modèle prévu est gardé tel quel

**Décision.** On **renonce** à la comparaison de la section 12 avec une alternative de
même dimension (`multilingual-e5-small` était l'exemple cité). Le modèle
`paraphrase-multilingual-MiniLM-L12-v2` est gardé sans mise en concurrence. Décision
prise **avant tout téléchargement**.

**Raison principale, et ce n'est pas le temps.** Le réglage porte déjà sur trois
familles de paramètres — les quatre bornes de calibration, τ, et les jeux de poids
A/B/C rétablis par D-020 — toutes ajustées sur les **6 CV de développement** qui
gardent au moins une offre pertinente. Choisir en plus le modèle sur ces mêmes 6 CV
serait un quatrième réglage sur un échantillon minuscule : la probabilité de retenir
celui qui gagne par hasard devient élevée, et l'on ne pourrait pas distinguer un
meilleur modèle d'un meilleur ajustement au bruit. Renoncer à ce choix **réduit** le
surapprentissage au lieu de l'augmenter.

**Raison technique.** Les modèles de la famille e5 attendent des préfixes
(`query:` et `passage:`) appliqués différemment selon le rôle de chaque texte. Un
oubli ou une inversion de préfixe dégrade silencieusement les similarités, sans erreur
ni message. C'est une source de faux résultats difficile à détecter, pour un gain
incertain.

**Limite à écrire au rapport.** Les résultats dépendent d'un modèle d'embeddings unique
et non comparé. On ne sait donc pas quelle part des performances lui revient, et la
section 12 annonçait une comparaison qui n'a pas eu lieu. C'est une limite déclarée,
pas un oubli.

### D-020 — Réglage des poids A, B et C rétabli ; autres coupes de D-014 maintenues

**Décision.** L'étape 4 de la section 11 — essayer les trois jeux de poids
**A** = 60/20/10/10, **B** = 70/15/5/10, **C** = 50/25/10/15 et retenir le meilleur
NDCG@5 moyen sur le développement — est **rétablie**. D-014 l'avait coupée au profit
de « poids A fixes ». Toutes les autres coupes de D-014 restent en vigueur : une seule
page d'interface, publication par script, module de conditions abandonné, LLM local
abandonné.

**Prochain point d'étape : le 13 décembre.** C'est à cette date qu'on décide si le
réglage des poids est terminé ou si l'on retombe sur les poids A, qui restent la
solution de repli documentée.

**Raison du rétablissement.** Les trois jalons d'annotation de la section 19 sont
franchis, mesurés le 2026-12-02 par `evaluation/scripts/check_annotations.py` :
570 paires sur 570 attendues, 100 paires doubles, kappa quadratique 0,8613. Le
chemin critique n'est donc plus l'annotation mais le code, et l'étape 4 ne coûte que
deux exécutions supplémentaires du classement sur le développement — pas de travail
humain. La couper privait l'évaluation d'une information que la question de recherche
QR2 réclame : sans elle, on ne peut rien dire sur la sensibilité du classement à la
pondération, et les poids retenus resteraient des valeurs posées a priori.

**Ce qui ne change pas.** Le réglage se fait **sur le développement uniquement**
(section 11), sans optimisation automatique ni grid search : trois jeux de poids
nommés d'avance, pas une recherche. En cas d'égalité de NDCG@5, on garde **A**, qui
est le jeu de référence du cahier des charges. Si le temps manque le 13 décembre, on
garde A et on le documente, exactement comme la section 11 le prévoyait.

**Limite introduite, à écrire au rapport.** Le réglage des poids s'ajoute à celui de
τ et des quatre bornes de calibration, tous sur le **même** ensemble de
développement. Et le contrôle 4 du 2026-12-02 montre que cet ensemble est plus mince
qu'annoncé : sur 7 CV de développement annotés, **6 seulement** gardent au moins une
offre pertinente (`SYN-02` n'en a aucune). Trois familles d'hyperparamètres réglées
sur 6 CV, c'est un risque de surapprentissage réel, et c'est la raison pour laquelle
le test reste intouché jusqu'au gel.

### D-019 — Bornes de calibration séparées pour le global et les projets

**Décision.** La section 9.5 est tranchée dans le sens des **bornes séparées** :
`(a_global, b_global)` pour les similarités CV × offre, `(a_proj, b_proj)` pour les
similarités projet × offre. Les quatre valeurs sont les centiles 5 et 95 calculés sur
le **développement uniquement**, et figées dans `config/frozen.yaml`.

**Raison.** Les deux distributions ne sont pas comparables. Un embedding de CV entier
face à un embedding d'offre entière met en regard deux textes longs et hétérogènes ;
un embedding de projet face à une offre met en regard un texte court et ciblé. Des
bornes communes écraseraient l'une des deux échelles : si les similarités projet sont
en moyenne plus basses, `cal` les ramènerait toutes près de 0 et `S_projects` perdrait
tout pouvoir de discrimination — ce qui ferait échouer l'ablation `- S_projects` de la
section 23 pour une raison technique et non pour une raison de fond.

**Coût accepté.** Deux paires de bornes au lieu d'une, donc deux fois plus de
paramètres calibrés sur 10 CV de développement. C'est une limite à écrire au rapport :
les bornes sont estimées sur un échantillon petit, et un échantillon petit rend des
centiles instables. Elles ne sont jamais recalculées sur le test.

**Portée.** `matching_engine/config.py` lisait déjà les deux formes sans trancher
(commit `4ea44e1`). Aucun code n'est à défaire ; c'est le remplissage de
`config/frozen.yaml` qui applique la décision.

### D-018 — Une compétence à la fois requise et souhaitée est comptée comme requise

**Décision.** Quand une même compétence apparaît à la fois sous un marqueur `required`
et sous un marqueur `preferred` dans la même offre, elle reçoit le poids **required**
(wᵢ = 2). Pas de règle du marqueur le plus proche, pas de poids intermédiaire.

**Raison.** Trois raisons convergentes.
1. La section 7.6 fixe déjà `required` comme valeur **par défaut** ; prendre le poids
   le plus fort en cas de conflit prolonge cette règle au lieu d'en ajouter une autre.
2. La proposition concurrente — « le marqueur le plus proche de l'occurrence
   l'emporte » — demandait de mesurer une distance dans le texte. Cette distance
   dépend de la mise en page, donc du hasard de la rédaction de l'offre : deux
   formulations équivalentes donneraient deux poids différents, ce qui contredit le
   déterminisme annoncé en section 7.
3. Le cas est **rare et peu influent**. Il n'est documenté que sur `JOB-21` (LLM et
   RAG). Et sur les **30 offres du corpus, 8 seulement** portent un marqueur
   `preferred` dans leur description — `JOB-01`, `JOB-02`, `JOB-04`, `JOB-21`,
   `JOB-22`, `JOB-26`, `JOB-27`, `JOB-29` (comptage du 2026-12-02 sur les marqueurs
   de la section 7.6 : « souhaité », « un plus », « atout », « nice to have »,
   « preferred », « apprécié »). Le paramètre `skill_weights {required: 2,
   preferred: 1}` est donc presque inerte sur ce corpus, et une règle sophistiquée
   pour un paramètre inerte serait du travail perdu.

> **Correction du 2026-12-02.** Ce paragraphe annonçait d'abord « 6 offres sur 27 ».
> Les deux nombres étaient faux : « 27 » était un dénominateur périmé, resté d'un
> moment de la collecte où le corpus n'était pas complet, et « 6 » n'avait jamais été
> recompté. Le comptage a été refait sur les 30 offres. **Aucune offre n'est écartée
> du corpus : les 30 comptent**, et aucune décision de retrait n'existe.

**Limite à écrire au rapport.** La quasi-absence de marqueurs `preferred` dans le
corpus réel signifie que la distinction required / preferred n'est pas réellement
éprouvée par l'évaluation. Ce n'est pas un défaut du moteur, c'est une propriété des
offres collectées.

### D-017 — Compétences alternatives « X ou Y » : formule inchangée, limite documentée

**Décision.** L'option (b) de la section 9.1 est retenue. Les compétences listées au
choix dans une offre ne sont **pas** regroupées : chacune compte comme une compétence
distincte dans `S_skills`, avec son propre poids. Aucune détection de groupe
« l'un ou l'autre » n'est implémentée.

**Raison.** Le regroupement demandait de détecter des séparateurs qui, dans les quatre
cas réels du corpus, ne se ressemblent pas :

| Offre | Écriture | Séparateur |
|---|---|---|
| `JOB-24` | « Flutter **ou** React Native » | le mot « ou », explicite |
| `JOB-05` / `JOB-06` | « Spring Boot - Angular » | tiret |
| `JOB-07` | « GitLab CI / GitHub Actions » | barre oblique |
| `JOB-08` | « Odoo / ERPNext » | barre oblique |

Or le tiret et la barre oblique servent aussi, et plus souvent, à énumérer des
compétences **toutes** requises (« Java - Spring - PostgreSQL »). Une règle fondée sur
ces séparateurs produirait des regroupements faux sur des offres où les compétences ne
sont pas alternatives, et un faux regroupement est plus grave qu'une absence de
regroupement : il accorderait le crédit d'une compétence absente à un candidat qui ne
la possède pas, ce qui contredit la section 19.2 (« proche n'est pas présent »).
Un seul cas sur quatre portait le mot « ou » : la règle n'aurait couvert qu'un quart
du problème au prix d'un risque de faux positifs sur l'ensemble du corpus.

**Conséquence assumée, à écrire au rapport.** La formule pénalise un candidat qui
maîtrise une seule des alternatives proposées. Sur `JOB-24`, un candidat qui connaît
Flutter mais pas React Native voit son `S_skills` baisser alors que l'offre se
satisferait de Flutter.

La portée exacte de l'argument : **sur les offres à alternatives**, le biais de D-017
va toujours vers la sous-estimation ; l'hybride n'y est jamais avantagé, il peut
seulement être pénalisé. L'argument s'arrête là.

> **Ce qu'il ne faut PAS en dire.** « Le moteur n'accorde jamais un score immérité »
> serait faux, et faux de façon repérable à la soutenance : la branche `SEMANTIC`
> (section 8) peut rapprocher à tort deux compétences éloignées et gonfler un score,
> indépendamment de toute alternative. C'est précisément ce que l'étape 3 de la
> section 11 cherche à repérer — la vérification à la main d'une vingtaine de paires
> étiquetées `SEMANTIC`. Ne jamais généraliser D-017 au-delà des offres à
> alternatives.

**Perspective hors M1.** Détecter les alternatives demanderait une analyse syntaxique
de la phrase de l'offre, ou une annotation manuelle des groupes dans les 30 offres.
Les deux sont hors du périmètre de 12 semaines.

### D-016 — Aucune validation par l'encadrant : ce qui est figé l'est sans relecture

**Décision.** L'encadrant ne relira pas les documents avant la version finale.
Trois éléments que la spécification annonçait comme « à valider » sont donc figés
**sans validation externe**, et le rapport doit le dire ainsi.

| Élément | Statut réel |
|---|---|
| `ai-engine/data/education_domains.yaml` | figé en l'état, brouillon v0.1, **non relu** |
| Guide d'annotation | utilisé tel quel ; l'annotation est de toute façon terminée |
| Formulaire de consentement | sans objet depuis D-013 |

**Pourquoi ça compte pour `education_domains.yaml`.** Ce fichier est la source
unique de `S_education`, l'un des quatre sous-scores (section 9.3). Sa matrice de
7 domaines de formation × 12 domaines d'offre a été écrite d'un seul jet et n'a
jamais été discutée. Deux faiblesses déjà identifiées pendant la collecte :

- la colonne `autre` vaut 0.0 pour les sept domaines de formation, ce qui rend
  toute offre ainsi classée invisible pour `S_education` ;
- le modèle « un domaine par offre » ne sait pas exprimer les cas à cheval, repérés
  sur `JOB-12`, `JOB-14` et `JOB-17`, où une valeur de 0,5 aurait été plus juste.

**Conséquence, à écrire dans les limites.** `S_education` repose sur une matrice
rédigée par l'étudiante seule, sans relecture par un tiers. Elle pèse 0,10 du score
final, donc l'effet reste borné, mais la limite doit être déclarée plutôt que
passée sous silence.

**Ce qui est explicitement interdit** : écrire ou laisser entendre que l'encadrant
a validé quoi que ce soit (section 0.2).

---

## 2026-11-30

### D-015 — Règles anti-fuite de l'annotation et de la référence des CV

**Décision.** Les fichiers d'annotation et la feuille des compétences de référence
sont construits pour qu'aucune sortie du moteur ne puisse atteindre l'annotatrice.

**Fichiers de paires** (`evaluation/scripts/make_annotation_files.py`) :

- colonnes limitées à `pair_id, cv, job, split, annotator, score, comment` —
  aucune colonne de score, de similarité ni de classement ;
- les offres sont désignées par leur identifiant : l'annotatrice lit leur
  `description`, **jamais** leurs `gold_skills` ;
- l'ordre des offres est tiré au hasard **pour chaque CV**, par hachage SHA-256 de
  la graine `matchmycv-annot-2026`, donc reproductible et sans générateur
  pseudo-aléatoire ;
- le fichier de la seconde annotatrice ne contient que ses 100 paires, sans aucune
  note de la première. Aucune comparaison avant qu'elle ait terminé.

**Feuille des compétences de référence des CV**
(`evaluation/scripts/make_cv_gold_worksheet.py`) :

- elle ne contient **aucun texte de CV**. Sept des douze CV de test sont sur deux
  colonnes : le texte extrait en mélange l'ordre et ne reflète pas ce que lit un
  humain. L'annotatrice ouvre le PDF ;
- elle ne contient **aucune sortie de l'extracteur** : ni compétence détectée, ni
  suggestion, ni surlignage ;
- elle ne donne **aucun exemple de technologie**. Une première version citait deux
  graphies du dictionnaire en exemple de rédaction : retirée, pour la même raison
  que dans le prompt de génération des CV (D-013) ;
- un terme inconnu du dictionnaire est **signalé, jamais supprimé ni remplacé** par
  un terme connu. C'est l'annotatrice qui tranche. Ce sont ces cas que le F1 de QR3
  doit révéler, comme « réseaux » du côté des offres ;
- `skills.yaml` **ne change pas** à cause de ce qui est lu dans un CV de test
  (section 5.3).

**Séquence imposée.** `evaluation/gold/cv_skills_gold.json` est **commité avant**
que l'extracteur ne tourne sur un seul CVT, et le hash de ce commit est noté ici.
Jusqu'à la fin de l'annotation : aucun lancement du moteur ni des baselines sur les
CV de test, aucun score regardé. Si un outil affiche malgré tout un résultat
d'extraction ou de matching sur un CVT, l'incident est consigné dans ce journal.

> Hash du commit de `cv_skills_gold.json` : **067df8f** (2026-11-30). À partir de ce
> point, l'extracteur peut tourner sur les CV de test.

### D-014 — Coupes de périmètre décidées le 2026-11-30, et ce qui attend le 2 décembre

**Contexte.** Date de rendu fixée au **20 décembre 2026**, soit 20 jours. Le
planning initial en prévoyait 12 semaines, dont 9 restantes à ce stade.

**Décision en deux temps, parce que les deux questions n'ont pas la même nature.**

**Coupé dès maintenant, sans attendre** — ces choix ne dépendent pas de la vitesse
d'annotation, et les différer reviendrait à commencer des travaux qui seront
abandonnés :

| Prévu | Retenu |
|---|---|
| 4 pages d'interface | **1 seule page** |
| Publication d'offres par formulaire | **script uniquement** |
| Module de conditions à vérifier (P1) | **abandonné** |
| LLM local (P1) | **abandonné** |
| Réglage des jeux de poids A, B et C | **poids A fixes** ; on ne règle que τ et les bornes de calibration |

**Reporté au 2 décembre au soir** — le volume d'annotation, qui dépend du rythme
réel et qu'il ne coûte rien d'observer 48 heures : 7 ou 6 CV de développement,
150 ou 100 paires doubles.

Critères fixés d'avance, pour que la décision soit une mesure et non une
impression. Deux critères au rouge sur trois déclenchent le MVP de secours
(section 33) :

| Mesure le 2 décembre au soir | Périmètre tenu | MVP de secours |
|---|---|---|
| Paires annotées en 2 jours | ≥ 100 | < 60 |
| Extraction fonctionnelle sur les `SYN-*` et les fixtures | oui | non |
| Créneau de calibration calé avec la seconde annotatrice | oui | non |

**CV de développement retirés de l'annotation**, choisis le 2026-11-30 **sur leurs
fiches et la répartition des domaines, sans avoir regardé le moindre score** :

- **`SYN-05`** (cybersécurité) : ce CV n'obtiendrait presque que des 0 et des 1, et
  aide donc peu à régler le classement ;
- **`SYN-06`** (mobile) : profil proche de `SYN-03`, et le mobile est déjà
  représenté au test par `CVT-08` ;
- **`SYN-10`** (hors domaine) : exclu des moyennes de toute façon ; son rôle de
  contrôle de robustesse n'a besoin que du score du moteur, pas d'une annotation.

**Conservés délibérément** : `SYN-02`, seul profil faible du développement — sans
lui, τ serait réglé uniquement sur de bons profils alors que le test en contient
plusieurs faibles (`CVT-02`, `CVT-12`) ; `SYN-07` et `SYN-09`, les deux CV sur deux
colonnes ; `SYN-08` et `SYN-09`, les deux profils voisins.

**Volume retenu : 19 CV × 30 offres = 570 paires.** Le nombre d'offres par CV n'est
pas réduit : le NDCG@5 suppose que chaque CV est noté face aux 30 offres. On retire
des CV, jamais des paires isolées.

> **Précision d'honnêteté** sur le choix de `SYN-05` et `SYN-06` : il s'appuyait sur
> la répartition *prévue* des domaines du corpus, pas sur les 30 offres finales.
> Il reste sans fuite — aucun score, aucune annotation, aucun résultat de test
> n'est entré dans ce choix.

### D-013 — Le jeu de test est composé de CV synthétiques, et c'est déclaré

**Décision.** Les 12 CV de test sont **synthétiques**, générés par ChatGPT à partir
de fiches de profil, et non de vrais CV d'étudiants anonymisés comme le prévoyait
la section 5.2. Ils sont nommés **`CVT-01` à `CVT-12`** — le préfixe `CVT` signale
le statut dès le nom du fichier.

**Raison.** La collecte de vrais CV exige un consentement écrit (section 27) et un
formulaire validé par l'encadrant, toujours en attente. Le délai était incompatible
avec le planning. Plutôt que de retarder l'annotation, qui bloque tout le
développement du moteur, le test est constitué de CV synthétiques **déclarés comme
tels**.

**Pourquoi la déclaration est non négociable.** Présenter des CV générés comme de
vrais CV d'étudiants serait une falsification de données. « Montrez-moi les
formulaires de consentement » est la première chose qu'un jury demande. Déclaré,
c'est un choix de méthode défendable assorti d'une limite assumée. Le statut figure
dans `dataset/metadata/split.json`, dans `dataset/cvs/test/test_cvs_metadata.json`,
dans les métadonnées de chaque PDF, ici, et devra figurer dans le rapport.

**Ce que ça coûte, honnêtement.** La validité externe baisse. Des CV générés sont
plus propres et plus réguliers que de vrais CV : le F1 d'extraction et le NDCG
seront probablement meilleurs que dans la réalité. À écrire dans les limites
(section 31), à côté du risque R13 qui ne visait jusqu'ici que le développement.

**Ce qui est préservé.**

- **Un générateur différent de celui du développement.** `SYN-01` à `SYN-10`
  viennent de Claude, `CVT-01` à `CVT-12` de ChatGPT. Le moteur ne peut donc pas
  être réglé sur un style d'écriture qu'il retrouverait au test.
- **Aucun accès aux offres ni au dictionnaire.** Le prompt ne contient ni les
  offres du corpus, ni `skills.yaml`, ni aucun alias. Une première version citait
  deux alias en exemple (« Spring Boot » / « SpringBoot ») : elle a été corrigée
  avant la génération, et les CV concernés régénérés.
- **Le statut synthétique n'apparaît jamais dans le texte du document.**
  `pdfplumber` lit le texte des pages : une mention « CV synthétique » y serait
  extraite et fausserait la reconnaissance comme les embeddings. Elle est donc
  inscrite dans les champs Title, Subject et Keywords du PDF
  (`evaluation/scripts/tag_test_cvs.py`).
- **L'annotation de pertinence 0 à 4 et les compétences de référence des CV
  restent humaines.** Rien ne change de ce côté.

**Bénéfice inattendu.** Des CV sans donnée personnelle peuvent être **versionnés**.
`dataset/cvs/test/` n'est donc pas dans le `.gitignore`, contrairement à `raw/` et
`anonymized/`. Toute l'évaluation devient reproductible depuis un clone propre, ce
qu'exigent les sections 25 et 29 et qui aurait été **impossible** avec de vrais CV.

**Ce qu'il resterait à faire pour regagner de la crédibilité.** Même trois ou quatre
vrais CV dans le test changeraient beaucoup : on pourrait vérifier si les résultats
sur les vrais CV ressemblent à ceux sur les synthétiques. Un formulaire d'une page
envoyé à cinq camarades se règle en deux jours. À tenter si le calendrier le permet.

### D-012 — Rédaction des `gold_skills` : qui, et sur combien d'offres

**Décision.** Deux voies, par ordre de préférence.

1. **La seconde annotatrice rédige les `gold_skills` des 30 offres.** C'est la
   meilleure option : elle résout à la fois le temps et l'indépendance, puisqu'elle
   n'a pas vu les sorties de l'extracteur affichées pendant la collecte.
2. **À défaut, un sous-ensemble de 12 offres**, tiré d'avance et figé dans
   `evaluation/gold/gold_offers_sample.json`.

**Raison du sous-ensemble.** La section 22 désigne la mesure côté **CV** comme
principale pour QR3 : les `gold_skills` des offres « permettent la même mesure côté
offres », c'est-à-dire un complément. Couvrir 12 offres sur 30 donne une mesure
valable pour un tiers du travail, à condition que l'échantillon soit tiré avant
toute lecture et déclaré tel quel.

**Plan de sondage : stratifié par domaine**, une offre par domaine au minimum puis
les places restantes aux domaines les plus fournis. Le tirage repose sur
`sha256("graine:id")` et non sur un générateur pseudo-aléatoire : il est identique
en Python et en JavaScript et se reproduit à l'infini
(`python evaluation/scripts/sample_gold_offers.py --verifier`).

**Pourquoi pas un tirage simple.** Un tirage simple de même taille a été calculé en
premier ; il laissait **data, frontend et reseaux sans aucune offre**. Avec 11
domaines pour 30 offres, les domaines à une ou deux offres sortent souvent vides et
le F1 ne dit alors rien à leur sujet. Le tirage simple écarté est conservé dans le
fichier d'échantillon, sous `tirage_simple_ecarte`, pour que le changement de plan
soit vérifiable.

> **Point d'honnêteté.** Le plan a été changé **après** avoir vu le résultat du
> tirage simple. Le motif est méthodologique — la couverture des domaines — et non
> un choix d'offres plus faciles : aucune offre n'avait été lue à ce stade, et les
> deux tirages sont publiés côte à côte. Mais la séquence est consignée ici pour que
> personne n'ait à la deviner.

**Répartition des rôles, dans les deux voies.** Le **jugement** reste humain :
qu'est-ce qui est une compétence, est-elle requise ou souhaitée, qu'est-ce qui
relève des conditions. La **recherche de l'identifiant canonique** est mécanique et
revient à `evaluation/scripts/apply_gold_worksheet.py`. Claude ne rédige aucun
`gold_skills` : il a construit le dictionnaire et exécuté l'extraction sur ces
offres, donc sa lecture ne peut pas servir de référence pour mesurer sa propre
extraction (sections 0.2 et 6.3).

**Outillage livré.** `evaluation/gold/gold_worksheet.md` (les 30 offres, texte mis
en forme et champs vides), `sample_gold_offers.py` (tirage reproductible),
`apply_gold_worksheet.py` (conversion et injection), `check_gold_ids.py` (contrôle).

### D-010 — `skills.yaml` : la casse devient une propriété de l'alias, plus de l'entrée

**Décision.** Suppression du drapeau `case_sensitive`. Deux listes désormais :
`aliases` (comparaison insensible à la casse) et `aliases_cs` (sensible). Format
v0.22.

**Raison.** Le drapeau s'appliquait à l'entrée entière. L'activer pour un sigle
court cassait tous les alias longs de la même entrée : `machine-learning` portait
`case_sensitive: true` à cause de « ML », si bien que **« Machine Learning » n'était
pas reconnu**. Neuf entrées et dix-huit alias longs étaient touchés (`go`/« Golang »,
`rag`/« Retrieval-Augmented Generation », `oracle-db`/« Oracle Database »,
`vision-transformer`/« Vision Transformer », `c`, `r-lang`, `express`, `tableau`).

**Impact mesuré.** Une seule occurrence perdue sur le corpus (`Express.js` dans
JOB-01), parce que les offres écrivent surtout des noms propres déjà capitalisés.
Mesure refaite le 2026-12-02 sur les **30** offres, inchangée : le chiffre annoncé
d'abord « sur les 27 offres » datait du 2026-11-29, quand la collecte n'était pas
terminée. Le risque réel portait sur les **CV**, où les sections compétences
capitalisent couramment « Machine Learning » ou « Apprentissage Automatique » :
autant de faux négatifs directs sur le F1 de QR3, non rattrapables après le gel.

**Conséquence.** `matching_engine` n'implémente plus qu'une seule règle de casse.
Le format du dictionnaire est fixé avant l'écriture du code, ce qui était le moment
le moins coûteux pour le changer.

### D-011 — ~~Le domaine `reseaux` restera vide~~ → **RÉVISÉE le 2026-11-30**

> **Révision (même jour).** `JOB-28` (Trinovatech, IoT & télécommunications) a été
> retenue en `reseaux` avec 8 compétences. **Le diagnostic ci-dessous était trop
> général.** Ce n'est pas le domaine réseaux qui échappe au dictionnaire : ce sont
> les offres d'**ingénierie d'infrastructure**, quel que soit leur domaine. Les deux
> offres Orange décrivaient des architectures télécom sans nommer d'outil (PS Core,
> APN, FH, FO) ; Trinovatech nomme ses protocoles (MQTT, BLE, Wi-Fi, LoRaWAN, 4G,
> TCP/IP, ESP32) et franchit le seuil sans difficulté.
>
> **Ce qui reste vrai, et qui est la vraie limite à déclarer** : une offre qui décrit
> une architecture au lieu de nommer des outils n'est pas extractible, et le corpus
> en exclut donc une classe entière — y compris des offres techniquement riches. La
> formulation corrigée figure dans la section 31 de la spécification du projet et dans
> `dataset/README.md`.
>
> **Leçon de méthode** : le diagnostic a été posé sur cinq cas tous issus du même
> type d'employeur (opérateurs télécom). Un échantillon homogène donne une
> explication qui paraît solide et qui généralise mal.

**Décision initiale (conservée pour la trace).** Cesser de chercher des offres pour
le domaine `reseaux` et documenter son absence comme une limite de couverture du
dictionnaire.

**Raison.** Cinq offres réseaux ou télécom examinées, cinq échecs. Les deux seules
véritables offres réseaux obtiennent **0 compétence extraite** : Orange Tunisie
DRS 010 (supervision des APN du réseau PS Core) et DRS 003 (inventaire FH/FO). Les
trois autres n'étaient pas des offres réseaux malgré le libellé de leur catégorie.
Le dictionnaire est un dictionnaire de technologies de **développement logiciel** ;
les offres d'ingénierie réseau décrivent des **architectures** (FH, FO, PS Core,
APN), pas des outils. Les faire entrer supposerait de créer des entrées de concepts,
ce que la règle C5 interdit.

**Alternative écartée.** Remplir `reseaux` avec des offres DevOps ou cybersécurité
mal étiquetées. Un jury accepte une limite de périmètre mesurée ; il n'accepte pas
un corpus où les étiquettes de domaine sont arrangées.

---

## 2026-11-29

### D-001 — Critères d'inclusion du corpus C1 à C6

**Décision.** Six critères écrits dans `dataset/README.md`, avec journal de collecte
et taux de rétention.

**Raison.** Plusieurs annonces réelles passaient les contrôles formels tout en étant
inutilisables : annonce parapluie sans exigences, offre hors domaine, série
d'annonces clonées, doublons entre plateformes. Documenter les exclusions transforme
un tri silencieux en élément de méthode.

### D-002 — C3 : écarter les annonces parapluie

**Décision.** Une offre doit décrire **un** poste avec des exigences techniques
identifiables.

**Raison.** L'annonce Amsys couvrait 11 domaines sans énoncer aucune exigence.
L'échelle d'annotation de la section 19.1 demande de noter « au regard des exigences
de cette offre » : sans exigences, l'annotatrice devrait en inventer, ce que la
section 19.2 interdit. **La règle des 3 compétences ne protège pas de ce cas** —
l'annonce en obtient 4, tirées de sa liste de domaines. Conservée en fixture comme
faux positif documenté du seuil.

### D-003 — C4 : plafond de 3 offres par entreprise et par gabarit

**Décision.** Au plus 3 offres par entreprise, et 3 par gabarit d'annonce. Étendu
ensuite à la **redondance de vecteur** : une offre qui n'apporte aucune compétence
absente du corpus est écartée même si elle est textuellement originale.

**Raison.** The Bridge publie des sujets numérotés partageant les mêmes compétences
requises. Pour un CV donné, `S_skills` et `S_education` y sont identiques : seuls
`S_projects` et `S_global` les distinguent, soit 0,30 du score. Avec 30 places,
chaque clone coûte une place à un domaine non couvert.

### D-004 — C5 : n'enrichir le dictionnaire que de technologies nommées

**Décision.** `skills.yaml` ne s'enrichit que de technologies que l'offre **nomme**.
Jamais d'un concept créé pour qu'une offre franchisse le seuil des 3 compétences.

**Raison.** Trois offres de suite n'avaient franchi le seuil que grâce à un ajout.
Sans cette règle, C5 ne refuse plus jamais rien : il suffit d'élargir le dictionnaire
jusqu'à ce que l'offre passe. La règle rend le seuil à nouveau contraignant.

**Cas antérieurs à la règle, à déclarer tels quels.** `JOB-08` et `JOB-11` ne
franchissent le seuil que grâce à `relational-database`, `pdf-generation` et
`data-science`, ajoutés avant son adoption. Décision en attente : les garder en
déclarant que la règle a été adoptée en cours de collecte (recommandé), ou les
retirer.

### D-005 — C6 : contrôle d'unicité et `source_url` systématique

**Décision.** Vérifier qu'une offre n'est pas déjà au corpus, par la référence de la
source, à défaut par le titre et l'entreprise.

**Raison.** Quatre doublons en une session, soit 10 % des offres examinées. Les pages
changent entre deux consultations (compteur de vues, « Publié 2j »), donc rien ne
les signale visuellement. Les deux voies du critère ont servi : référence SAP pour
le doublon Tunisie Telecom, titre + entreprise pour le doublon Nexor, faute d'URL.

### D-006 — Règle anti-masquage affinée

**Décision.** Le masquage d'un alias court par un alias long est **voulu** quand le
terme long est une compétence différente (`React Native` masque `React`, `C#` masque
`C`). Il est **nuisible** quand le terme long est une spécialisation qui contient
réellement la compétence courte : l'entrée `embedded-linux` n'a donc pas été créée.

**Raison.** Audit des 476 alias : 41 couples de masquage, dont 38 préexistants. La
première formulation de la règle — « ne jamais créer un alias long contenant le nom
d'une autre compétence » — aurait interdit des masquages corrects, ceux-là mêmes qui
appliquent la section 3 (« une compétence n'en implique jamais une autre »).

### D-007 — « api » nu refusé comme alias de `rest-api`

**Décision.** Ne jamais ajouter « api » seul aux alias de `rest-api`. Avertissement
permanent inscrit dans `skills.yaml`.

**Raison.** En français, « API » désigne aussi l'Automate Programmable Industriel,
déjà présent en alias de `plc`. Un alias nu créerait des faux positifs sur toutes les
offres d'automatisme et dégraderait le F1 d'extraction. Même raisonnement pour « VR »,
« Cloud », « réseaux » et « anomalies » nus.

### D-008 — Nouvelle catégorie `xr` dans `skills.yaml`

**Décision.** Créer la catégorie `xr` pour `unity`, `blender`, `openxr`,
`meta-quest`, `virtual-reality`.

**Raison.** Aucune liste de catégories n'est figée ailleurs dans le dépôt et la
catégorie n'intervient dans aucune formule de score (sections 9 et 16). Le coût est
nul, la lisibilité y gagne.

### D-009 — Gel du dictionnaire avec `frozen.yaml`

**Décision.** `skills.yaml` sera figé en même temps que `config/frozen.yaml`, à la
fin de la semaine 6, et plus modifié ensuite.

**Raison.** Le dictionnaire est passé de 154 à 223 compétences en une session. Sans
date de gel, on ne peut pas dire quelle version a produit les résultats rapportés.

---

## Décisions postérieures au gel

> Les décisions D-012 à D-051 sont consignées dans la spécification du projet §36, où elles ont
> été prises au fil du travail. Celle-ci est reportée ici **parce qu'elle touche
> une règle que ce journal porte explicitement** : l'absence de comptes.

### D-052 — Comptes entreprise pour publier une offre (2026-12-21)

**Décision.** Une offre ne peut plus être publiée que par une **entreprise
connectée**. Trois ajouts : la table `companies` (`V8`), quatre endpoints
(`POST /api/companies`, `POST /api/sessions`, `DELETE /api/sessions`,
`GET /api/companies/me`), et un écran de connexion / inscription. `POST /api/jobs`
**exige une session** et lit le propriétaire **dans la session**, jamais dans le
corps de la requête. Le reste de l'application — dépôt d'un CV, classement,
analyse d'une offre collée, catalogue — **reste sans compte, et le restera**.

**Qui l'a décidé.** L'étudiante, le 2026-12-21, après que la contradiction lui a
été signalée **avant toute ligne de code** : §0.3 interdit d'ajouter une
authentification sans validation, §27 justifie son absence par le caractère local
du MVP, §28 met « authentification, comptes entreprises, rôles » hors périmètre
M1, `V2__schema_initial.sql` écrit « **PAS DE TABLE `users`**, et ce n'est pas un
oubli », et **D-050 est sa propre décision du 9 décembre**, où elle avait choisi
« formulaire sans compte ». Sa demande vaut donc la validation que §0.3 exige, et
elle est tracée ici pour cette raison.

**Raison invoquée.** « Pas n'importe qui ne doit pouvoir publier une offre. » Le
besoin est réel et il était déjà écrit : §31 porte « publication sans
vérification de l'entreprise » comme une **limite**, et D-050 notait que, sans
comptes, rien n'empêche d'écraser l'offre d'une autre entreprise — raison pour
laquelle l'identifiant d'offre est généré par le serveur.

**Ce que le compte prouve, et ce qu'il ne prouve pas.** Il établit la
**propriété** d'une offre — qui l'a publiée — et **non l'identité** d'une
société. Rien ne vérifie qu'une adresse appartient à l'entreprise qu'elle nomme :
il n'y a ni courriel de confirmation, ni annuaire. **La limite de §31 ne bouge
donc pas**, et l'écran l'écrit noir sur blanc. Prétendre le contraire serait
exactement le défaut de D-047 — une interface qui affirme ce qu'elle ne fait pas.

**Les quatre protections, chacune avec son test.**

| Protection | Pourquoi | Test |
|---|---|---|
| Cookie `HttpOnly` + `SameSite=Strict` | Sans authentification, le cookie EST la preuve de propriété. `HttpOnly` l'empêche d'être lu par un script, `SameSite=Strict` l'empêche d'être joint depuis un autre site — c'est la parade CSRF, et sans elle il faudrait un jeton que ce MVP n'a pas | `CookieDeSessionTest` (4) |
| `changeSessionId()` à la connexion | Fixation de session : un identifiant obtenu **avant** la connexion resterait valable **après**, donc authentifié | `CompanyControllerTest.la_connexion_change_l_identifiant_de_session` |
| Même message pour adresse inconnue et mot de passe faux | Sinon il suffit d'essayer une adresse pour savoir si elle a un compte — énumération des entreprises inscrites | `CompanyServiceTest` et `CompanyControllerTest`, qui comparent les deux réponses **entre elles** |
| Mot de passe de 8 caractères, **vérifié côté serveur** | Un contrôle fait seulement à la frontière HTTP se contourne ; le service le refait | `CompanyServiceTest`, qui passe par le service et non par l'annotation |

**Ce qui est explicitement refusé.** Aucun compte pour les candidates, aucun
rôle, aucun espace entreprise au-delà du formulaire, aucune récupération de mot
de passe (elle demanderait l'envoi de courriels, donc une requête sortante que
§15 interdit), aucune modification ni suppression d'une offre publiée.
`spring-boot-starter-security` n'est **pas** utilisé : il verrouille tous les
endpoints par défaut, donc il aurait mis en péril le parcours candidate et les
135 tests Java existants. Seul `spring-security-crypto` est ajouté, pour BCrypt.

**Le mot de passe n'existe que haché.** BCrypt, sel par compte, et la contrainte
`mot_de_passe_hache` de `V8` (`length = 60`, préfixe `$2`) rend impossible
d'écrire un mot de passe en clair dans la colonne, y compris par un script.

**Deux écarts assumés avec le cahier des charges**, à reporter : §16 annonce
**9 tables** — il y en a **10**, et « pas de table `users` » reste vrai, le compte
étant celui d'une entreprise et non d'une personne ; §17.2 annonce **8 endpoints**
— il y en a **12**.

**Critère d'arrêt écrit d'avance**, et tenu : si l'authentification n'était pas
verte — tests compris — le mardi 22 décembre à midi, elle était abandonnée et
devenait une perspective, le rapport passant avant. Elle est verte le 21 au soir.

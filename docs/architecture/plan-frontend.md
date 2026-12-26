# Plan du front end — à valider avant d'écrire une ligne de code

> **Écrit pour l'étudiante et son encadrant**, comme document de validation. Il décrit les
> écrans, les composants, les appels à l'API, les états et l'accessibilité, pour que les choix
> se discutent avant d'être codés.
>
> **Validé le 2026-12-06**, avec six changements, tous intégrés ci-dessous : D-044 consignée,
> `react-router-dom` retenu et `react-query` écarté, types écrits à la main, preuves en clair
> plutôt qu'en popover, filtres du classement supprimés, et panneau de détail nourri par le
> classement sans second appel.
>
> **Refondu le 2026-12-15 (D-051)** : la mise en page de ce plan — barre latérale sombre,
> quatre écrans — a été remplacée par une barre de navigation horizontale, une page
> d'accueil distincte du dépôt, et une palette jaune. **Ce qui est décrit plus bas reste
> vrai des appels, des états, des règles et de l'accessibilité** ; seule la disposition a
> changé. Les composants partagés extraits à cette occasion (`EnTetePage`, `champs`,
> `etiquettes`, `libelles`, `BarreNavigation`, `PiedDePage`, `CarteExplication`,
> `EtapesParcours`, `FiltreOffres`, `Surligne`, `MarqueMatchMyCV`) ne figuraient pas dans ce
> plan : ils sortent de recopies constatées à l'écriture, et le détail est dans D-051.
>
> Dernière mise à jour : 2026-12-15. Pile demandée : React, Vite, Tailwind CSS, shadcn/ui.

---

## 0. Périmètre, et une contradiction à trancher

**Périmètre retenu (D-014) :** un seul type d'utilisateur, **la candidate**. Pas d'espace
entreprise, pas de publication d'offre, pas de comptes, pas d'authentification. Ce sont des
perspectives (§32), et l'avance prise ne les fait pas rentrer dans le périmètre.

**Contradiction à signaler, comme §37 l'exige.** Deux textes du dépôt ne disent pas la même
chose, et le plan ci-dessous suit un troisième :

| Source | Ce qu'elle dit |
|---|---|
| §18 de la spécification du projet | **4 pages**, dont « Publier une opportunité » (formulaire entreprise) |
| D-014 | réduction à **1 page**, publication par script, côté entreprise abandonné |
| Ce plan | **4 écrans, tous côté candidate** ; aucune publication |

Le plan n'est donc ni §18 ni D-014 à la lettre. Il garde la **réduction fonctionnelle** de
D-014 — qui portait sur le périmètre, pas sur le soin — et renonce à sa **réduction de
surface**, devenue inutile avec deux jours d'avance. C'est consigné en **D-044** (2026-12-06), parce qu'un
lecteur du rapport qui compare §18, D-014 et l'application trouverait sinon trois périmètres
différents sans explication.

**Ce que le front ne fait jamais**, et ce n'est pas négociable :

- **aucun calcul de score** (§15). Pas de moyenne, pas de pondération, pas de recomposition
  d'un sous-score. Les quatre poids du jeu B n'apparaissent nulle part dans le code du front :
  les afficher comme information est possible, les **appliquer** ne l'est pas.
- **aucun appel à FastAPI** (§15). Le front ne parle qu'à Spring Boot, qui est le seul
  propriétaire des données. FastAPI n'expose d'ailleurs aucun port.
- **aucun niveau de maîtrise** (§13). Jamais « Java : 95 % ». Une compétence est présente,
  proche ou absente, et on montre la **preuve**.
- **aucun mot interdit par §14** : « non éligible », « candidature impossible », « vous ne
  pouvez pas postuler », « rejeté ». Un refus porte sur un **document** ou une **entrée**,
  jamais sur une personne. Un test de lint sur les chaînes de caractères est prévu (§6).

---

## 1. Les quatre écrans

### Écran 1 — Accueil / dépôt du CV  (`/`)

Le point d'entrée. Glisser-déposer du PDF, ou sélection classique.

- Zone de dépôt, **plus un vrai `<input type="file">`** derrière un label : le glisser-déposer
  seul n'est pas accessible au clavier.
- Un champ **libellé** (par défaut `CV-01`), contraint comme côté serveur à
  `[A-Za-z0-9_-]{1,32}`. L'aide dit pourquoi : le libellé est **anonyme par construction**, et
  « Prénom Nom » est refusé (§27).
- Contrôles faits **côté client avant l'envoi**, pour éviter un aller-retour inutile : 5 Mo max,
  extension `.pdf`, signature `%PDF` lue sur les quatre premiers octets. Ils ne **remplacent**
  pas les contrôles du serveur, qui restent l'autorité — un contrôle de confort, pas de
  sécurité.
- Si un CV existe déjà en session, un raccourci « reprendre `CV-01` » plutôt qu'un nouveau
  dépôt.

### Écran 2 — Classement  (`/cv/:cvId/offres`)

Le catalogue classé pour ce CV, en **cartes**.

- Une carte par offre : intitulé, entreprise, type, domaine, **rang**, **score en %**, et les
  quatre sous-scores en **barres** (compétences, projets, formation, global).
- Le **rang** est affiché explicitement, et pour une raison mesurée : l'API rend des scores
  arrondis à 4 décimales (D-041), donc **deux offres peuvent porter le même pourcentage à
  l'écran** alors que leur ordre est juste — l'écart consécutif le plus serré mesuré au test
  vaut 1,38·10⁻⁵. Le rang rend l'ordre lisible sans laisser croire qu'il se déduit du nombre
  affiché.
- **Aucun filtre type ni domaine.** Avec sept offres ils n'apportent rien, et ils entrent en
  tension avec D-040, qui exige que le catalogue **entier** soit classé : un filtre donne à voir
  un sous-ensemble là où le critère demande l'exhaustivité. Perspective si le catalogue grandit.
- L'ordre vient de `POST /api/matches` et **n'est jamais retrié côté client** : le moteur
  départage les égalités par identifiant d'offre, et un second tri serait une seconde
  implémentation du classement.
- Un bandeau d'en-tête rappelle le CV courant, ses compétences reconnues (compte), et
  **`config_version`** — un score sans sa configuration n'est pas interprétable (§13).
- Deux entrées secondaires : « Voir mon CV » (écran 3bis) et « Analyser une offre externe »
  (écran 4).

### Écran 3 — Détail d'une offre, en panneau latéral  (`/cv/:cvId/offres/:offreId`)

**La vitrine de l'explicabilité.** C'est l'écran qui montre le cœur du projet, donc celui qui
mérite le plus de soin.

- Score, pourcentage, et les quatre sous-scores avec leur **libellé en clair** — pas seulement
  `S_global`.
- Les compétences de l'offre en **pastilles**, regroupées **requises d'abord, souhaitées
  ensuite** (§13), et dans chaque groupe : présentes, proches, manquantes.
- Chaque pastille porte **une icône en plus de la couleur** — exigence d'accessibilité, détaillée
  au §5 :

  | Étiquette | Sens | Icône | Détail affiché |
  |---|---|---|---|
  | `EXACT` | même identifiant, même écriture | ✓ | la section et l'extrait du CV |
  | `ALIAS` | même identifiant, autre écriture | ✓≈ | le terme du CV (« Postgres ») |
  | `SEMANTIC` | rapprochement au-dessus de τ | ~ | la compétence du CV **et la similarité** |
  | `MISSING` | sous τ, aucun crédit | ✕ | rien, ou la similarité mesurée si présente |

- **La preuve est écrite en clair sous chaque compétence**, et non cachée dans un popover.
  Trois raisons, et la première suffirait : elle est **visible à la projection et dans la
  vidéo** sans que personne ait à survoler quoi que ce soit — or c'est la démonstration même de
  l'explicabilité. Ensuite elle est accessible **par construction**, sans dépendre d'un
  déclencheur au focus. Enfin elle supprime un composant.
- Le panneau peut donc être long : c'est voulu. Il se parcourt au défilement, requises d'abord.
- **Badge « section incertaine »** quand `sectionReliable` est faux. À ne pas masquer : le
  découpage en colonnes est une limite connue (D-028), et taire la réserve donnerait une fausse
  impression de sûreté.
  **RÉSOLU le 2026-12-06 au soir : le champ existe désormais, porté par l'enveloppe.** Le
  paragraphe qui suit décrit l'état d'avant, conservé parce qu'il explique pourquoi le champ a
  dû être ajouté et ce que la jointure est — la réserve est reprise de la compétence du CV que
  `cv_skill` désigne, donc la même que celle dont viennent les preuves affichées ;
  l'enveloppe la transporte, elle ne la déduit pas. Le badge n'apparaît que sur `false` : sur
  `null`, il n'y a aucune compétence du CV en face, donc aucun découpage à qualifier.
  Conditions tenues : champ **ajouté** seulement, les **300 paires** identiques en local et
  dans l'image, et les tests de contrat des quatre couches dans le même commit. `V7` persiste
  la colonne pour que `GET /api/matches/{id}` rende la même chose que le classement.

  **État d'avant, pour mémoire — ce champ n'existait pas sur ce trajet.** Le moteur gelé
  aplatit les preuves d'un résultat de matching en chaînes de caractères
  (`scoring.Resultat.evidence: tuple[str, ...]`, et `explication()` les rend telles quelles —
  c'est d'ailleurs ce que montre l'exemple de §13). `sectionReliable` ne survit donc pas
  jusqu'à `POST /api/matches` : il n'est structuré que sur `GET /api/cvs/{id}`, où
  `schemas.Evidence` le transporte champ par champ. **Aucune des deux voies de contournement
  n'est prise sans décision** : reconstruire l'information côté front en recoupant le CV
  chargé serait la fabriquer plutôt que l'afficher, et la faire porter par l'enveloppe
  (jointure sur `competenceCv` dans `ai-engine/app/moteur.py`) modifierait le contrat que R9
  surveille, sur quatre couches. **Arbitrage rendu** : la première est écartée pour la raison
  donnée, la seconde est retenue et faite. Le panneau affiche **aussi** les `avertissements` du
  moteur, qui portent la réserve au niveau du CV : les deux se complètent, l'un dit où, l'autre
  dit que le découpage entier était douteux.
- **Avertissements du moteur** affichés tels quels (`warnings`). Mesure qui justifie cet
  écran : au test, **6 CV sur 12** sont signalés non fiables par le moteur lui-même.
- **`MISSING` ne se présente jamais comme « proche »**. τ = 0,85 et D-031 sont clairs : sous le
  seuil il n'y a rien. Si une similarité est présente sur un `MISSING`, elle s'affiche comme
  « mesurée sous le seuil », jamais comme un crédit partiel (V6 et §8).
- Panneau en `Sheet` shadcn/ui : fermeture par `Échap`, focus piégé, focus rendu à la carte
  d'origine à la fermeture.

### Écran 3bis — Mon CV  (`/cv/:cvId`)

Ce que le moteur a compris du CV, sans aucune offre. Compétences reconnues avec leurs preuves
et leurs écritures, projets détectés, formation et domaine rattaché, avertissements.

Utile à la démonstration : il sépare « ce que l'extraction a trouvé » de « ce que le matching
en fait », ce qui est exactement la distinction de QR3.

**Écrit le 2026-12-07, et c'est le seul écran où le badge « section incertaine » est complet.**
`GET /api/cvs/{id}` rend les preuves **structurées**, chacune avec sa section et son
`sectionReliable` : la réserve s'affiche donc **preuve par preuve**, et pas seulement au niveau
de la compétence comme dans l'écran 3 — où le moteur gelé aplatit les preuves en chaînes de
caractères, l'enveloppe ne pouvant y reconduire que la réserve de la compétence.

**Aucun appel réseau** : `POST /api/cvs` rend déjà la vue complète, la même que
`GET /api/cvs/{id}`. Le redemander ne changerait rien et ouvrirait la possibilité que les deux
réponses diffèrent.

**Mesuré en vrai le 2026-12-07** : sur `CV-demo-deux-colonnes.pdf` (`SYN-07`), 11 compétences,
2 projets, 1 formation et **aucun** avertissement — donc **le badge ne se voit pas sur les CV
de démonstration**. Il est exercé par les CV de test, dont 6 sur 12 sont signalés non fiables
(§31). À savoir avant la soutenance : ce n'est pas la démonstration qui montrera cette réserve.

### Écran 4 — Analyser une offre collée  (`/cv/:cvId/analyse`)

- Zone de texte, **compteur de caractères** et limite à **20 000** (§17.2). Le serveur refuse
  au-delà ; le front le dit **avant** l'envoi plutôt que de laisser partir une requête perdue.
- **Liste déroulante « Domaine de l'offre », facultative** (D-043), avec les douze valeurs.
  L'aide explique l'enjeu en une phrase : renseigné, le score est **exactement** celui qu'on
  obtiendrait si l'offre était au catalogue ; laissé vide, le sous-score de formation est
  **« non évaluable »**.
- Résultat présenté **comme l'écran 3**, à deux différences près :
  - une mention « ce résultat n'est pas enregistré » — c'est vrai (§17.1), et le dire évite que
    l'utilisatrice cherche à le retrouver ;
  - si `educationEvaluable` est faux, la barre « formation » affiche **« non évaluable :
    domaine non précisé »** et **non un zéro**. Distinction essentielle : un vrai zéro existe,
    celui du domaine `autre` (D-042), et confondre les deux ferait passer une absence
    d'information pour une mesure.

**Écrit le 2026-12-07.** Deux écarts avec ce plan, tous deux assumés et testés.

1. **Liste déroulante native** (`<select>`) et non le composant `Select` de shadcn. Un
   `<select>` est navigable au clavier et annoncé par un lecteur d'écran sans qu'on ait rien à
   écrire, et il reste pilotable dans un test (`selectOptions`). Pour un champ à douze valeurs
   fixes, la version stylée n'apporte rien et ajoute deux comportements à vérifier.
2. **« Non précisé » porte la valeur vide**, surtout pas `autre` : `autre` *est* un domaine, et
   son `S_education = 0` est une vraie mesure (D-042). Un test vérifie les deux, et qu'aucun
   domaine n'est transmis quand rien n'est précisé.

**Mesuré en vrai contre le backend le 2026-12-07**, sur la fixture
`avidea_qa_automatisation.txt` : avec `domain=genie-logiciel`, **48 %** et
`education = 1,0000`, `educationEvaluable = true` ; sans domaine, **43 %** et
`education = 0,0000`, `educationEvaluable = false`. `id` vaut `null` dans les deux cas — rien
n'est enregistré. Les clés JSON des deux réponses correspondent **exactement** à
`frontend/src/api/types.ts`, ce qu'aucun test ne vérifie encore : les types sont un miroir
écrit à la main (D-044).

---

## 2. Appels à l'API

Six endpoints, tous sur Spring Boot. `POST /api/jobs` n'est **pas** utilisé : la publication est
hors périmètre (D-014), le catalogue se charge par script.

| Écran | Appel | Entrée | Sortie utile |
|---|---|---|---|
| 1 | `POST /api/cvs` | multipart `file`, `label`, `synthetic` | `CvVue` (id, compétences, preuves, projets, formation, warnings) |
| 3bis | `GET /api/cvs/{id}` | — | `CvVue` |
| 2 **et 3** | `POST /api/matches` | `{cvId}` | `ClassementVue` : l'ordre **est** le classement, et chaque élément porte déjà les sous-scores, les étiquettes et les preuves |
| 3 (lien direct) | `POST /api/matches` | `{cvId, jobId}` | une offre seule — même score, c'est la règle d'identité |
| — | `GET /api/jobs` | — | **non utilisé** : le classement porte déjà titre, entreprise, type et domaine |
| — | `GET /api/matches/{id}` | — | **non utilisé** dans le parcours ; relecture d'un résultat enregistré |
| 4 | `POST /api/analyses` | `{cvId, jobText, domain?}` | `MatchVue` sans `id` : rien n'est enregistré |

**Le panneau de détail ne fait aucun second appel.** `ClassementVue.resultats` est une liste de
`MatchVue` complètes — `sousScores`, `competences` avec leurs `etiquette`, `similarite` et
`preuves`, `avertissements`, `educationEvaluable` — donc tout ce que le panneau affiche est
déjà là. Ce n'est pas qu'une économie de requête : un second appel pourrait rendre des valeurs
à 1e-6 près des premières (D-035, composition des lots d'encodage), et **la carte et son
panneau afficheraient alors deux nombres différents pour la même offre**. Une seule source,
donc aucune incohérence possible.

L'appel avec `jobId` sert **uniquement** au lien direct `/cv/:cvId/offres/:offreId` ouvert sans
passer par le classement — arrivée par URL, rechargement de page. La règle d'identité de §17.1
garantit qu'il donne le même résultat, et elle est **mesurée** sur les sept offres.

**Un seul client HTTP**, un module `api/` par endpoint, types TypeScript **écrits à la main en
miroir des DTO Java** (comme `AiContracts.java` l'est de `schemas.py`). Pas de génération depuis
l'OpenAPI dans un premier temps : une dépendance de build de plus pour sept appels.

**Tranché le 2026-12-06 : types écrits à la main**, et non générés depuis le
`springdoc-openapi` déjà présent. La génération supprimerait le risque de divergence, mais au
prix d'une étape de build pour sept appels. Le garde-fou reste un **test de contrat côté
Java**, comme pour `AiContracts.java` face à `schemas.py` (parade R9).

---

## 3. Composants

Tous les composants de base viennent de **shadcn/ui** (copiés dans le dépôt, pas une dépendance
opaque) : `Button`, `Card`, `Badge`, `Progress`, `Sheet`, `Select`, `Textarea`, `Skeleton`,
`Alert`, `Separator`. Ni `Popover` ni `Tooltip` : les preuves sont écrites en clair.

Composants propres au projet :

| Composant | Rôle | Note |
|---|---|---|
| `DepotCv` | glisser-déposer + input + libellé | contrôles de confort avant envoi |
| `CarteOffre` | une offre dans le classement | rang, %, 4 barres |
| `BarresSousScores` | les quatre sous-scores | gère le cas « non évaluable » |
| `PastilleCompetence` | une compétence + son étiquette | **icône + couleur + texte** |
| `PreuveCompetence` | la preuve tirée du CV | **en clair**, sous la pastille |
| `BadgeSectionIncertaine` | réserve de segmentation | `sectionFiable === false` dans le panneau (champ porté par l'enveloppe depuis le 2026-12-06), `sectionReliable === false` sur « Mon CV » |
| `AvertissementsMoteur` | les `warnings` | jamais masqués |
| `PanneauOffre` | le détail en `Sheet` | `Échap`, focus piégé |
| `ZoneOffreCollee` | texte + domaine facultatif | compteur 20 000 |
| `EtatChargement` / `EtatErreur` / `EtatVide` | les trois états | messages en français |

---

## 4. États de chargement et d'erreur

**Le chargement n'est pas un détail d'esthétique ici** : le dépôt d'un CV déclenche une
extraction PDF **et** l'encodage par le modèle. Le critère de §29 est « moins de 30 s », donc
plusieurs secondes sont normales, et une interface muette ferait croire à une panne.

- `POST /api/cvs` : barre de progression **déterminée** pour l'envoi du fichier, puis état
  **indéterminé** avec un libellé qui dit l'étape (« extraction du texte… », « reconnaissance des
  compétences… »). Le libellé est indicatif, pas une vraie télémétrie — et il faut le dire dans
  le code pour que personne ne le prenne pour une mesure.
- `POST /api/matches` sans `jobId` : squelettes de cartes (`Skeleton`), pas un écran blanc.
- Toute requête : **désactivation du bouton** pendant l'appel, pour qu'un double clic ne crée
  pas deux CV — et le serveur refuse de toute façon un libellé déjà pris (409).

**Les erreurs, avec le message du serveur et pas un message inventé.** Le serveur renvoie
`{status, message, timestamp}` ; le `message` est déjà rédigé pour être lu.

| Code | Cas | Ce que l'interface fait |
|---|---|---|
| 400 | libellé non anonyme, texte vide, domaine inconnu, corps invalide | message du serveur, à côté du champ fautif |
| 409 | libellé déjà pris | propose un autre libellé |
| 409 | catalogue vide | message du serveur, qui **dit quoi faire** |
| 413 | PDF de plus de 5 Mo | rappelle la limite |
| 415 | pas un PDF (signature ou type) | « ce fichier n'est pas un PDF » |
| 422 | PDF inexploitable, ou offre de moins de 3 compétences | message du moteur **tel quel** |
| 404 | CV, offre ou résultat inconnu | retour au classement |
| 503 | service d'analyse injoignable | « le service d'analyse n'est pas démarré », + bouton **Réessayer** |

Le **422 sur une offre trop pauvre** mérite une attention particulière : c'est un refus
**explicatif** (§7.6), pas un échec. L'interface doit rendre lisible « cette annonce ne nomme
pas assez de technologies pour être analysée » — les cas réels existent, un poste de relation
client intitulé « informaticien » par exemple.

---

## 5. Accessibilité

Pas une case à cocher : la moitié de ces points est **la condition** pour que l'explicabilité
soit réellement lisible.

> **Étape 6 faite le 2026-12-08.** Ce qui a été **mesuré**, et les deux défauts trouvés :
>
> - **Contraste.** Les 24 couples affichés ont été calculés (oklch → sRGB → luminance relative),
>   pas estimés. **Deux échecs réels**, corrigés : `semantic` sur sa pastille donnait **4,42**,
>   sous les 4,5 de WCAG 1.4.3 — seule des quatre étiquettes à échouer, et de peu, portée à
>   `L = 0.53` (4,81) ; et la bordure d'un **champ** donnait **1,20**, sous les 3:1 de WCAG
>   1.4.11. `--color-border` et `--color-input` partageaient une valeur et ont été **séparés** :
>   une bordure de carte est décorative, celle d'un champ est le seul indice visuel qui dit où
>   écrire. `input` est à **3,27** contre le fond. La mesure est devenue un test
>   (`src/test/contrastes.test.ts`, 26 cas) qui **lit `index.css`** et n'y recopie aucune valeur
>   — sinon il mesurerait des couleurs qui ne sont plus affichées. Contrôlé par mutation :
>   `semantic` remis à 0.55, le test échoue en nommant le rapport obtenu.
> - **Régions annoncées.** Il en manquait deux. Le classement arrive après plusieurs secondes
>   sans que rien ne bouge au clavier : une personne qui utilise un lecteur d'écran entendait
>   « Calcul en cours » **puis plus rien**. Idem pour le résultat d'une offre collée, qui
>   s'insère plus bas dans la page sans déplacer le focus. Les deux portent désormais
>   `role="status" aria-live="polite"` — `polite` et non `assertive` : l'attente est prévue, on
>   n'interrompt pas une lecture en cours.
> - **Un nom pour le score.** Sur une carte, le pourcentage était le **seul** nombre annoncé
>   sans dire de quoi il s'agit : un lecteur d'écran lisait les quatre sous-scores étiquetés,
>   puis « 49 pour cent ». Libellé ajouté.
>
> Ce qui était **déjà juste** et qu'il n'a pas fallu toucher : `<html lang="fr">`, les icônes
> décoratives en `aria-hidden`, `prefers-reduced-motion` réellement respecté (animations
> supprimées, pas raccourcies), le rang annoncé en `sr-only` sur chaque carte, les barres de
> sous-scores porteuses d'un texte équivalent, et le champ fichier masqué en `sr-only` plutôt
> que par `display: none`, qui l'aurait retiré de l'ordre de tabulation.

- **Jamais la couleur seule.** Les quatre étiquettes portent une **icône** et un **texte**.
  C'est la règle WCAG 1.4.1, et surtout : un jury qui projette sur un vidéoprojecteur pâle verra
  les icônes, pas les nuances de vert.
- **Contraste** : viser 4,5:1 sur le texte. Les palettes Tailwind par défaut ne le garantissent
  pas (`text-gray-400` sur blanc échoue) — à vérifier, pas à supposer.
- **Clavier** : tout atteignable sans souris. Le panneau latéral se ferme par `Échap`, piège le
  focus, et le rend à la carte d'origine. Les preuves s'ouvrent au **focus** autant qu'au survol.
- **Lecteurs d'écran** : `aria-live="polite"` sur les états de chargement et les erreurs ; les
  barres de sous-scores portent un texte équivalent (« compétences : 79 % »), parce qu'une barre
  seule ne se lit pas.
- **Images et icônes décoratives** en `aria-hidden`.
- **`prefers-reduced-motion`** respecté : les animations d'apparition sont supprimées, pas
  seulement raccourcies.
- **Langue** : `<html lang="fr">`, et tous les messages en français (§0.1).
- **Écran de portable** : la cible est **1366 × 768**, la résolution la plus probable le jour de
  la soutenance. Le panneau latéral passe en plein écran sous 768 px de large.

---

## 6. Tests

Vitest, comme §26 l'exige (« score, sous-scores, étiquettes, compétences manquantes »).

1. **Rendu des quatre étiquettes** : chacune a son icône, son texte et sa couleur ; un test
   vérifie qu'aucune ne se distingue **par la seule** couleur.
2. **`MISSING` n'est jamais présenté comme « proche »**, même avec une similarité (le cas existe
   depuis V6).
3. **Les sous-scores sont affichés, jamais recomposés** : un test donne des sous-scores
   incohérents avec le score et vérifie que l'affichage **ne corrige rien** — c'est le rôle du
   moteur, pas du front.
4. **`educationEvaluable === false`** affiche « non évaluable » et **non** `0 %` ; à `true` avec
   un sous-score nul (cas `autre`), affiche bien `0 %`.
5. **Vocabulaire interdit** : un test balaie les chaînes de l'interface et échoue sur « non
   éligible », « candidature impossible », « vous ne pouvez pas postuler », « rejeté ».
6. **Aucun niveau de maîtrise** affiché (§13).
7. **Les sept codes d'erreur** rendent le message du serveur, pas un texte inventé.
8. **L'ordre du classement n'est pas retrié** : deux offres au même pourcentage affiché gardent
   l'ordre de l'API.
9. **Ouvrir le panneau de détail ne déclenche aucun appel réseau** : le client HTTP est simulé,
   et le test échoue si une requête part. C'est ce qui garantit qu'une carte et son panneau ne
   peuvent pas afficher deux nombres différents.
10. **Les preuves sont dans le document**, pas derrière un déclencheur : le test les lit sans
    simuler ni survol ni focus.

---

## 7. Dépendances, et deux choix à valider

Dans la pile demandée : `react`, `react-dom`, `vite`, `tailwindcss`, et shadcn/ui (dont
`radix-ui`, `class-variance-authority`, `tailwind-merge`, `lucide-react` pour les icônes).

Deux ajouts **non nommés** par la consigne, donc soumis plutôt que décidés — §0.3 interdit de
changer l'architecture en silence. **Tranchés le 2026-12-06 :**

1. **`react-router-dom` — RETENU.** Les quatre écrans ont une URL, donc le bouton « retour » du
   navigateur fonctionne et un lien direct vers une offre s'ouvre. Les deux comptent en
   démonstration et en vidéo.
2. **`@tanstack/react-query` — ÉCARTÉ.** Pour sept appels, deux ou trois `hooks` écrits à la
   main suffisent, et une dépendance de moins est une dépendance de moins à figer dans
   `package-lock.json` (§25).

**~~Également à prévoir, et qui n'existe pas encore~~ — fait le 2026-12-08** : les services
`backend` et `frontend` sont dans `docker-compose.yml`, et ce sont les **seuls** à exposer un
port (§15) — `8080` pour Spring Boot, `8081` pour l'interface.

- **`backend/Dockerfile`** construit avec Maven **dans l'image** (la machine porte un Java 25,
  le projet cible 21) et son contexte est la **racine** du dépôt : l'application lit
  `database/migrations/`, `database/seeds/jobs/` et `config/frozen.yaml`, qui vivent hors de
  `backend/`. Profil `seed` actif, donc le catalogue se charge au démarrage — ce qui n'est
  tenable que depuis que le chargeur est idempotent (2026-12-07).
- **`frontend/Dockerfile`** construit avec `npm ci` (et non `install` : `package-lock.json` est
  un fichier de version figée, §25), puis sert les fichiers par nginx. `nginx.conf` relaie
  `/api` vers `backend`, donc **le navigateur ne voit qu'une seule origine** et le code du front
  garde des chemins relatifs, exactement comme avec le proxy de Vite. Le `try_files` est
  nécessaire : sans lui, recharger `/classement/JOB-103` rendrait un 404 au lieu de l'écran.
- **Le CORS de §27 n'existait pas** et il est écrit : `ConfigurationCors`, limité à une liste
  courte et explicite, jamais un joker — le MVP n'a aucune authentification, donc une origine
  autorisée est une origine qui peut lire et écrire par l'API. **Il n'est exercé dans aucun des
  deux modes prévus**, puisque les deux passent par un relais ; il couvre le cas où le front
  serait servi depuis une autre origine. Son test donne des origines **de test** et vérifie
  surtout qu'une origine inconnue est **refusée** : sans cette moitié, une configuration qui
  autorise tout le monde passerait.

---

## 8. Découpage du travail

| Étape | Contenu | Pourquoi dans cet ordre |
|---|---|---|
| 1 | Projet Vite + Tailwind + shadcn, client HTTP, types en miroir des DTO | rien ne s'affiche sans ça |
| 2 | Écran 1 et `POST /api/cvs`, avec les trois états | c'est le seul écran dont tous les autres dépendent |
| 3 | Écran 2, cartes et barres | premier écran montrable |
| 4 | **Écran 3**, pastilles, preuves, réserves | le plus important, donc **pas** le dernier |
| 5 | ~~Écran 3bis et écran 4~~ — **faits le 2026-12-07** | se nourrissent des composants déjà écrits |
| 6 | ~~Tests Vitest, accessibilité, `docker-compose`~~ — **faite le 2026-12-08** | — |

L'écran 3 est placé **avant** les écrans secondaires exprès : si le temps manque, c'est l'écran
qui montre l'explicabilité qu'il faut avoir fini, pas celui qui relit un CV.

---

## 9. Ce que ce plan ne fait pas

Authentification, comptes, espace entreprise, publication d'offres, candidatures, messagerie,
notifications, recherche en langage naturel, filtre par localisation (P2), graphiques
supplémentaires (P1), mode sombre.

Le **mode sombre** est le seul renoncement discutable : shadcn/ui le fournit presque
gratuitement. Il double cependant la surface à vérifier en contraste, pour un bénéfice nul le
jour de la soutenance. À rouvrir seulement si tout le reste est fini.

---

## 10. Référence visuelle

Une maquette de l'écran d'accueil a été fournie le 2026-12-06. Ce qui en est repris :

- **barre latérale sombre** à gauche, navigation à quatre entrées, avec le **nombre d'offres**
  en pastille sur « Classement » ;
- **accent indigo** sur fond clair, cartes blanches à coins arrondis, ombres discrètes ;
- **`Configuration frozen-v1 · τ = 0,85` en pied de barre latérale**, visible en permanence.
  C'est plus qu'un ornement : §13 veut qu'un score soit lu avec la configuration qui l'a
  produit, et l'avoir à l'écran évite d'avoir à l'expliquer oralement à la soutenance ;
- le fil d'Ariane, et le bloc latéral « Comment le score est calculé » en trois étapes ;
- l'aide du libellé qui dit l'exigence **et sa raison** (« le libellé reste anonyme »).

**Un point de la maquette ne doit PAS être repris : elle calcule ses scores d'exemple dans la
page, à partir des poids.** C'était légitime pour garder des valeurs fictives cohérentes entre
elles, et ce serait une faute dans le vrai front — §15 veut une seule implémentation du score,
celle du moteur gelé. On reprend la **mise en page et les étiquettes**, pas le code. Le test 3
du §6 est là pour ça.

Le bouton « Essayer avec un CV d'exemple » de la maquette est **à trancher** : il suppose un CV
embarqué dans le front. Les `SYN-*` sont versionnés et sans donnée personnelle, donc c'est
possible, mais ça ajoute un chemin à maintenir. Repoussé à la fin : si le temps le permet, il
rend la démonstration plus sûre ; sinon le dépôt manuel suffit.

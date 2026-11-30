# Feuille de travail — gold_skills et gold_conditions

Remplis les champs sous chaque offre. **Écris les termes tels que tu les lis dans
l'offre** (« Spring Boot », « tests unitaires », « base de données relationnelle ») :
la conversion en identifiants canoniques est faite par
`evaluation/scripts/apply_gold_worksheet.py`, qui signalera tout terme introuvable.

Méthode et cas difficiles : `docs/annotation/guide_gold_skills.md`.

## Règles de remplissage

- Une valeur par virgule. Laisse vide si rien.
- `required` / `preferred` : des **compétences techniques** uniquement.
- Les diplômes, l'expérience, la séniorité et les langues vont dans les champs
  `conditions.*`, **jamais** dans `preferred`, même marqués « souhaité ».
- `conditions.languages` : écris `en B2`, `fr`, `ar` — la langue puis le niveau
  CECRL s'il est donné.
- `conditions.education_levels` : parmi `bac+2`, `bac+3`, `bac+4`, `bac+5`,
  `licence`, `master`, `ingenieur`, `doctorat`.
- `notes` : tes hésitations, les alternatives « X ou Y », les chevauchements.
- **Ne touche pas aux lignes `---8<---`** : elles délimitent les blocs pour le script.

## Avancement

Les 12 offres marquées **[échantillon]** sont celles du tirage stratifié
(`evaluation/gold/gold_offers_sample.json`). Si tu traites les 30, ignore ce
marquage. Remplace `statut: a-faire` par `statut: fait` au fur et à mesure.


---8<--- JOB-01

## JOB-01 — Stagiaire Développeur Full Stack

*Responsive Web Systems · fullstack · Sousse · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Sousse · Stage · Temps partiel

Responsive Web Systems renforce son équipe et recherche un(e) Stagiaire Développeur Full Stack motivé(e) et passionné(e) par le développement web.

Profil recherché
- Étudiant(e) en cycle Ingénieur Informatique ou formation équivalente
- Ou jeune diplômé(e) d'une école d'ingénieur à la recherche d'un stage post-diplôme
- Motivé(e), curieux(se), autonome et ayant envie de progresser

Technologies
Backend :
- Node.js / Express.js
- JavaScript / TypeScript
- MongoDB / Firebase
- Socket.IO
Frontend :
- React.js
- Next.js
- HTML / CSS / JavaScript
DevOps & Cloud :
- Git / GitHub
- Docker
- AWS / EC2
- Notions de CI/CD et déploiement

Missions
- Développement d'APIs et d'applications web
- Développement de fonctionnalités Frontend avec React / Next.js
- Participation au développement d'applications temps réel avec Socket.IO
- Participation aux déploiements et à la mise en production sur AWS
- Tests, documentation et amélioration de la qualité du code
- Travail en équipe selon une méthodologie Agile

Langues
- Anglais technique requis
- Français : un plus

Vous êtes passionné(e) par le développement Full Stack et souhaitez travailler sur des projets concrets avec des technologies modernes ?
Rejoignez Responsive Web Systems.
Web & Mobile Solutions
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-02

## JOB-02 — Stage Pré-embauche en Dev Web Angular (SPDW020)

*Smart Conseil · frontend · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Type d'emploi désiré : CDI, CDD, Temps plein, SIVP, Stage
Mode de travail : Hybride
Expérience : 0 à 1 an
Niveau d'étude : Ingénieur
Langue : Français, Anglais

Description de l'emploi
À propos de SMART Conseil
SMART Conseil est une entreprise spécialisée dans les services et solutions technologiques. Elle accompagne ses clients dans la conception et la réalisation de leurs projets en leur proposant des solutions innovantes, performantes et adaptées à leurs besoins.
Nous recherchons un(e) Développeur(se) Web Angular en stage pré-embauche pour rejoindre notre équipe technique et participer au développement et à l’amélioration d’applications web. Le/la stagiaire contribuera à la conception d’interfaces modernes et responsives, au développement de nouvelles fonctionnalités, à l’intégration d’API REST et à la connexion avec les services backend. Il/elle travaillera en collaboration avec l’équipe technique sur des projets concrets, avec une possibilité d’embauche à l’issue du stage.

Exigences de l'emploi
- Bac+3 à Bac+5 en Informatique ou domaine similaire.
- Très bonne maîtrise d’Angular et TypeScript.
- Expérience pratique avec Angular : composants, services, routing, formulaires et gestion des données.
- Bonne maîtrise de HTML5, CSS3 et JavaScript.
- Bonne connaissance des API REST et de leur intégration avec Angular.
- Maîtrise de Git et des bonnes pratiques de développement.
- Connaissance du responsive design.
- Esprit logique, rigueur et capacité à résoudre des problèmes.
- Autonomie, esprit d’équipe et motivation.
- ⭐ Une expérience académique ou personnelle significative en Angular est fortement appréciée.
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-03

## JOB-03 — Stage Pré-embauche Dev Python (DEP569)  **[échantillon]**

*Smart Conseil · backend · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Type d'emploi désiré : CDI, CDD, Temps plein, SIVP, Stage
Mode de travail : Hybride
Expérience : 0 à 1 an
Niveau d'étude : Ingénieur
Langue : Français, Anglais

Description de l'emploi
À propos de SMART Conseil
SMART Conseil est une entreprise spécialisée dans les services et solutions technologiques. Elle accompagne ses clients dans la conception et la réalisation de leurs projets en leur proposant des solutions innovantes, performantes et adaptées à leurs besoins.
Nous évoluons dans un environnement dynamique, collaboratif et orienté vers l’innovation, l’excellence et le développement continu des compétences.
Nous recherchons un(e) Développeur(se) Python en stage pré-embauche pour rejoindre notre équipe et participer au développement, à l’amélioration et à la maintenance de solutions web et applicatives. Le/la stagiaire travaillera sur des projets concrets en Python, contribuera à la conception de nouvelles fonctionnalités, à l’intégration d’API et à la gestion des bases de données, tout en collaborant avec l’équipe technique. Une possibilité d’embauche est prévue à l’issue du stage selon les besoins de l’entreprise et les performances du/de la stagiaire.

Exigences de l'emploi
- Bac+3 à Bac+5 en Informatique ou domaine similaire.
- Bonne maîtrise de Python.
- Connaissances en développement web et API REST.
- Maîtrise des bases de données SQL/NoSQL.
- Connaissance d’un framework Python : Django, Flask ou FastAPI.
- Connaissances en Git et bonnes pratiques de développement.
- Esprit logique, rigueur et capacité à résoudre des problèmes.
- Esprit d’équipe, autonomie et motivation.
- Forte envie d’apprendre et d’évoluer en développement Python.
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-04

## JOB-04 — Stagiaire PFE Développeur Web WordPress / Elementor - Télétravail  **[échantillon]**

*Alirna · frontend · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Tunis · Stage · Temps plein

Alirna est une agence digitale spécialisée dans la création de sites internet professionnels pour des clients français. Dans le cadre de notre développement, nous recherchons un(e) stagiaire PFE en développement web pour participer à la création de sites internet WordPress à partir de modèles déjà existants. Le stage se déroule à 100 % en télétravail. Vous serez accompagné(e), formé(e) à notre méthode de travail et intégré(e) à un processus de production simple, clair et structuré.

Vos missions
- Créer des sites internet WordPress à partir de modèles existants.
- Adapter les contenus, images, textes et sections selon les besoins du client.
- Utiliser Elementor pour modifier et personnaliser les pages.
- Vérifier l’affichage responsive sur ordinateur, tablette et mobile.
- Effectuer les corrections demandées avant livraison.
- Respecter les consignes de qualité, de design et de structure.
- Travailler avec des outils de suivi de projet et de communication à distance.
- Participer progressivement à l’amélioration des modèles existants.

Vos compétences
- Être étudiant(e) en développement web, informatique, multimédia, digital ou domaine équivalent.
- Rechercher un stage PFE ou un stage conventionné.
- Avoir des bases solides en WordPress.
- Connaître Elementor ou être capable de l’apprendre rapidement.
- Avoir un bon sens du détail et du design.
- Être sérieux(se), autonome et rigoureux(se).
- Disposer d’un ordinateur personnel et d’une connexion Internet stable.

Avantages
- Stage à 100 % en télétravail.
- Formation à une méthode de production concrète.
- Participation à des projets réels pour des clients français.
- Modèles de sites déjà prêts.
- Accompagnement et montée en compétence.
- Possibilité de collaboration après le stage selon les résultats.
- Indemnité de stage possible selon profil et convention.

Ce stage est idéal pour un(e) étudiant(e) souhaitant progresser rapidement sur WordPress, Elementor et la création de sites professionnels. Merci de nous transmettre :
- votre CV ;
- quelques exemples de projets ou réalisations si vous en avez ;
- la durée souhaitée du stage ;
- la période de disponibilité ;
- la possibilité de fournir une convention de stage.

Alirna travaille sur des projets concrets de mise en relation et de suivi opérationnel, où l’objectif est simple : transformer une demande réelle en un projet qui avance. L’approche repose sur des processus clairs, une information structurée et un suivi rigoureux. Comprendre un besoin, organiser les échanges entre les bons interlocuteurs et accompagner les dossiers jusqu’à leur aboutissement. Le travail porte autant sur la qualification des projets que sur leur coordination dans le temps. Chaque étape compte : prise de contact, transmission, suivi, avancement. Rien n’est laissé au hasard. Pas de volume artificiel, pas de promesses inutiles. Uniquement des projets réels, un cadre structuré et une exécution précise.
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-05

## JOB-05 — QR code business card generator  **[échantillon]**

*The Bridge — 9antra.tn · fullstack · Tunis · fr-en*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Développement web (front-end, back-end, full stack)
Stage — 4 à 6 mois · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
Developing an application designed to simplify and modernize the exchange of contact information. It offers a convenient way for individuals and professionals to create digital business cards that can be easily shared with others via QR codes.
Lieu : Lac 1, Tunis, ou à distance. 1 ou 2 stagiaires.
Each project is versatile and you have the possibility to customize it and add a business intelligence or devops automation or artificial intelligence part according to your needs.
Modalité : Télétravail possible

Compétences requises
Spring Boot - Angular
React Js - Node Js
Flutter
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-06

## JOB-06 — Social network for readers

*The Bridge — 9antra.tn · fullstack · Tunis · fr-en*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Développement web (front-end, back-end, full stack)
Stage — 4 à 6 mois · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
Creating A platform that allows users to share their opinions on books, create online reading clubs, and discover new readings through a recommendation system.
Lieu : Lac 1, Tunis, ou à distance. 1 ou 2 stagiaires.
Each project is versatile and you have the possibility to customize it and add a business intelligence or devops automation or artificial intelligence part according to your needs.
Modalité : Télétravail possible

Compétences requises
Spring Boot - Angular
React Js - Node Js
Flutter
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-07

## JOB-07 — Pipeline CI/CD pour modules Odoo / ERPNext  **[échantillon]**

*NaviTrends · devops · Ariana · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Logiciel et applications métier
Stage — 4 à 6 mois · Temps plein · Ariana, Ariana
Télétravail non proposé

Descriptif du poste
NaviTrends, spécialiste des ERP, de l'automatisation et de la valorisation des données, propose le sujet CLD2. Les modules sur mesure sont aujourd'hui déployés manuellement, sans tests automatisés ; le but est de fiabiliser et d'accélérer les livraisons.
Suivi technique régulier, avec une démonstration hebdomadaire
Missions
Mettre en place un dépôt Git structuré avec tests automatisés sur les modules
Construire un pipeline build, test et déploiement (staging puis production)
Permettre un rollback simple en cas d'échec
Livrables : pipeline opérationnel sur un module réel, rapport de couverture de tests
Modalité : Non précisé

Profil recherché
Profil : DevOps / Génie logiciel
Environnement technique : GitLab CI / GitHub Actions, Docker, pytest / Odoo test framework
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-08

## JOB-08 — Gestion complète des traites & lettres de change (Kembiala)

*NaviTrends · fullstack · Ariana · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · ERP et CRM
Stage — 4 à 6 mois · Temps plein · Ariana, Ariana
Télétravail non proposé

Descriptif du poste
NaviTrends, spécialiste des ERP, de l'automatisation et de la valorisation des données, propose le sujet DEV1, qui répond à un besoin prioritaire de l'entreprise. La traite a repris une place centrale dans les transactions commerciales en Tunisie ; l'objectif est une application qui égale les solutions du marché et les dépasse par l'intégration comptable à l'ERP Odoo.
Suivi technique régulier, avec une démonstration hebdomadaire
Missions
Parité fonctionnelle : saisie complète, multi-comptes bancaires, échéances multiples, suivi des statuts, montant en lettres (fr/ar), impression calibrée toutes imprimantes
Portefeuille d'effets à recevoir et à payer, avec échéancier, rappels et trésorerie prévisionnelle
Lettrage traite et facture, et comptabilisation automatique des effets dans Odoo
Remises bancaires : bordereaux d'escompte ou d'encaissement par banque, gestion des impayés et renouvellements
Livrables : application testée sur imprimante réelle, intégration comptable validée dans Odoo, note comparative face aux produits existants
Modalité : Non précisé

Profil recherché
Profil : Développement full-stack
Environnement technique : Application web et API, Odoo Accounting, moteur d'impression PDF calibré, base de données relationnelle
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-09

## JOB-09 — Laboratoire scientifique en réalité virtuelle  **[échantillon]**

*Hone VR · genie-logiciel · Sousse · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Technologies émergentes (blockchain, AR/VR, 3D temps réel)
Stage — 4 à 6 mois · Temps plein · Sousse, Sousse
Télétravail non proposé

Descriptif du poste
Hone VR, startup de Sousse spécialisée dans les laboratoires immersifs, propose un PFE en réalité virtuelle. Il s'agit de concevoir un laboratoire de sciences (physique, chimie ou électronique) où l'étudiant réalise des expériences complètes sur casque Meta Quest.
Format : monôme ou binôme
Encadrement direct par les co-fondateurs, revues de code et points réguliers
Missions
Modéliser le laboratoire et ses instruments (verrerie, multimètre, oscilloscope…)
Développer des interactions naturelles : saisir, verser, brancher, mesurer
Simuler des phénomènes physiques fiables et des résultats cohérents
Optimiser les performances pour un casque autonome (72–90 FPS)
Créer un moteur de scénarios d'expériences guidées étape par étape
Journaliser les actions de l'étudiant pour l'évaluation par IA
Livrables : application VR Meta Quest, 2 expériences complètes, documentation technique
Modalité : Non précisé

Profil recherché
Génie logiciel, multimédia, génie informatique
Technologies : Unity 6, C#, XR Interaction Toolkit, OpenXR, Meta Quest, Blender
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-10

## JOB-10 — TT UrbanEco-Link : plateforme IA participative pour la gestion intelligente des déchets urbains

*Tunisie Telecom · ia · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Développement mobile
Stage — 6 mois · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
TT UrbanEco-Link est une plateforme Smart City basée sur l'IA et intégrée à My TT, permettant aux citoyens de signaler les dépôts sauvages via leur smartphone. Elle récompense les signalements validés par des Éco-Points et fournit aux municipalités un tableau de bord de géolocalisation et d'optimisation des itinéraires de collecte, en s'appuyant sur le réseau mobile et le Cloud de Tunisie Telecom. Problématique : Comment optimiser la collecte des déchets urbains grâce à l'IA et à la participation citoyenne, sans investissements lourds en infrastructure ?
Lieu du stage : Direction de la Formation, Tunis.
Mots-clés : Vision par ordinateur (YOLOv8), Optimisation de tournées (VRP), Développement mobile (Flutter/React Native), Cloud et microservices, Gamification, RSE.
Missions
Réaliser une étude de l'existant (solutions de gestion des déchets urbains, retours d'expérience Smart City) et cadrer les besoins fonctionnels.
Concevoir et développer le module citoyen (application mobile intégrée à My TT) permettant la capture et la remontée des signalements.
Développer le modèle de vision par ordinateur (deep learning, YOLOv8) pour la classification et la géolocalisation automatique des déchets signalés.
Concevoir le système de gamification et de gratification (Éco-Points, règles de conversion en bonus Data/Minutes).
Développer le tableau de bord municipal (cartographie des urgences, optimisation des itinéraires de collecte par algorithme VRP).
Déployer un prototype sur le Cloud et réaliser les tests fonctionnels de bout en bout.
La réalisation d'un prototype de la solution par les stagiaires demeure entièrement à leur charge. En effet, le périmètre de cette action est limité à l'acquisition des connaissances et compétences nécessaires à la conception de la solution, sans inclure les activités de développement, les ressources techniques ou l'accompagnement requis pour la mise en œuvre d'un prototype.
Modalité : Non précisé
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-11

## JOB-11 — Démonstrateur d'IA industrielle connecté à un ERP

*NaviTrends · data · Ariana · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · ERP et CRM
Stage — 4 à 6 mois · Temps plein · Ariana, Ariana
Télétravail non proposé

Descriptif du poste
NaviTrends, spécialiste des ERP, de l'automatisation et de la valorisation des données, propose le sujet IA3. L'objectif est de construire une démonstration crédible d'IA industrielle, connectée à l'ERP, sur des données de production, de qualité ou de maintenance.
Suivi technique régulier, avec une démonstration hebdomadaire
Missions
Choisir un cas d'usage étroit : non-conformités, anomalies, indicateurs de production ou aide à la décision
Définir un jeu de données autorisé et documenter sa qualité
Construire un prototype et comparer les résultats à une référence simple
Présenter les résultats dans un tableau de bord ou un flux ERP
Livrables : démonstrateur fonctionnel, rapport de qualité des données, intégration ERP de démonstration, fiche commerciale
Modalité : Non précisé

Profil recherché
Profil : IA, data science, industrie 4.0, systèmes industriels
Environnement technique : ERP (Odoo / ERPNext), données de production, qualité ou maintenance, tableau de bord ou flux ERP
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-12

## JOB-12 — Unified Plant Connectivity: Secure OPC UA Aggregation Server

*Integration Objects · embarque · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Logiciel et applications métier
Stage — Durée non précisée · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
Au sein de son département Développement, qui fait évoluer la plateforme industrielle IT-OT-IoT SIOTH® et ses services d'IA, Integration Objects propose un stage de fin d'études. Le sujet vise à concevoir et réaliser un serveur d'agrégation OPC UA qui regroupe plusieurs serveurs en un espace d'adressage unique et sécurisé.
Type : stage de fin d'études (PFE), année 2026-2027
Département : Développement
Livrables : Code source et installation du serveur d'agrégation ; Interface de configuration des serveurs sources ; Documentation : guide utilisateur, rapport et rapports de tests
Missions
Étudier les spécifications OPC UA et les modèles d'agrégation
Concevoir l'architecture d'agrégation et le mapping des nœuds
Implémenter le serveur avec la pile OPC UA .NET
Ajouter la sécurité, la mise en tampon et la gestion des reconnexions
Valider l'interopérabilité, les performances et la conformité
Modalité : Non précisé

Profil recherché
Technologies et notions clés du sujet : OPC UA, Aggregation Server, Information Model, Cybersecurity, IIoT, .NET/C#
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-13

## JOB-13 — Conception et développement d'une solution intelligente d'évaluation automatisée de la sécurité API  **[échantillon]**

*Tunisie Telecom · cybersecurite · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Développement web (front-end, back-end, full stack)
Stage — 6 mois · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
Les API constituent un point d'accès majeur aux applications et aux données de l'entreprise. Une vulnérabilité ou une mauvaise configuration peut entraîner des accès non autorisés, des fuites de données ou compromettre la sécurité des services exposés. Le projet consiste à concevoir et développer une solution automatisée d'évaluation de la sécurité des API, permettant d'identifier les vulnérabilités, d'évaluer leur criticité et de générer des recommandations de remédiation, en s'appuyant notamment sur les bonnes pratiques de l'OWASP API Security Top
Lieu du stage : DC Qualité Totale, Tunis.
Mots-clés : API REST, Cybersécurité, Sécurité des API, OWASP API Security Top 10, Pentest API, Vulnerability Assessment, Détection des vulnérabilités, Authentification, Autorisation, Contrôle d'accès, Automatisation des tests.
Missions
Étudier les principales vulnérabilités et les recommandations de l'OWASP API Security Top 10.
Définir une méthodologie d'évaluation de la sécurité des API.
Concevoir et développer le mécanisme de découverte et d'analyse des endpoints.
Automatiser les tests d'authentification, d'autorisation et de contrôle d'accès.
Identifier les mauvaises configurations et les vulnérabilités liées aux entrées utilisateur et aux headers de sécurité.
Définir un système de classification et de criticité des vulnérabilités.
Générer automatiquement des rapports de sécurité et des recommandations de remédiation.
Tester et évaluer la fiabilité de la solution développée.
Modalité : Non précisé

Profil recherché
Formation : Élève ingénieur ou étudiant(e) en Master (Bac+5) en Cybersécurité ou Sécurité Informatique.
Compétences : Sécurité des API et applications Web, tests de sécurité, réseaux, authentification et contrôle d'accès. Des connaissances en OWASP, Pentest et Python
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-14

## JOB-14 — BioKey-ZK : clé biométrique et vérification d'identité zero-knowledge

*Olindias · cybersecurite · Monastir · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Développement web (front-end, back-end, full stack)
Stage — Durée non précisée · Temps plein · Monastir, Monastir
Télétravail non proposé

Descriptif du poste
Olindias, entreprise d'innovation en intelligence artificielle, propose un PFE en sécurité (PFE-05, BioKey-ZK). L'objectif : se connecter avec son visage sans qu'aucun serveur ne le stocke, la clé étant dérivée sur l'appareil et prouvée à divulgation nulle de connaissance.
Lieu : Knowledge Place, Monastir, Tunisie
Format : 1 stagiaire, 4 à 6 mois
Stage à temps plein et sur site
Avantages : prime mensuelle selon le profil, prime de réalisation, formations recherchées
Missions
Reconnaissance fine : ArcFace / ViT sur des régions précises du visage
Dérivation de clé : extracteur flou et second facteur détenu par l'appareil
Preuve zero-knowledge : zk-SNARK, aucune image ni clé ne quitte l'appareil
Évaluation de sécurité : tests d'attaques par reconstruction et par empoisonnement
Défi clé : un visage seul manque d'entropie, il est donc lié à un secret de l'appareil
Objectif : au moins 92 % de précision sur des jumeaux identiques, avec FAR/FRR comparés à une référence ArcFace
Modalité : Non précisé

Profil recherché
Informatique / cybersécurité / IA
Stack : PyTorch, OpenCV, ArcFace, ViT, Circom, SnarkJS, PyCryptodome, FastAPI, React Native
Bon niveau d'anglais écrit et oral
Envie d'apprendre et de relever le défi
Capacité à travailler avec des personnes de tous horizons et disciplines
Disponibilité pour un engagement à long terme après le stage
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-15

## JOB-15 — Application mobile compagnon élève et parent

*Hone VR · mobile · Sousse · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Développement mobile
Stage — 4 à 6 mois · Temps plein · Sousse, Sousse
Télétravail non proposé

Descriptif du poste
Hone VR, startup de Sousse spécialisée dans les laboratoires immersifs, propose un PFE en développement mobile. Il s'agit d'une application qui accompagne l'élève et informe ses parents : progression, résultats, planning et échanges avec les enseignants.
Format : monôme ou binôme
Encadrement direct par les co-fondateurs, revues de code et points réguliers
Missions
Concevoir les parcours et les maquettes UX (élève / parent)
Afficher la progression, les compétences et les retours de l'IA
Gérer planning, rappels et notifications push
Mettre en place une messagerie élève–parent–enseignant
Sécuriser l'accès et lier les comptes parents et élèves
Gérer le français, l'arabe et l'anglais
Livrables : application Android / iOS, API connectée à la plateforme, maquettes et guide utilisateur
Modalité : Non précisé

Profil recherché
Génie logiciel, développement mobile
Technologies : React Native (Expo), TypeScript, Node.js, MongoDB, Firebase Cloud Messaging
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-16

## JOB-16 — Cockpit Diagnostic Stack Integration  **[échantillon]**

*Ampere Software Technology · embarque · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Logiciel et applications métier
Stage — 6 mois · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
Ampere Software Technology Tunisia, filiale de Renault Group chargée du développement, de l'architecture et des diagnostics de la plateforme SDV (Software Defined Vehicle), propose un stage PFE d'ingénieur à Tunis. L'objectif : porter, intégrer et valider la nouvelle pile client et serveur de diagnostic d'Ampere sur la plateforme Cockpit, en garantissant compatibilité, performance et fiabilité des communications UDS sur DoIP.
Intégration : début février 2027
Missions
Intégrer la nouvelle pile client et serveur de diagnostic d'Ampere dans la plateforme Cockpit
Adapter les couches de communication et les services de la plateforme pour prendre en charge UDS, DoIP et le diagnostic sur Ethernet
Valider les workflows de diagnostic de bout en bout et mesurer les performances dans des conditions automobiles représentatives
Livrer un package d'intégration industrialisé avec ses guides de déploiement et de validation
Modalité : Non précisé

Profil recherché
Formation : diplôme Bac+5 en école d'ingénieur, spécialisation informatique, systèmes embarqués, électronique ou télécommunications
Embedded Linux, Android, Android Automotive
C++, Rust, Python
Notions de base en réseaux
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-17

## JOB-17 — Cybersécurité des robots autonomes

*Nexor Robotics · cybersecurite · Sousse · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Logiciel et applications métier
Stage — 6 mois · Temps plein · Sousse, Sousse
Télétravail non proposé

Descriptif du poste
Nexor Robotics, startup tunisienne de robotique autonome basée à Sousse, propose le sujet PFE CLD-27-02 (chapitre Cloud, IoT & cybersécurité). Concevoir et mettre en place une solution de cybersécurité complète pour les robots autonomes Nexor, afin de protéger leurs communications, leurs données, leurs services et leur infrastructure embarquée contre les menaces et les cyberattaques.
Lieu : Sahloul, Sousse, Tunisie
Équipe : binôme (2 étudiants)
Possibilité de pré-embauche selon vos performances et les besoins de l'entreprise
Attestation de stage officielle délivrée par Nexor Robotics
Sélection : présélection, entretien et évaluation technique éventuelle, puis réponse finale avec le sujet attribué
Missions
Analyser les risques et les vulnérabilités spécifiques aux robots autonomes.
Concevoir une architecture de sécurité (embarquée, réseau et cloud).
Sécuriser les communications (ROS 2, MQTT, WebSocket, API).
Mettre en place l'authentification, le contrôle d'accès et le chiffrement des données.
Détecter et prévenir les intrusions (monitoring, logs, alertes, IDS).
Tester la solution (tests de pénétration) et évaluer son efficacité.
Modalité : Non précisé

Profil recherché
Génie informatique, réseaux et sécurité, génie logiciel ou spécialité équivalente, avec de bonnes compétences en développement et systèmes (Linux, réseaux, Python) et un intérêt pour la cybersécurité des systèmes robotiques.
Technologies et outils : ROS 2, Python, Ubuntu, Wireshark, Prometheus, Grafana, MQTT, TLS/SSL, IDS/IPS (Suricata), Git
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-18

## JOB-18 — Développeur Fullstack Laravel

*Sud HT · fullstack · Gabès · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Développement web (front-end, back-end, full stack)
Stage — Durée non précisée · Temps plein · Gabes, Gabès
Télétravail non proposé

Descriptif du poste
Sud HT, éditeur de logiciels et société de services numériques implantée à Gabès, propose un stage PFE de Développeur Fullstack Laravel au sein de son pôle Développement Web & Logiciel. Le sujet consiste à mettre en place un outil de calcul d'indicateurs de risque de toxicité des contenus publiés sur les réseaux sociaux.
Missions
Créer des API et gérer la logique serveur avec Laravel (MySQL, PostgreSQL, authentification)
Construire des interfaces dynamiques intégrées au back-end avec Blade, le moteur de templates de Laravel
Écrire des tests unitaires (PHPUnit), automatiser le déploiement via CI/CD et déployer l'application (AWS, Docker)
Modalité : Non précisé

Profil recherché
Bac+3/5 en développement web ou informatique
Connaissances en PHP et Laravel (ou forte motivation pour les acquérir)
Bonne maîtrise du front-end : HTML, CSS, JavaScript
À l'aise avec Git pour le versioning
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-19

## JOB-19 — AI-Powered Packaging & Automated Deployment

*Axe Finance · devops · Tunis · fr-en*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Logiciel et applications métier
Stage — 6 mois · Temps plein · Tunis, Tunis
Télétravail proposé

Descriptif du poste
Missions
Automatic Application Packaging: identify the files and folders that have been added or modified; determine which files are required for the deployment; exclude irrelevant files such as temporary files, development files, logs, or local configuration; automatically build the appropriate deployment package; provide a clear summary of the files included in the package.
Database Schema & Data Change Detection: the tool should analyze database changes between two versions/environments and identify new/changes in Tables/SP/Triggers…
Multi-Environment Deployment: select the target environment; validate the deployment package; execute the application deployment; execute database scripts; apply configuration changes; monitor deployment progress; handle deployment errors; provide a deployment status for each environment.
Modalité : Hybride

Profil recherché
Final-year engineering or master's student in Software Engineering, Computer Science or DevOps.
C# / .NET
SQL Server and SQL
Git
Web development
Software deployment concepts
APIs and automation
Basic understanding of CI/CD
Interest in Artificial Intelligence and LLMs
Autonomous, curious, and a good communicator in French and English.
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-20

## JOB-20 — AxeEditor Custom Rich Text Editor

*Axe Finance · genie-logiciel · Tunis · fr-en*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Logiciel et applications métier
Stage — 6 mois · Temps plein · Tunis, Tunis
Télétravail proposé

Descriptif du poste
Missions
Analyze current TinyMCE usage and required features in ACP.
Design and develop a reusable Rich Text Editor component.
Implement core formatting and editing capabilities.
Provide configurable and extensible editor features.
Ensure secure HTML handling and content sanitization.
Integrate the component with existing ACP applications and APIs.
Develop unit and integration tests.
Document usage, configuration, and extension guidelines.
Define a progressive migration strategy from TinyMCE to the new component.
Modalité : Hybride

Profil recherché
Background in software engineering or computer science.
Good understanding of .NET / C# and RESTful APIs.
Good understanding of web development.
Familiarity with clean architecture and testing frameworks.
Strong analytical and problem-solving skills.
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-21

## JOB-21 — Développement d'un assistant intelligent basé sur l'IA pour l'automatisation et l'optimisation du support IT via GLPI  **[échantillon]**

*Wevioo · ia · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Développement web (front-end, back-end, full stack)
Stage — 6 mois · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
Développer un assistant conversationnel intelligent intégré à GLPI proposant deux niveaux d'assistance :
Utilisateurs finaux : réponses aux questions fréquentes, accompagnement dans la création des tickets et suivi de leur traitement.
Équipes support (SD, MO et RSX) : assistance au diagnostic et à la résolution des incidents et demandes, en exploitant une base de connaissances issue de GLPI et/ou SharePoint.
La solution devra proposer des recommandations techniques, faciliter l'accès aux procédures et contribuer à la capitalisation des connaissances
Thématique du PFE Book : Services managés.
Modalité : Non précisé

Profil recherché
Étudiant en dernière année de cycle ingénieur ou Master en informatique, développement logiciel ou Intelligence Artificielle. Bonnes connaissances en Python et API REST. Des notions en LLM, RAG et développement web sont souhaitées.

Compétences requises
Python
API REST GLPI
API SharePoint
LLM
RAG
NLP
SQL
Vector Database
JavaScript
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-22

## JOB-22 — AUTOSAR ARXML Adapter for Short-Loop

*Ampere Software Technology · embarque · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Logiciel et applications métier
Stage — 6 mois · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
Ampere Software Technology Tunisia, filiale de Renault Group chargée du développement, de l'architecture et des diagnostics de la plateforme SDV (Software Defined Vehicle), propose un stage PFE d'ingénieur à Tunis. L'objectif : développer et déployer un outil configurable qui compare, nettoie et fusionne des fichiers ARXML pour assurer leur compatibilité avec l'environnement matériel short-loop et Vector DaVinci.
Intégration : début février 2027
Missions
Développer un outil d'automatisation configurable pour comparer, nettoyer, fusionner et adapter les fichiers ARXML générés par MATLAB
Mettre en place des mécanismes de validation garantissant la compatibilité avec la chaîne d'outils DaVinci et l'environnement short-loop
Générer des rapports détaillés sur les modifications, les conflits et les recommandations d'intégration
Déployer et valider la solution dans le workflow d'intégration AUTOSAR
Modalité : Non précisé

Profil recherché
Formation : diplôme Bac+5 en école d'ingénieur, spécialisation informatique, systèmes embarqués, électronique ou télécommunications
AUTOSAR
Python, Java, scripts shell, CI/CD
Expérience des outils Vector (DaVinci, CANoe) : un atout
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-23

## JOB-23 — Plateforme web full-stack de gestion des formations (Spring Boot & Angular)  **[échantillon]**

*BeeDigital · fullstack · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Développement web (front-end, back-end, full stack)
Stage — 4 à 6 mois · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
BeeDigital Training & Consulting propose un stage PFE (promotion 2027) encadré par un ingénieur full-stack, sur un projet réel : conception et développement d'une plateforme web full-stack de gestion des formations et des apprenants. Le projet comprend une API REST sécurisée avec Spring Boot, une interface Angular moderne et responsive, une base de données relationnelle et un tableau de bord d'administration.
Encadrement : ingénieur full-stack
Projet : projet réel en entreprise
Missions
Objectif : digitaliser la gestion des formations et des inscriptions.
Objectif : offrir une interface moderne et responsive.
Objectif : sécuriser l'accès par rôles (admin, formateur…).
Objectif : garantir une architecture évolutive.
Analyser les besoins et réaliser la conception UML.
Développer l'API REST avec Spring Boot.
Mettre en place la sécurité avec Spring Security et JWT.
Développer le front-end Angular.
Réaliser les tests unitaires et la documentation Swagger.
Modalité : Non précisé

Profil recherché
Étudiant(e) ingénieur ou mastère en informatique.
Bonnes bases en Java et POO, notions d'Angular / TypeScript.
Autonomie, rigueur, esprit d'équipe.
Environnement technique : Java 17+, Spring Boot, Spring Security, JPA / Hibernate, MySQL, Angular, TypeScript, Angular Material, Swagger, JUnit, Git, Docker.
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-24

## JOB-24 — Medoc 33 : applications Patient & Praticien  **[échantillon]**

*ECMConsulting · mobile · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Développement mobile
Stage — Durée non précisée · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
ECMConsulting, groupe d'ingénierie logicielle, de conseil et d'édition de produits technologiques, propose un stage de fin d'études (réf. PFE-2027-MOB-02, Division E-Santé & Solutions Digitales) : refonte mobile-first du portail web Medoc 33, applications natives Patient et Praticien, téléconsultation WebRTC et ordonnances numériques. Medoc 33 est la plateforme d'e-santé éditée par ECMConsulting pour la recherche de praticiens, l'orientation vers les soins non programmés et la prise de rendez-vous en ligne. Son portail web (Laravel) est en production. Patients et praticiens utilisent d'abord leur smartphone. Ce PFE consiste à améliorer le portail web et ses APIs, puis à créer les deux applications mobiles : Patient (géolocalisation, réservation en moins de 30 secondes) et Praticien (agenda, téléconsultation vidéo chiffrée, ordonnances signées). Sujet ouvert à un binôme : un volet Patient et un volet Praticien & APIs.
Lieu : ECMConsulting Tunisia, à Tunis
Démarrage : en février, pour la promotion 2026-2027
Encadrement : ECMConsulting Tunisia, Squad Web & Mobile E-Santé Medoc 33, avec un superviseur technique au quotidien, de la conception à la soutenance
Après le stage : embauche possible en CDI pour les profils les plus brillants : Développeur Fullstack & Mobile E-Santé Medoc 33
Sélection : entretien RH de 20 minutes en visio, challenge technique (court test ou étude de cas sur les technologies du sujet), puis entretien final avec la Direction Générale
Missions
Phase 1 – Audit UX & architecture API : Audit du portail web sur smartphone, refonte ergonomique pensée pour un usage à une main en situation d'urgence. Conception des endpoints REST haute performance communs aux deux applications.
Phase 2 – Évolutions web & temps réel : Refonte responsive mobile-first (recherche, fiche praticien, tunnel de réservation), Core Web Vitals, agenda praticien web, créneaux d'urgence en 1 clic et salle d'attente virtuelle temps réel (WebSockets).
Phase 3 – Applications Patient & Praticien : Patient : carte filtrée par spécialité et disponibilité, réservation en 3 clics, rappels push, profils famille. Praticien : agenda mobile et téléconsultation WebRTC chiffrée, adaptée à la 4G/5G, avec chat et partage de documents.
Phase 4 – Ordonnances, sécurité, stores & mémoire : Ordonnances PDF signées avec QR Code de vérification, chiffrement des documents (AES-256), conformité RGPD, tests sur appareils iOS et Android, soumission aux stores et rédaction du mémoire.
Développer les évolutions web (Laravel / Blade) et les APIs backend partagées
Développer les applications mobiles Patient et Praticien (Flutter ou React Native)
Intégrer la géolocalisation, l'authentification biométrique et les notifications push
Fiabiliser la téléconsultation vidéo sur réseaux mobiles (adaptation automatique de la qualité)
Garantir la sécurité des données de santé (chiffrement, contrôle d'accès, RGPD) et rédiger les tests automatisés
Livrables attendus : Portail web Medoc 33 refondu et fluide sur smartphone, APIs REST complètes ; Application mobile Patient iOS & Android prête pour publication ; Application mobile/tablette Praticien avec agenda et salle d'attente virtuelle ; Module de téléconsultation vidéo chiffré, coffre-fort d'ordonnances numériques et mémoire de fin d'études
Modalité : Non précisé

Profil recherché
Formation : Étudiant(e) en 3e année de Licence (informatique, génie logiciel, développement web et mobile) : ISI, ISIMS, FST, FSS, ISET…
Compétences techniques : Flutter ou React Native, PHP / Laravel, APIs REST, intérêt pour WebRTC et la sécurité.
Qualités : Sens de l'expérience utilisateur pour tous les publics, responsabilité sur des flux de santé critiques, esprit de binôme.
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-25

## JOB-25 — DevOps / MLOps Engineer

*Contractzlab · devops · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Systèmes, réseaux, cloud et cybersécurité · Cloud et DevOps
Stage — Durée non précisée · Temps plein · Tunis, Tunis
Télétravail proposé

Descriptif du poste
Contractzlab, éditeur de Jessica, une suite d'agents d'IA pour les entreprises, propose un PFE DevOps / MLOps. Vous industrialisez le cycle de vie des modèles et le déploiement de Jessica dans le cloud et sur site.
Lieu : Tunis, en mode hybride
1 à 2 postes de PFE
Sélection : présélection sur CV, court entretien, étude de cas ou échange technique, entretien final
Missions
LLMOps & Model Lifecycle : industrialiser les releases de modèles et de prompts (versioning, seuils d'évaluation, suivi des artefacts, rollback, déploiements reproductibles)
AI Observability : superviser la qualité des modèles, la latence, la consommation de tokens, les erreurs et la santé de l'infrastructure, avec tableaux de bord, alertes et contrôles automatisés
Cloud & On-Prem AI : automatiser les déploiements sécurisés de Jessica dans le cloud et sur site (conteneurs, orchestration, CI/CD, automatisation de l'infrastructure)
Modalité : Hybride

Profil recherché
Profils cloud, DevOps, MLOps ou génie logiciel
Stack : Docker, Kubernetes, CI/CD, MLflow, Azure / AWS, Monitoring, Linux / APIs
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-26

## JOB-26 — Mise en place d'un SOC cloud-native avec Microsoft Sentinel et Defender XDR : détection unifiée, réduction des faux positifs et réponse automatisée

*Aiventu · cybersecurite · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Systèmes, réseaux, cloud et cybersécurité · Cloud et DevOps
Stage — 6 mois · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
Le projet couvre l'ensemble de la chaîne : collecte des journaux (Azure Activity, Entra ID, Microsoft 365, Defender for Endpoint/Identity/Office/Cloud Apps, Syslog et CEF des serveurs OVH via Azure Arc et l'agent Azure Monitor), écriture et réglage des règles de détection en KQL, puis automatisation des réponses par des playbooks Logic Apps. Une attention particulière sera portée à l'optimisation des coûts d'ingestion (tables Basic/Auxiliary, règles de transformation DCR) et à la mesure de la qualité de détection.
Missions
Réaliser un état des lieux des sources de journaux et une cartographie des menaces selon MITRE ATT&CK.
Déployer l'espace de travail Log Analytics et Sentinel, puis connecter Defender XDR, Entra ID, M365, Azure et les 3 serveurs OVH (via Azure Arc).
Mettre en place des règles analytiques adaptées : règles planifiées, NRT, Fusion, UEBA et analyse comportementale.
Réduire les faux positifs d'au moins 40 % grâce aux listes de surveillance (watchlists), règles d'automatisation, seuils, exclusions et enrichissement Threat Intelligence.
Développer au moins 5 playbooks SOAR : isolement d'un poste compromis, désactivation d'un compte à risque, révocation des sessions, blocage d'une IP, notification Teams et création de ticket.
Construire des workbooks de supervision : tableau de bord SOC, KPI (MTTD, MTTR, volume d'alertes, taux de faux positifs) et suivi des coûts d'ingestion.
Rédiger les procédures de réponse aux incidents (runbooks) et tester le dispositif par des simulations d'attaque.
Modalité : Non précisé

Profil recherché
Étudiant(e) en dernière année d'école d'ingénieur ou Master en cybersécurité, réseaux ou cloud computing.
Connaissances en sécurité des systèmes et réseaux, notions de SOC et d'analyse de logs.
Une première pratique d'Azure, de KQL ou de PowerShell est un plus.
Rigueur, esprit d'analyse et goût pour l'investigation.

Compétences requises
Microsoft Sentinel
Logic Apps
Microsoft Defender XDR
Microsoft Entra ID Protection
Defender for Cloud
Log Analytics
MITRE ATT&CK
KQL
Atomic Red Team
Azure Arc
Microsoft Defender Threat Intelligence
Azure Monitor Agent
Azure DevOps
DCR
GitHub
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-27

## JOB-27 — Mise en place d'un tableau de bord intelligent de suivi du trafic mobile Voix/SMS d'interconnexion  **[échantillon]**

*Tunisie Telecom · data · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Data et intelligence artificielle · Analyse de données et Business Intelligence
Stage — 4 mois · Temps plein · Tunis, Tunis
Télétravail non proposé

Descriptif du poste
Dans un contexte d'évolution des échanges de trafic entre opérateurs nationaux et internationaux, le suivi des flux d'interconnexion constitue un enjeu important pour Tunisie Telecom. L'analyse du trafic Voix et SMS permet notamment de suivre la qualité de service, d'identifier les anomalies et d'améliorer le pilotage des accords d'interconnexion. L'objectif du projet est de mettre en place un tableau de bord décisionnel intelligent permettant de collecter, consolider, analyser et visualiser les données relatives au trafic mobile Voix et SMS d'interconnexion nationale et internationale.
Lieu du stage : DCF, Tunis.
Mots-clés : Interconnexion télécom, Trafic Voix et SMS, Data Analytics, Data Visualization, Power BI, KPI télécom, CDR, Oracle, SQL, Python, Airflow.
Missions
Analyser les flux de trafic Voix et SMS d'interconnexion ;
Identifier les sources de données et les KPI pertinents ;
Extraire, nettoyer et structurer les données CDR ;
Automatiser la collecte et le traitement des données ;
Analyser les volumes, tendances et anomalies du trafic ;
Concevoir un tableau de bord interactif sous Power BI ;
Mettre en place des indicateurs de suivi et d'alerte ;
Tester la solution et formuler des recommandations.
Modalité : Non précisé

Profil recherché
Formation : Licence ou Master en Analyse de Données, Business Intelligence, Data Science ou Informatique.
Compétences : Analyse et traitement des données, SQL, Oracle, Python, Power BI et Data Visualization. Des connaissances en CDR, interconnexion télécom et outils d'orchestration tels qu'Airflow constituent un atout.
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-28

## JOB-28 — IoT & télécommunications  **[échantillon]**

*Trinovatech · reseaux · Monastir · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Télécoms, électronique et systèmes embarqués · Réseaux télécoms et mobiles
Stage — 4 mois · Temps plein · Monastir, Monastir
Télétravail non proposé

Descriptif du poste
Trinovatech, startup technologique de Monastir, propose un PFE IoT & télécommunications (référence PFE-IOT-01, pôle Hardware & systèmes intelligents). Concevoir des solutions de communication fiables entre équipements embarqués et plateformes distantes pour des applications industrielles.
Niveau : de bac+3 à bac+5
Sujet précis et moyens techniques confirmés lors de l'entretien
Processus : candidature, entretien, puis validation du sujet individuel avant la convention
Missions
Comparer les protocoles et définir l'architecture réseau.
Intégrer la connectivité et sécuriser les échanges.
Mesurer portée, consommation, latence et fiabilité.
Livrables attendus : Architecture de communication, prototype connecté et bilan de performances.
Modalité : Non précisé

Profil recherché
IoT, télécommunications, réseaux ou systèmes embarqués.
Environnement indicatif : MQTT, BLE, Wi-Fi, LoRaWAN, 4G, TCP/IP, ESP32
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-29

## JOB-29 — Stagiaire PFE développeur(se) Java / Spring Boot (H/F)

*Golden Horizon · backend · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique
Stage — Temps plein · Tunis, Tunisie
Mode de travail : Hybride, télétravail

Description de l'emploi
Lieu : Tunis centre (présentiel 2 jours par semaine, télétravail le reste de la semaine)
Postes à pourvoir : 3
Début : dès que possible
Notre équipe technique recrute trois stagiaires pour participer au développement de ses applications Java. Vous êtes étudiant(e) en fin d'études ou débutant(e) avec moins d'un an d'expérience ?

Exigences de l'emploi
Vos missions :
Développer des API REST avec Spring Boot
Intégrer des interfaces Angular ou React connectées à ces API
Écrire des requêtes SQL et travailler avec la base de données
Rédiger des tests unitaires (JUnit) et corriger des anomalies
Utiliser Git au quotidien et documenter votre travail

Profil recherché :
Étudiant(e) en informatique (stage PFE) ou débutant(e) avec moins d'un an d'expérience
Bonnes bases en Java et en programmation orientée objet
Notions de Spring Boot, de SQL et de Git appréciées
Notions d'Angular ou de React (ou de HTML, CSS et JavaScript) appréciées
Sérieux, autonomie et envie d'apprendre rapidement

Nous offrons :
Des projets réels, avec l'accompagnement de développeurs expérimentés
Un rythme hybride : 2 jours par semaine à Tunis centre, le reste à distance
Une convention de stage PFE acceptée.
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- JOB-30

## JOB-30 — Python & Data Science : analyse prédictive et tableau de bord

*BeeDigital · data · Tunis · fr*

<details><summary>Texte de l'offre (clique pour déplier)</summary>

```text
Développement informatique · Data et intelligence artificielle
Stage PFE — 4 à 6 mois · Présentiel · Tunis, Tunisie
Niveau : ingénierie ou master

Le sujet
BeeDigital Training & Consulting propose un stage PFE (promotion 2027) encadré par un data scientist, sur un projet réel : analyse prédictive et tableau de bord décisionnel pour le suivi des formations et la réussite des apprenants. Le stagiaire collectera et préparera les données, construira des modèles de machine learning et restituera les résultats dans un tableau de bord interactif.

Missions
Objectif : exploiter les données pour aider à la décision.
Objectif : prédire les risques d'abandon ou d'échec.
Objectif : identifier les facteurs de réussite.
Objectif : suivre les indicateurs clés en temps réel.
Collecter, nettoyer et préparer les données.
Réaliser l'analyse exploratoire et la visualisation.
Construire des modèles de machine learning.
Évaluer et interpréter les modèles.
Développer le tableau de bord et une API de prédiction.

Profil recherché
Étudiant(e) ingénieur ou mastère en informatique.
Bonnes bases en Python et statistiques, notions de machine learning.
Esprit d'analyse, rigueur.
Environnement technique : Python, Pandas, NumPy, Scikit-learn, XGBoost, Matplotlib, Seaborn, Jupyter, SQL, Streamlit, Power BI, Git.

Conditions du stage
Durée : 4 à 6 mois
Encadrement : data scientist
Projet : projet réel en entreprise
```

</details>

```yaml
statut: a-faire
required:
preferred:
conditions.education_levels:
conditions.education_fields:
conditions.min_experience_years:
conditions.seniority:
conditions.languages:
conditions.other:
notes:
```

---8<--- FIN

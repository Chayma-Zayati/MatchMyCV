# dataset/ — données scientifiques de MatchMyCV

Ce dossier contient **les données de l'évaluation scientifique**, et elles seules.
Le catalogue de démonstration de l'application vit ailleurs : `database/seeds/jobs/`
(identifiants `JOB-101` et suivants, `origin: PUBLISHED`), et n'entre jamais dans
l'évaluation.

```text
dataset/
├── jobs/                    corpus scientifique : JOB-01 à JOB-30, stages réels
├── schema/job.schema.json   format d'une opportunité
├── metadata/split.json      découpage dev / test, figé AVANT l'annotation
└── cvs/
    ├── synthetic/           SYN-01 à SYN-10, développement
    ├── anonymized/          CV-01 à CV-12, test (jamais versionnés)
    └── raw/                 CV d'origine (jamais versionnés)
```

---

## 1. Critères d'inclusion dans le corpus

Décidés le **2026-11-29**, pendant la collecte, après être tombée sur plusieurs
annonces réelles qui passaient les contrôles formels tout en étant inutilisables.

Une offre entre dans `dataset/jobs/` si **les six conditions** sont remplies.

| # | Critère | Pourquoi |
|---|---|---|
| C1 | `origin: CORPUS` et `offer_type: internship` | imposé par le schéma ; l'évaluation ne porte que sur des stages destinés aux étudiants (section 5.2) |
| C2 | Domaine informatique | `skills.yaml` ne couvre que l'informatique ; hors de ce périmètre le moteur n'a rien à comparer |
| C3 | **Un seul poste, avec des exigences techniques identifiables** | sans exigences écrites, la paire CV × offre est inannotable : l'échelle de la section 19.1 demande de noter « au regard des exigences de cette offre » |
| C4 | **Au plus 3 offres par entreprise, et au plus 3 par gabarit d'annonce** | évite qu'une série d'annonces clonées occupe le corpus |
| C5 | Au moins 3 compétences reconnues par `skills.yaml` | aligné sur la règle de publication de la section 7.6 |
| C6 | **Unicité** : offre absente du corpus, vérifiée par la référence de la source, à défaut par le titre et l'entreprise | la même annonce se recroise d'une plateforme et d'une session à l'autre |

### Précisions sur C6 — unicité et `source_url`

Ajouté le **2026-11-29**, après qu'une offre Tunisie Telecom a été soumise une
seconde fois. Le doublon a été repéré par la **référence SAP `1375800257`**
contenue dans `source_url`, et non par comparaison des textes : les deux versions
ne différaient que par le compteur de vues, que la section 6.2 fait de toute façon
retirer.

**Renseigner `source_url` pour toute offre collectée.** Le champ ne coûte rien côté
moteur — la section 6.2 garantit qu'il sert uniquement à la traçabilité et que
l'application ne visite jamais l'URL — et il donne un identifiant stable,
insensible à la mise en page, aux compteurs et aux dates relatives. La `notes` de
`JOB-01` témoigne du même incident en octobre, repéré à la main faute d'URL.

### Précisions sur C3

Le piège est l'**annonce parapluie** : « nous proposons des sujets de PFE en IA,
data, cloud, cybersécurité, robotique… ». Elle ressemble à une offre, elle est
même acceptée par C5 — les noms de domaines sont reconnus comme des compétences —
mais elle n'exige rien. L'annotatrice devrait alors inventer des exigences, ce que
la section 19.2 interdit explicitement.

**C5 ne protège pas contre ce cas.** C'est pourquoi C3 existe, et pourquoi le cas
est conservé en fixture : `ai-engine/tests/fixtures/pasted_offers/amsys_pfe_multi_domaines.txt`.

### Précisions sur C4

Le gabarit compte autant que l'entreprise. Une entreprise qui publie une série de
sujets numérotés partageant **les mêmes compétences requises** produit des offres
dont `S_skills` et `S_education` sont identiques pour un CV donné : seuls
`S_projects` et `S_global` les distinguent, soit 0,30 du score. Avec 30 places,
chaque clone supplémentaire coûte une place à un domaine non couvert.

**Redondance de vecteur.** C4 s'applique aussi quand une offre, sans être un
clone, n'apporte **aucune compétence que le corpus ne contienne déjà**. Son
`S_skills` se calcule alors sur un sous-ensemble de ce qu'une autre offre mesure
déjà, et elle consomme une place sans ajouter de pouvoir discriminant.

**Exception : la couverture de domaine l'emporte.** La redondance de vecteur ne
justifie un rejet que si le **domaine de l'offre est déjà représenté**. L'équilibre
des domaines est un objectif de collecte explicite de la spécification du projet ; une offre qui
double un domaine à une seule entrée apporte de la variété de classement même si
toutes ses compétences existent ailleurs.

| Offre | Compétences nouvelles | Domaine | Décision |
|---|---|---|---|
| Ampere « SDV Automotive Gadget » | 0 | `embarque`, déjà 3 offres | **écartée** |
| Integration Objects « NodeSet2 » | 0 | `embarque`, déjà 3 offres | **écartée** |
| Golden Horizon « Java / Spring Boot » | 0 | `backend`, **1 seule offre** | **retenue** (`JOB-29`) |

### Précisions sur C5 — règle d'enrichissement du dictionnaire

Adoptée le **2026-11-29**, après que trois offres de suite n'ont franchi le seuil
que grâce à un ajout dans `skills.yaml`.

> **Le dictionnaire ne s'enrichit que de technologies que l'offre NOMME.**
> Il ne s'enrichit jamais d'un concept créé pour qu'une offre franchisse C5.

Les deux types d'ajout n'ont pas la même valeur scientifique :

| Type | Exemples | Légitime ? |
|---|---|---|
| **Technologie nommée** | `unity`, `opc-ua`, `yolo`, `circom`, `arcface`, `expo` | **Oui.** L'offre écrit le nom, le dictionnaire l'ignorait : c'est un trou de couverture à combler |
| **Concept qui franchit le seuil** | `pwa` et `payment-gateway` (refusés le 2026-11-29) ; `relational-database`, `pdf-generation`, `data-science` (antérieurs à la règle) | **Non.** L'entrée serait créée *parce que* l'offre serait refusée sans elle, ce qui rend C5 non contraignant par construction |

Sans cette règle, C5 ne refuse plus jamais rien : il suffit d'élargir le
dictionnaire jusqu'à ce que l'offre passe.

**Cas antérieurs à la règle, à déclarer tels quels.** `JOB-08` et `JOB-11`
ne franchissaient le seuil que grâce à `relational-database`, `pdf-generation` et
`data-science`, ajoutés avant l'adoption de la règle. Ces deux offres restent dans
le corpus, mais elles n'y seraient pas entrées sous la règle actuelle. Deux
options, à trancher avant le gel du dictionnaire :

- **les garder** et écrire dans le rapport que la règle a été adoptée en cours de
  collecte, ce qui est une situation de recherche ordinaire (recommandé) ;
- **les retirer**, ce qui coûte 2 offres réelles et 3 entrées de dictionnaire.

### Gel du dictionnaire

`skills.yaml` doit être **figé en même temps que `config/frozen.yaml`**, à la fin
de la semaine 6, et plus modifié ensuite. Sans date de gel, on ne peut pas dire
quelle version du dictionnaire a produit les résultats rapportés.

---

## 2. Journal de collecte

À tenir à jour. Il sert au rapport : on y lit combien d'offres ont été examinées,
combien retenues, et pour quelles raisons les autres ont été écartées. Un corpus
sans journal de collecte n'est pas défendable.

### Offres retenues

| Id | Entreprise | Domaine | Collectée le |
|---|---|---|---|
| JOB-01 | Responsive Web Systems | fullstack | 2026-10-13 |
| JOB-02 | Smart Conseil | frontend | 2026-10-13 |
| JOB-03 | Smart Conseil | backend | 2026-10-13 |
| JOB-04 | — | frontend | 2026-10-13 |
| JOB-05 | The Bridge — 9antra.tn | fullstack | 2026-11-29 |
| JOB-06 | The Bridge — 9antra.tn | fullstack | 2026-11-29 |
| JOB-07 | NaviTrends | devops | 2026-11-29 |
| JOB-08 | NaviTrends | fullstack | 2026-11-29 |
| JOB-09 | Hone VR | genie-logiciel | 2026-11-29 |
| JOB-10 | Tunisie Telecom | ia | 2026-11-29 |
| JOB-11 | NaviTrends | data | 2026-11-29 |
| JOB-12 | Integration Objects | embarque | 2026-11-29 |
| JOB-13 | Tunisie Telecom | cybersecurite | 2026-11-29 |
| JOB-14 | Olindias | cybersecurite | 2026-11-29 |
| JOB-15 | Hone VR | mobile | 2026-11-29 |
| JOB-16 | Ampere Software Technology | embarque | 2026-11-29 |
| JOB-17 | Nexor Robotics | cybersecurite | 2026-11-29 |
| JOB-18 | Sud HT | fullstack | 2026-11-29 |
| JOB-19 | Axe Finance | devops | 2026-11-29 |
| JOB-20 | Axe Finance | genie-logiciel | 2026-11-29 |
| JOB-21 | Wevioo | ia | 2026-11-29 |
| JOB-22 | Ampere Software Technology | embarque | 2026-11-29 |
| JOB-23 | BeeDigital | fullstack | 2026-11-29 |
| JOB-24 | ECMConsulting | mobile | 2026-11-29 |
| JOB-25 | Contractzlab | devops | 2026-11-29 |
| JOB-26 | Aiventu | cybersecurite | 2026-11-29 |
| JOB-27 | Tunisie Telecom | data | 2026-11-29 |
| JOB-28 | Trinovatech | **reseaux** | 2026-11-30 |
| JOB-29 | Golden Horizon | backend | 2026-11-30 |
| JOB-30 | BeeDigital | data | 2026-11-30 |

Plafonds C4 : **NaviTrends 3/3 (fermé)**, The Bridge 2/3, Smart Conseil 2/3, Tunisie Telecom 3/3 (fermé), Integration Objects 1/3, Olindias 1/3, Hone VR 2/3, Ampere Software Technology 2/3, Nexor Robotics 1/3, Sud HT 1/3, Axe Finance 2/3, Wevioo 1/3, BeeDigital 2/3, ECMConsulting 1/3, Contractzlab 1/3, Aiventu 1/3, Trinovatech 1/3, Golden Horizon 1/3.

### Offres examinées et écartées

| Annonce | Critère | Devenue |
|---|---|---|
| Amsys-Consulting, sujets de stage PFE (11 domaines) | C3 | fixture `amsys_pfe_multi_domaines` |
| Helloweb Hosting, Designer Graphique | C1, C2, C5 | fixture `helloweb_designer_graphique` |
| Singleton, Marketing B2B pour un studio logiciel | C2, C5 | fixture `singleton_marketing_b2b` |
| The Bridge, Property Rental Management System (Project 26) | C4 | non conservée |
| MarQenti, Ingénieur Logiciel Mobile et Web – Concierge App | C5 | fixture `marqenti_concierge_app` |
| Tunisie Telecom, sécurité API (2ᵉ envoi) | **C6** — doublon exact de JOB-13, même référence SAP 1375800257 | non conservée |
| Nexor Robotics, cybersécurité robots (2ᵉ envoi) | **C6** — doublon exact de JOB-17, référence CLD-27-02 (repli titre + entreprise, pas d'URL) | non conservée |
| IID, Étude d'intégration des indicateurs KPI | C5 — 2 compétences (`csharp`, `dotnet`) | fixture `iid_integration_kpi` |
| Ampere, Cockpit Diagnostic Stack Integration (2ᵉ envoi) | **C6** — doublon exact de JOB-16, référence Workday JOBREQ_50286439 | non conservée |
| Orange Tunisie, supervision des APN du réseau PS Core (DRS 010) | C5 — 0 compétence extraite, aucune technologie nommée | non conservée |
| NaviTrends, supervision proactive multi-serveurs (CLD4) | C4 — plafond NaviTrends 3/3 atteint, et 1 seule compétence nouvelle | non conservée |
| Orange Tunisie, inventaire réseau FH et FO (DRS 003) | C5 — 0 compétence extraite, infrastructure physique | non conservée |
| NaviTrends, prospection B2B intelligente (IA1) | C5 — 2 compétences, pipeline décrit sans outils nommés | non conservée |
| IID, indicateurs KPI (2e envoi) | **C6** — doublon de la fixture iid_integration_kpi | non conservée |
| Integration Objects, OPC UA Companion Specification Mapping Engine | **C4** — redondance : ses 4 compétences sont un sous-ensemble strict de JOB-12, même employeur et même pile | non conservée |
| Tunisie Telecom, migration cuivre vers fibre Data-Driven (PFE-26-27-TT) | C5 — 1 compétence ; et plafond Tunisie Telecom 3/3 atteint | non conservée |
| Ampere, SDV Automotive Gadget | **C4** — redondance de vecteur : ses 4 compétences existent toutes ailleurs, 3e Ampere, 4e embarqué | non conservée |

**Taux de rétention : 26 retenues sur 44 examinées** au 2026-11-30 pendant la
session de collecte du jour (JOB-01 à JOB-04 datent d'octobre).

---

## 3. Journal d'enrichissement de `skills.yaml`

Le dictionnaire est enrichi **depuis le corpus et le développement uniquement**
(risque R5), jamais depuis les CV de test (section 24, anti-fuite).

| Date | Version | Compétences | Ajouts | Déclencheur |
|---|---|---|---|---|
| — | 0.2 | 154 | état initial | — |
| 2026-11-29 | 0.3 | 156 | `odoo`, `erpnext` | JOB-07 |
| 2026-11-29 | 0.4 | 158 | `relational-database`, `pdf-generation` | JOB-08 |
| 2026-11-29 | 0.5 | 163 | `unity`, `blender`, `openxr`, `meta-quest`, `virtual-reality` (catégorie `xr`) | JOB-09 |
| 2026-11-29 | 0.6 | 164 | `yolo` | JOB-10 |
| 2026-11-29 | 0.7 | 165 | `data-science` ; alias `tableau de bord` / `dashboard` ajoutés à `data-visualization` | JOB-11 |
| 2026-11-29 | 0.8 | 166 | `opc-ua` ; alias `iiot` / `industrial iot` ajoutés à `iot` (correction de bug) | JOB-12 |
| 2026-11-29 | 0.9 | 169 | `authentication`, `access-control`, `vulnerability-assessment` | JOB-13 |
| 2026-11-29 | 0.10 | 176 | `biometrics`, `zk-proof`, `circom`, `snarkjs`, `pycryptodome`, `arcface`, `vision-transformer` | JOB-14 |
| 2026-11-29 | 0.11 | 179 | `expo`, `push-notification`, `ux-design` | JOB-15 |
| 2026-11-29 | 0.12 | 184 | `uds`, `doip`, `qnx`, `android-automotive`, `ethernet` | JOB-16 |
| 2026-11-29 | 0.13 | 192 | `ros`, `mqtt`, `websocket`, `prometheus`, `grafana`, `tls-ssl`, `suricata`, `ids-ips` | JOB-17 |
| 2026-11-29 | 0.14 | 192 | alias seulement : « tests de pénétration » sur `pentest`, « chiffrement » sur `cryptography` | JOB-17 |
| 2026-11-29 | 0.15 | 194 | `blade` (ambiguous), `phpunit` | JOB-18 |
| 2026-11-29 | 0.16 | 197 | `tinymce`, `clean-architecture`, `integration-testing` | JOB-20 |
| 2026-11-29 | 0.17 | 200 | `vector-database`, `glpi`, `sharepoint` | JOB-21 |
| 2026-11-29 | 0.18 | 203 | `autosar` (alias `arxml`), `vector-davinci`, `canoe` | JOB-22 |
| 2026-11-29 | 0.19 | 206 | `angular-material`, `jwt`, `oop` | JOB-23 |
| 2026-11-29 | 0.20 | 210 | `webrtc`, `qr-code`, `geolocation`, `gdpr` ; alias `aes-256` sur `cryptography` | JOB-24 |
| 2026-11-29 | 0.21 | 223 | écosystème Microsoft sécurité et SOC : `powershell`, `kql`, `microsoft-sentinel`, `defender-xdr`, `entra-id`, `mitre-attack`, `soc`, `soar`, `threat-intelligence`, `log-analytics`, `logic-apps`, `azure-arc`, `azure-devops` | JOB-26 |
| 2026-11-30 | 0.22 | 223 | **correctif de format** : `case_sensitive` remplacé par `aliases_cs` (voir `docs/decisions.md` D-010) ; alias « visualisation des données » sur `data-visualization` | — |
| 2026-11-30 | 0.23 | 228 | `wifi`, `bluetooth`, `lorawan`, `mobile-network`, `esp32` | JOB-28 |
| 2026-11-30 | 0.24 | 231 | `seaborn`, `jupyter`, `streamlit` | JOB-30 |

### Bugs d'alias trouvés pendant la collecte

Une frontière de mot stricte refuse un alias collé à une lettre ou un chiffre.
Tout sigle susceptible de recevoir un préfixe ou un suffixe accolé doit donc être
listé **explicitement**, alias par alias.

| Alias | Ne reconnaissait pas | Corrigé par |
|---|---|---|
| `iot` | `IIoT` | ajout de `iiot`, `industrial iot` |
| `yolo` | `YOLOv8` | ajout de `yolov3`, `yolov5`, `yolov7`, `yolov8`, `yolov11` |

Cas voisin à ne pas confondre, qui se règle dans le code et non dans le
dictionnaire : `C` reconnu à tort dans `C#` et `C++`, parce que `#` et `+` ne sont
pas des caractères de mot. Voir la section 26 de la spécification du projet.

### Faux négatifs qu'aucun alias ne corrige

Relevés pendant la collecte. Contrairement aux bugs d'alias ci-dessus, ceux-là
sont des limites **structurelles** de la correspondance par expressions figées.

| Texte de l'offre | Compétence manquée | Pourquoi |
|---|---|---|
| « Develop **unit and integration** tests » (JOB-20) | `unit-testing` | **Ellipse** : deux adjectifs partagent un nom, « unit » n'est jamais suivi de « tests ». Motif fréquent : « front and back-end », « C and C++ », « tests unitaires et d'intégration » |
| « Notions de base en **réseaux** » (JOB-13, JOB-16) | `networking` | Terme nu volontairement non aliasé : « réseaux » seul attraperait « réseaux sociaux » |
| « Créer des **API** » (JOB-08, JOB-18, JOB-19) | `rest-api` | « api » nu volontairement refusé : conflit avec l'Automate Programmable Industriel |

Les deux derniers sont des arbitrages assumés : les corriger coûterait plus en
faux positifs qu'il ne rapporterait. Le premier ne se corrige pas par le
dictionnaire du tout — il faudrait résoudre l'ellipse. Les trois sont à citer dans
l'analyse d'erreurs (section 21) et dans les limites (section 31).

### Masquage entre alias

Audit du **2026-11-29** sur les 476 alias du dictionnaire : **41 couples de
masquage**, dont 38 préexistaient à la collecte du jour. Avec la règle de la
correspondance la plus longue prioritaire, un alias long qui contient un alias
court d'une autre compétence efface cette autre compétence quand il gagne.

**Le masquage n'est pas un bug en soi.** Il faut distinguer deux cas :

| Situation | Exemples | Verdict |
|---|---|---|
| Le terme long est une compétence **différente** | `React Native` masque `React` · `C#` masque `C` · `GitHub Actions` masque `GitHub` · `Spring Boot` masque `Spring` · `tableau de bord` masque `Tableau` (le logiciel) | **Voulu.** C'est ce qui applique la règle de la section 3 : une compétence n'en implique jamais une autre |
| Le terme long est une **spécialisation** qui contient réellement la courte | `Embedded Linux` implique Linux | **Nuisible.** L'entrée `embedded-linux` n'a donc pas été créée |

Question à se poser avant d'ajouter un alias long : *est-ce autre chose, ou la même
chose en plus précis ?* Autre chose → le masquage est souhaitable. Plus précis →
ne pas créer l'entrée.

Cas sans conséquence relevés par l'audit : `expo go` / `Go` et `tableau de bord` /
`Tableau` ne se gênent pas réellement, parce que `go` et `tableau` sont
`case_sensitive`. L'audit ne modélise pas la sensibilité à la casse et les
sur-signale.

### Offres d'infrastructure : la vraie limite de couverture

Diagnostic posé le **2026-11-30** puis **corrigé le même jour**. Voir
`docs/decisions.md`, D-011 et sa révision.

La limite ne porte pas sur le domaine `reseaux` — `JOB-28` y est entrée avec 8
compétences. Elle porte sur les offres qui décrivent une **architecture** au lieu de
nommer des **outils**, quel que soit leur domaine.

| Offre examinée | Compétences | Pourquoi |
|---|---|---|
| Orange Tunisie DRS 010 — supervision des APN du réseau PS Core | **0** | architecture télécom, aucun outil nommé |
| Orange Tunisie DRS 003 — inventaire du réseau FH et FO | **0** | infrastructure physique |
| NaviTrends CLD4 — supervision multi-serveurs | 6 | en fait du DevOps ; plafond C4 atteint |
| Contractzlab — DevOps / MLOps | 9 | en fait du DevOps → retenue en `devops` |
| Aiventu — SOC Microsoft | 17 | en fait de la cybersécurité → retenue en `cybersecurite` |
| **Trinovatech — IoT & télécommunications** | **8** | **nomme ses protocoles → retenue en `reseaux`** |

La ligne de partage est le **vocabulaire**, pas le domaine. Les deux offres Orange
décrivent des architectures télécom — PS Core, APN, FH, FO — et obtiennent 0
compétence. Trinovatech décrit le même univers mais nomme MQTT, BLE, Wi-Fi,
LoRaWAN, 4G, TCP/IP et ESP32 : 8 compétences. Faire entrer les premières supposerait
de créer des entrées de concepts (`supervision`, `kpi`, `anomaly-detection`), ce que
C5 interdit.

**Ce qu'il faut déclarer dans le rapport** : le corpus exclut une classe entière
d'offres — celles qui énoncent une architecture plutôt qu'une pile — y compris
lorsqu'elles sont techniquement riches. C'est une limite de l'extraction par
dictionnaire, pas un biais de collecte.

**Alternative écartée** : remplir `reseaux` avec des offres DevOps ou cybersécurité
mal étiquetées. Un jury accepte une limite mesurée ; il n'accepte pas un corpus dont
les étiquettes de domaine ont été arrangées. `JOB-28` y est entrée sur le seul
fondement de son texte.

À reprendre dans la section 31 de la spécification du projet.

### `JOB-04` : exception antérieure aux critères

`JOB-04` (Alirna, WordPress / Elementor) n'obtient que **2 compétences extraites** —
`wordpress` et `elementor` — et ne satisfait donc pas C5. Elle a été collectée en
octobre, avant l'adoption des critères, et ses propres `notes` la décrivaient déjà
comme une « offre frontière ».

Elle est **conservée en l'état**, au même titre que `JOB-08` et `JOB-11`, et cette
exception est déclarée plutôt que corrigée en silence. Trois options restent
ouvertes, à trancher avant le gel :

- la garder et écrire dans le rapport que les critères ont été adoptés en cours de
  collecte (recommandé, et cohérent avec le traitement de `JOB-08` et `JOB-11`) ;
- la retirer du corpus et la verser aux fixtures, ce qui serait cohérent avec le sort
  de MarQenti et d'IID, écartées pour la même raison ;
- enrichir le dictionnaire, ce que C5 interdit désormais.

### Troisième type d'ajout : l'alias sur une entrée existante

Distinct des deux types du tableau C5. Quand une offre nomme une compétence **déjà
présente** avec une formulation que le dictionnaire ignore, ajouter l'alias est
non seulement légitime mais **c'est exactement l'objet de la normalisation**
(section 4 de la spécification du projet).

| Alias ajouté | Entrée existante | Offre |
|---|---|---|
| `tests de pénétration` | `pentest` | JOB-17 |
| `chiffrement`, `chiffrement des données`, `encryption` | `cryptography` | JOB-17 |
| `iiot`, `industrial iot` | `iot` | JOB-16 |
| `tableau de bord`, `dashboard` | `data-visualization` | JOB-11 |

Ces ajouts ne créent pas de nouvelle compétence : ils rattachent une écriture
supplémentaire à un identifiant canonique qui existait déjà.

### Limite à déclarer dans le rapport

Trois offres retenues (**JOB-08, JOB-09, JOB-11**) ne franchissaient pas le seuil
C5 **avant** cet enrichissement. Deux conséquences à écrire noir sur blanc dans la
section des limites :

1. On ne peut pas affirmer que « le corpus ne contient que des offres suffisamment
   spécifiées ». Il faut dire que le dictionnaire a été étendu depuis le corpus,
   et combien de fois.
2. Le F1 d'extraction mesuré (QR3) sera **optimiste** sur ces offres : le
   dictionnaire a vu leur vocabulaire. La mesure reste valide — les `gold_skills`
   sont écrits à la main et indépendamment — mais elle décrit un extracteur ajusté
   à ce corpus, pas un extracteur générique.

Ce qui resterait illégitime, et n'a pas été fait : inventer des compétences pour
sauver une offre qui n'en nomme aucune. C'est le motif de rejet d'Amsys et de
Singleton.

### Termes volontairement refusés

| Terme | Raison |
|---|---|
| `api` nu | en français « API » désigne aussi l'Automate Programmable Industriel, déjà en alias de `plc` : faux positifs garantis sur les offres d'automatisme |
| `VR` nu | sigle de deux lettres, même prudence |
| `Cloud` nu | trop générique ; `aws`, `azure`, `gcp` existent |
| `industrie 4.0` | domaine, pas compétence |
| `anomalies` nu | trop générique ; n'ajouter « détection d'anomalies » que si la formulation complète apparaît |
| `gamification`, `VRP`, `RSE` | concepts de conception ou extra-techniques |
| `qualité des données` | frontière floue entre compétence et livrable — à rediscuter |

---

## 4. Vérités terrain : rappel des interdits

- `gold_skills` et `gold_conditions` sont rédigés **à la main, avant** d'exécuter
  l'extracteur, et ne sont **jamais** transmis au moteur. Le moteur ne lit que
  `title` + `description`.
- Les compétences attendues des CV de test sont ailleurs :
  `evaluation/gold/cv_skills_gold.json`.
- `source_url` sert uniquement à la traçabilité. L'application ne visite jamais
  cette URL.
- Au 2026-11-29, **les `gold_skills` et `gold_conditions` de JOB-01 à JOB-11 sont
  encore vides.** C'est la tâche bloquante de l'étape 1.

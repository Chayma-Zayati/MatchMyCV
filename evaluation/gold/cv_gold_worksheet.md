# Feuille de travail — compétences de référence des CV de test

Destination : `evaluation/gold/cv_skills_gold.json` (section 22 de la spécification du projet).
C'est la mesure **principale** de QR3 : quelle part des erreurs de classement vient
de l'extraction plutôt que du moteur.

## Avant de commencer

**Ouvre le PDF, pas un texte extrait.** Cette feuille ne contient volontairement
aucun texte de CV : sept des douze sont sur deux colonnes, et l'extraction
automatique en mélange l'ordre. Tu dois lire ce qu'un humain lit.

**N'exécute l'extracteur sur aucun CVT tant que `cv_skills_gold.json` n'est pas
commité.** Si un outil te montre une extraction ou un score sur un CVT avant cela,
arrête-toi et consigne-le dans `docs/decisions.md`.

## Comment remplir

- Écris les termes **exactement comme ils apparaissent dans le CV** : ne corrige
  ni l'orthographe, ni la casse, ni les espaces, ni les abréviations. Le script
  les convertira en identifiants canoniques. Cette feuille ne donne volontairement
  aucun exemple de technologie, pour ne pas influencer ta lecture.
- Un terme que le dictionnaire ne connaît pas est **signalé, jamais supprimé ni
  remplacé**. C'est toi qui décides alors de son identifiant, à la main. Ce sont
  précisément les faux négatifs que QR3 doit révéler.
- **Le dictionnaire ne change pas** à cause de ce que tu lis ici (section 5.3).
- Une compétence citée dans un projet compte autant qu'une compétence listée.
- Les diplômes, langues, années d'expérience et savoir-être ne sont **pas** des
  compétences (section 14).
- Ne touche pas aux lignes `---8<---` : elles délimitent les blocs pour le script.
- Passe `statut: a-faire` à `statut: fait` quand un CV est terminé.


---8<--- CVT-01
## CVT-01 — Backend Java / Spring, Master 1 Génie Logiciel
*fr · mise en page mixte · `dataset/cvs/test/CVT-01.pdf`*
```yaml
statut: a-faire
skills:
  - Java
  - SQL
  - JavaScript
  - Python
  - SpringBoot
  - Spring MVC
  - Hibernate
  - API REST
  - HTML
  - CSS
  - React.js
  - MySQL
  - PostgreSQL
  - Git
  - GitHub
  - Postman
  - IntelliJ
  - VS Code
  - POO
  - UML
  - MVC
  - Scrum
  - Spring Boot
  - Axios
notes: "Python est indiqué avec le niveau bases. Scrum est indiqué comme notions. SpringBoot et Spring Boot sont conservés séparément car les deux graphies apparaissent. Axios apparaît uniquement dans le projet Task Management."
```

---8<--- CVT-02
## CVT-02 — Licence 3 Informatique de gestion, débutant, aucun stage
*fr · mise en page deux colonnes · `dataset/cvs/test/CVT-02.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
  - HTML
  - CSS
  - JavaScript
  - MySQL
  - SQL
  - VS Code
  - XAMPP
  - UML
  - Bootstrap
notes: "JavaScript est indiqué avec le niveau bases dans la liste de compétences. Bootstrap apparaît uniquement dans le projet Mini site vitrine. Algorithmique retiré."
```

---8<--- CVT-03
## CVT-03 — Full-stack JavaScript, élève ingénieur 3e année, CV en anglais
*en · mise en page deux colonnes · `dataset/cvs/test/CVT-03.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
  - JavaScript
  - React
  - HTML
  - CSS
  - Bootstrap
  - Node.js
  - Express
  - REST API
  - MongoDB
  - MySQL
  - Git
  - GitHub
  - Postman
  - VS Code
  - Figma
  - Agile / Scrum
  - JWT
  - localStorage
  - Chart.js
notes: "JWT, localStorage et Chart.js apparaissent dans les projets, pas dans la liste Technical Skills. Node apparaît également dans la description du projet EventHub et sous la forme Node backend dans l'expérience."
```

---8<--- CVT-04
## CVT-04 — Data science et analyse de données, Master 1
*fr · mise en page une colonne · `dataset/cvs/test/CVT-04.pdf`*
```yaml
statut: a-faire
skills:
  - Python
  - Pandas
  - NumPy
  - data visualization
  - Machine Learning
  - Jupyter Notebook
  - Google Colab
  - Power BI
  - Excel
  - SQL
  - MySQL
  - Git
  - HTML
  - CSS
  - Matplotlib
  - Logistic Regression
  - Random Forest
  - scikit-learn
non_skills:
  - Data cleaning
notes: "Power BI est indiqué avec le niveau bases. Machine Learning et HTML/CSS sont précédés de la mention notions. Statistiques descriptives, accuracy, confusion matrix et precision/recall retirés."
```

---8<--- CVT-05
## CVT-05 — Intelligence artificielle, Master 2, CV en anglais
*en · mise en page deux colonnes · `dataset/cvs/test/CVT-05.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
  - tokenization
  - TF-IDF
  - word embeddings
  - Neural networks
  - CNN
  - RNN
  - LSTM
  - BiLSTM
  - transfer learning
  - Python
  - Java
  - SQL
  - PyTorch
  - Keras
  - scikit-learn
  - NLTK
  - Jupyter
  - Google Colab
  - Git
  - normalization
  - Hugging Face tools
non_skills:
  - Text preprocessing
  - text classification
notes: "CNN est indiqué avec le niveau basics. transfer learning est indiqué avec basic understanding. Java est indiqué sous la forme a little Java. basic evaluation metrics, accuracy, F1-score et cosine similarity retirés."
```

---8<--- CVT-06
## CVT-06 — Réseaux et télécommunications, Licence 3
*fr · mise en page une colonne · `dataset/cvs/test/CVT-06.pdf`*
```yaml
statut: a-faire
skills:
  - adressage IPv4
  - subnetting
  - VLAN
  - routage statique
  - DHCP
  - DNS
  - TCP/IP
  - Linux Ubuntu
  - Windows
  - Cisco Packet Tracer
  - VirtualBox
  - Wireshark
  - ping
  - scripts shell
non_skills:
  - Configuration routeur / switch
  - Commandes Linux
  - Diagnostic réseau
  - Câblage et équipements réseau
notes: "Diagnostic réseau et Wireshark sont indiqués avec le niveau de base. notions de sécurité et gestion des utilisateurs et droits retirés. Cisco CCNA est une certification en préparation, pas une compétence."
```

---8<--- CVT-07
## CVT-07 — Sécurité informatique, Master 1
*fr · mise en page une colonne · `dataset/cvs/test/CVT-07.pdf`*
```yaml
statut: a-faire
skills:
  - OWASP Top 10
  - analyse de vulnérabilités
  - Linux
  - TCP/IP
  - DNS
  - HTTP
  - Active Directory
  - Python
  - Bash
  - C
  - Burp Suite
  - Nmap
  - Wireshark
  - Metasploit
  - Git
  - Kali Linux
  - VirtualBox
  - VS Code
  - GitHub
  - sockets
non_skills:
  - méthodologie de test d'intrusion
notes: "OWASP Top 10 et Active Directory sont précédés d'une mention notions. C est indiqué sous la forme un peu de C. Metasploit est indiqué avec le niveau bases. reconnaissance et rédaction de rapports retirés. eJPT est une certification en préparation ; CTF est une activité de compétition."
```

---8<--- CVT-08
## CVT-08 — Développement mobile Flutter et Android, Master 1
*fr · mise en page deux colonnes · `dataset/cvs/test/CVT-08.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
  - Flutter
  - Dart
  - Kotlin
  - Android Studio
  - Java
  - Python
  - C
  - HTML
  - CSS
  - JavaScript
  - SQL
  - SQLite
  - Git
  - GitHub
  - VS Code
  - SharedPreferences
  - API REST
  - JSON
notes:
  - "SharedPreferences apparaît uniquement dans la description du projet Application de recettes."
  - "API REST et JSON apparaissent dans CONNAISSANCES sous la forme Notions API REST et JSON."
  - "Bases de programmation orientée objet retiré : formulation générale."
```

---8<--- CVT-09
## CVT-09 — Administration systèmes, DevOps et cloud, élève ingénieur 2e année
*fr · mise en page deux colonnes · `dataset/cvs/test/CVT-09.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
  - Linux
  - Windows Server
  - Ubuntu
  - Docker
  - Docker Compose
  - VirtualBox
  - AWS
  - TCP/IP
  - DNS
  - DHCP
  - SSH
  - Bash
  - Python
  - Git
  - YAML
  - CI/CD
  - Windows
  - adressage IP
notes:
  - "AWS est présenté comme Notions AWS."
  - "CI/CD apparaît sous la forme Notions de CI/CD vues en cours."
  - "Windows apparaît dans la description du stage ; Windows Server figure dans la liste des compétences."
  - "adressage IP apparaît dans la description du mini projet réseau."
  - "machines virtuelles et commandes Linux non ajoutées séparément."
```

---8<--- CVT-10
## CVT-10 — Profil polyvalent : développement, systèmes et projets collectifs, Master 1
*fr · mise en page deux colonnes · `dataset/cvs/test/CVT-10.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
  - Java
  - Python
  - C
  - JavaScript
  - PHP
  - HTML
  - CSS
  - React
  - Bootstrap
  - MySQL
  - MongoDB
  - VS Code
  - IntelliJ
  - Git
  - Figma
  - JSON
  - Packet Tracer
notes: "API retiré conformément à la règle de refus. JSON apparaît dans AUTRES CONNAISSANCES sous la forme Travail avec API et JSON. Packet Tracer apparaît uniquement dans la description du mini projet réseau."
```

---8<--- CVT-11
## CVT-11 — Profil voisin : électronique, systèmes embarqués et IoT, Master 1
*fr · mise en page deux colonnes · `dataset/cvs/test/CVT-11.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
  - C
  - C++
  - Assembleur
  - Arduino
  - ESP32
  - STM32
  - PWM
  - GPIO
  - ADC
  - UART
  - I2C
  - SPI
  - Arduino IDE
  - STM32CubeIDE
  - Proteus
  - Git
  - RTOS
  - DHT11
  - WiFi
  - LCD
  - oscilloscope
notes:
  - "Assembleur est indiqué sous la forme notions Assembleur."
  - "RTOS est indiqué sous la forme Bases de RTOS vues en cours."
  - "DHT11, WiFi et LCD apparaissent dans le projet de mesure de température."
  - "oscilloscope apparaît dans le projet Commande d'un moteur DC."
  - "timers et interruptions retirés. ports GPIO est couvert par GPIO."
```

---8<--- CVT-12
## CVT-12 — Profil voisin : mathématiques et analyse de données, Master 1
*fr · mise en page une colonne · `dataset/cvs/test/CVT-12.pdf`*
```yaml
statut: a-faire
skills:
  - programmation procédurale
  - Python
  - pandas
  - C++
  - Java
  - Jupyter Notebook
  - Excel
  - VS Code
notes:
  - "pandas apparaît uniquement dans la description du projet d'étude statistique."
  - "notions Java : niveau explicitement limité."
  - "Statistiques, probabilités, algèbre linéaire, optimisation, algorithmique et structures de données retirés de la liste des compétences."
  - "Algorithmes de recherche et de tri, moyenne, médiane, variance et écart-type ne sont pas ajoutés."
```

---8<--- FIN
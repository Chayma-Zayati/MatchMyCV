# Feuille de travail — compétences de référence des CV de test

Destination : `evaluation/gold/cv_skills_gold.json` (section 22 du CLAUDE.md).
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
notes:
```

---8<--- CVT-02
## CVT-02 — Licence 3 Informatique de gestion, débutant, aucun stage
*fr · mise en page deux colonnes · `dataset/cvs/test/CVT-02.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
notes:
```

---8<--- CVT-03
## CVT-03 — Full-stack JavaScript, élève ingénieur 3e année, CV en anglais
*en · mise en page deux colonnes · `dataset/cvs/test/CVT-03.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
notes:
```

---8<--- CVT-04
## CVT-04 — Data science et analyse de données, Master 1
*fr · mise en page une colonne · `dataset/cvs/test/CVT-04.pdf`*
```yaml
statut: a-faire
skills:
notes:
```

---8<--- CVT-05
## CVT-05 — Intelligence artificielle, Master 2, CV en anglais
*en · mise en page deux colonnes · `dataset/cvs/test/CVT-05.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
notes:
```

---8<--- CVT-06
## CVT-06 — Réseaux et télécommunications, Licence 3
*fr · mise en page une colonne · `dataset/cvs/test/CVT-06.pdf`*
```yaml
statut: a-faire
skills:
notes:
```

---8<--- CVT-07
## CVT-07 — Sécurité informatique, Master 1
*fr · mise en page une colonne · `dataset/cvs/test/CVT-07.pdf`*
```yaml
statut: a-faire
skills:
notes:
```

---8<--- CVT-08
## CVT-08 — Développement mobile Flutter et Android, Master 1
*fr · mise en page deux colonnes · `dataset/cvs/test/CVT-08.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
notes:
```

---8<--- CVT-09
## CVT-09 — Administration systèmes, DevOps et cloud, élève ingénieur 2e année
*fr · mise en page deux colonnes · `dataset/cvs/test/CVT-09.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
notes:
```

---8<--- CVT-10
## CVT-10 — Profil polyvalent : développement, systèmes et projets collectifs, Master 1
*fr · mise en page deux colonnes · `dataset/cvs/test/CVT-10.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
notes:
```

---8<--- CVT-11
## CVT-11 — Profil voisin : électronique, systèmes embarqués et IoT, Master 1
*fr · mise en page deux colonnes · `dataset/cvs/test/CVT-11.pdf`*
> Deux colonnes : lis le PDF, l'ordre du texte extrait est trompeur.
```yaml
statut: a-faire
skills:
notes:
```

---8<--- CVT-12
## CVT-12 — Profil voisin : mathématiques et analyse de données, Master 1
*fr · mise en page une colonne · `dataset/cvs/test/CVT-12.pdf`*
```yaml
statut: a-faire
skills:
notes:
```

---8<--- FIN

# Rapport de PFA — rédaction

Les chapitres sont rédigés **en Markdown dans le dépôt** (versionné, rapide à
relire), puis convertis en Word avec pandoc en fin de semaine, en appliquant le
modèle de l'ISIMM s'il en existe un.

## Les trois règles de rédaction

1. **Chaque chiffre vient d'un fichier de résultats.** Tout tableau porte
   juste au-dessus un commentaire HTML (`<!-- Source : ... -->`) nommant le
   fichier d'où viennent ses valeurs. Un chiffre sans source n'entre pas dans le
   rapport.
2. **Aucune référence bibliographique n'est écrite sans avoir été vérifiée** —
   titre, auteurs, année. C'est le risque principal du chapitre 1 : une référence
   inventée a l'air vraie. Les emplacements qui en demandent une portent la marque
   `[RÉF À VÉRIFIER]`, à remplacer après contrôle. Huit références vraies valent
   mieux que vingt-cinq douteuses.
3. **Formulations prudentes.** 12 CV donnent une *indication*, jamais une
   démonstration. Un test de Wilcoxon est *indicatif*. Un résultat défavorable à la
   méthode proposée est rapporté et analysé, pas atténué.

## État

| Chapitre | Fichier | État |
|---|---|---|
| 1 — État de l'art | `01-etat-de-l-art.md` | à écrire (mercredi) |
| 2 — Spécification | `02-specification.md` | à écrire (mercredi) |
| 3 — Conception | `03-conception.md` | à écrire (mardi après-midi) |
| 4 — Protocole expérimental | `04-protocole.md` | **écrit** |
| 5 — Résultats et analyse d'erreurs | `05-resultats.md` | à écrire (mardi matin) |
| 6 — Réalisation | `06-realisation.md` | à écrire (mardi après-midi) |
| 7 — Menaces à la validité | `07-menaces-validite.md` | à écrire (mardi matin) |
| Introduction, conclusion, résumés | `00-introduction.md`, `08-conclusion.md` | à écrire (mercredi) |

Le **journal complet des décisions** (D-001 à D-052) ira en annexe du rapport :
il est déjà tenu dans `docs/decisions.md` et dans `CLAUDE.md` §36.

## Deux points à vérifier par l'étudiante

- **Déclaration d'usage de l'IA.** Ce dépôt ne contient aucun document de l'ISIMM
  précisant si une déclaration est attendue, ni sous quelle forme. **À vérifier
  auprès de l'établissement** : si elle l'est, une phrase est à ajouter dans
  l'introduction ou en annexe. Rien n'est écrit ici à ce sujet tant que l'exigence
  n'est pas connue.
- **Modèle Word de l'ISIMM.** S'il existe, la conversion pandoc doit l'utiliser
  comme `--reference-doc`. Sinon, la mise en page sera faite à la main.

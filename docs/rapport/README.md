# Rapport de PFA — rédaction

**Format arrêté le 2026-12-23 : un COMPTE RENDU de 10 pages au maximum**, police 11
ou 12. Le plan en huit chapitres (30 à 45 pages) est abandonné : le chapitre 4 déjà
rédigé faisait à lui seul 10 à 12 pages. Il reste dans ce dossier comme **document de
travail**, non rendu, et a servi de matière première au protocole du compte rendu.

| Fichier | État |
|---|---|
| `compte-rendu.md` | **le rendu** — 10 pages max, à convertir en Word |
| `04-protocole.md` | document de travail, non rendu |

## Budget de pages

| Section | Pages prévues |
|---|---|
| Résumé | 0,25 |
| 1 — Introduction et objectifs | 0,75 |
| 2 — Approche et architecture | 1,5 |
| 3 — Protocole | 1,5 |
| 4 — Résultats | 2,5 |
| 5 — Analyse d'erreurs et limites | 1,5 |
| 6 — Réalisation | 1 |
| 7 — Conclusion et perspectives | 0,75 |
| 8 — Références | 0,25 |
| **Total** | **10** |

**En cas de dépassement, on coupe des mots** — jamais la taille de police, jamais les
marges.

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

`compte-rendu.md` est **assemblé** : les neuf sections sont écrites, les douze
tableaux portent leur commentaire de source, et les chiffres viennent tous de
`evaluation/results/`.

Reste à faire, et ce sont **deux tâches de l'étudiante** :

1. **La section 8, Références.** Elle liste les huit sources réellement utilisées par
   le projet, mais **aucune n'est rédigée** : il faut relever la référence exacte de
   chacune après l'avoir ouverte. Une référence inventée a l'air vraie.
2. **La conversion en Word et le comptage réel des pages.** L'estimation est de 8,5 à
   9,5 pages en 11 points ; seule la conversion la confirme. Si cela dépasse, couper
   d'abord le tableau NDCG par CV (§4.1), puis le tableau des limites (§5.3), qui sont
   les deux plus denses.

Le journal des décisions (D-001 à D-052) reste dans `docs/decisions.md` : il n'entre
pas dans les 10 pages, et peut être cité comme pièce jointe du dépôt.

## Deux points à vérifier par l'étudiante

- **Déclaration d'usage de l'IA.** Ce dépôt ne contient aucun document de l'ISIMM
  précisant si une déclaration est attendue, ni sous quelle forme. **À vérifier
  auprès de l'établissement** : si elle l'est, une phrase est à ajouter dans
  l'introduction ou en annexe. Rien n'est écrit ici à ce sujet tant que l'exigence
  n'est pas connue.
- **Modèle Word de l'ISIMM.** S'il existe, la conversion pandoc doit l'utiliser
  comme `--reference-doc`. Sinon, la mise en page sera faite à la main.

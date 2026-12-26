# Rapport de PFA — rédaction

**Format arrêté le 2026-12-23 : un COMPTE RENDU de 10 pages au maximum**, police 11
ou 12. Le plan en huit chapitres (30 à 45 pages) est abandonné : le chapitre 4 déjà
rédigé faisait à lui seul 10 à 12 pages. Il reste dans ce dossier comme **document de
travail**, non rendu, et a servi de matière première au protocole du compte rendu.

| Fichier | État |
|---|---|
| `MatchMyCV-compte-rendu.docx` | **LE RENDU** — 10 pages, réécrit à la première personne et remesuré le 2026-12-24 |
| `compte-rendu.md` | la source Markdown, à rééditer puis reconvertir |
| `page-de-garde.md` | la page de garde, concaténée devant le corps |
| `04-protocole.md` | document de travail, non rendu |

## Reconvertir après une modification

```bash
pandoc docs/rapport/page-de-garde.md docs/rapport/compte-rendu.md \
  -o docs/rapport/MatchMyCV-compte-rendu.docx --from=gfm+raw_attribute
```

La mise en forme de la page de garde (centrage, corps 30 pt du titre) est appliquée
**dans Word** après conversion : pandoc la rend à plat. Une reconversion l'écrase, il
faut donc la refaire. Fermer le document dans Word avant de reconvertir, sinon pandoc
refuse d'écrire le fichier.

**Mesuré le 2026-12-26** : **10 pages**, page de garde comprise. Corps en **Aptos
12 pt**, marges de **2,5 cm** sur les quatre côtés. 3 862 mots de source Markdown.

**Déclaration d'usage de l'IA, ajoutée le 2026-12-26.** Elle ferme la question que ce
fichier posait ci-dessous : l'usage d'un assistant de programmation est **déclaré dans le
compte rendu**, à la fin de la section 6, et non seulement détectable dans le dépôt. Elle
nomme ce qui a été fait avec assistance (une partie du code, la rédaction) et ce qui ne
pouvait pas l'être : les 570 paires annotées, les 101 verdicts sémantiques, la collecte
des 30 offres et leurs 276 compétences de référence, et les décisions de
`docs/decisions.md`. **Reste à vérifier auprès de l'établissement** si une forme
particulière est attendue.

**Coût en pages, payé en mots.** Les 80 mots de la déclaration ont fait passer le document
à 11 pages. Rendus par quinze coupes, toutes des redites — la pré-inscription des
hypothèses redite trois fois, la première des « trois propriétés vérifiées » de §6 déjà
établie en §2.5, la seconde anecdote de garde-fou de §3.1 qui portait la même leçon que
celle de §6, les rôles des références resserrés, et la ligne finale devenue inutile
puisque la déclaration dit déjà d'où viennent les chiffres. **Aucun chiffre retiré** :
les 29 valeurs clés sont revérifiées dans le PDF. Ni la police ni les marges n'ont bougé.
À retenir si l'exercice se représente : **reformuler ne rend presque pas de lignes**, seule
la suppression d'une redite en rend.

Le comptage de pages de Word (`ComputeStatistics`, `Range.Information`) n'est **pas
fiable** dans un Word piloté sans interface — 23, 26, 38 ou 77 pour un même fichier. La
seule méthode retenue : exporter en PDF (`ExportAsFixedFormat`) puis compter les
`/Type /Page`.

**Réécriture du 2026-12-24 — la voix.** Le corps est passé à la **première personne** :
les décisions, les hésitations et les erreurs sont attribuées, parce qu'un compte rendu
de projet est le récit d'un travail et non une notice. Deux règles tenues : aucune
anecdote personnelle inventée — chaque épisode raconté est tracé dans le dépôt ou dans
`docs/decisions.md` — et **aucun chiffre modifié**. Le coût en pages a été rendu par des
coupes de mots : les deux schémas ASCII sont devenus des phrases, le tableau des méthodes
comparées aussi, le tableau des références est devenu un paragraphe, et trois passages
redondants ont été supprimés. Ni la police ni les marges n'ont été touchées.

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

1. **La section 8, Références.** Elle nomme les huit sources réellement utilisées par
   le projet, mais **aucune n'est rédigée** : il faut relever la référence exacte de
   chacune après l'avoir ouverte, **y compris la date de consultation d'ESCO**, qui
   n'existe nulle part dans le dépôt. Une référence inventée a l'air vraie.
2. ~~La conversion en Word et le comptage réel des pages.~~ **Faite le 2026-12-23** :
   11 pages au premier jet, ramenées à **10** par trois coupes de mots — le titre du
   corps, devenu un doublon de la page de garde ; le tableau NDCG par CV (§4.1) ; et la
   note de clôture, ramenée à une ligne. Ni la police ni les marges n'ont été touchées.
   Si une modification future fait repasser à 11, couper le tableau des limites (§5.3),
   le plus dense de ceux qui restent.
3. **Le nom de l'encadrant ou de l'encadrante**, laissé en « [à compléter] » sur la page
   de garde : rien dans le dépôt ne le donne, et il ne s'invente pas.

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

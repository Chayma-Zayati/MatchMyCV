# Textes collés, pour le contrôle de cohérence de la section 26

`avidea_qa_automatisation.txt` est le texte de l'offre **telle qu'une candidate la
collerait**, c'est-à-dire l'intitulé suivi du corps de l'annonce.

## Pourquoi cette fixture, et pas celle de `ai-engine/tests/fixtures/pasted_offers/`

La fixture du moteur, `avidea_qa_automatisation.txt`, porte une ligne de bandeau —
« AVIDEA - Tunis, Tunisie » — que la section 6.2 fait **retirer** d'une description
enregistrée, au même titre que le nombre de candidats ou la date relative. Elle est
parfaitement adaptée à ce pour quoi elle a été écrite : éprouver l'extraction sur du texte
réel, bandeau compris.

Elle ne convient pas au contrôle d'**identité**. La section 17.1 promet le même score pour
le *même* texte d'offre ; comparer une fixture avec bandeau à `JOB-103` sans bandeau
comparerait **deux textes différents**, et un écart de score ne prouverait rien d'autre que
cette différence. Le constat date du 2026-12-06.

## Ce que le test garantit sur ce fichier

`IdentiteParcoursTest` vérifie que ce fichier est **exactement** `title` + `\n` +
`description` de `database/seeds/jobs/JOB-103.json`. Le fichier ne peut donc pas dériver en
silence : s'il divergeait, le contrôle d'identité comparerait à nouveau deux textes
différents sans le dire, et c'est précisément le piège qu'on vient d'éviter.

# Guide de rédaction des `gold_skills` et `gold_conditions`

`gold_skills` est la liste des compétences que **toi, en tant qu'humaine**, tu lis
dans l'offre. Elle sert de référence pour mesurer plus tard si l'extracteur trouve
les bonnes compétences (précision, rappel, F1 — section 22 de la spécification du projet).

C'est pour cela que tu dois la remplir **avant** d'avoir écrit ou lancé
l'extracteur, et sans t'aider de lui.

> **Avertissement du 2026-11-30.** Pendant la collecte du corpus, une approximation
> de l'extracteur a été utilisée pour vérifier le seuil des 3 compétences (C5), et
> ses sorties ont été affichées offre par offre. L'indépendance de la vérité terrain
> côté offres est donc entamée. Trois traitements possibles, par ordre de
> préférence : **faire rédiger les `gold_skills` des offres par la seconde
> annotatrice**, qui n'a pas vu ces sorties ; ou s'appuyer principalement sur la
> mesure côté CV (`evaluation/gold/cv_skills_gold.json`), qui n'a jamais été
> exposée et que la section 22 désigne déjà comme principale ; ou rédiger quand même
> et déclarer la limite. Le choix doit être consigné dans `docs/decisions.md`.

---

## La méthode, offre par offre

1. **Ouvre `JOB-01.json` et `skills.yaml` côte à côte** dans VS Code.
2. **Lis la description en entier**, missions comprises. Une compétence citée dans
   les missions compte autant qu'une compétence citée dans les exigences.
3. **Surligne mentalement chaque technologie, langage, outil ou méthode nommé.**
4. **Pour chacun, cherche son identifiant** dans `skills.yaml` (Ctrl+F sur le mot ;
   par exemple « next » donne `nextjs`). Tu écris l'identifiant, jamais le texte de
   l'offre.
5. **S'il n'existe pas, ajoute-le d'abord à `skills.yaml`**, puis utilise son
   identifiant. Respecte la règle C5 de `dataset/README.md` : on n'ajoute qu'une
   **technologie nommée**, jamais un concept inventé pour faire passer une offre.
6. **Classe chaque compétence** : `preferred` seulement si l'offre la marque comme
   optionnelle (« un plus », « atout », « souhaité », « apprécié », « nice to
   have ») ; sinon `required`.
7. **Remplis `gold_conditions`** avec tout ce qui n'est pas une compétence : diplôme,
   expérience, langues, séniorité.
8. **Note la date** dans `annotated_at`, tes initiales dans `annotated_by`, et si tu
   as hésité, explique-le dans `notes`.

---

## Les règles pour les cas difficiles

| Dans l'offre | Ce que tu fais |
|---|---|
| « Anglais technique requis », « Français : un plus » | **Pas une compétence** : va dans `gold_conditions.languages` |
| « Bac+3 à Bac+5 », « cycle ingénieur » | **Pas une compétence** : `gold_conditions.education_levels` |
| « Rigueur, autonomie, esprit d'équipe » | **Rien** : ce sont des qualités, pas des compétences techniques |
| « Notions de CI/CD » | `ci-cd` en **required** : « notions » indique un niveau, pas une option |
| « Django, Flask **ou** FastAPI » | Les trois en **required**, et écris dans `notes` : « alternative Django/Flask/FastAPI » (décision ouverte, section 9.1) |
| « HTML / CSS / JavaScript » | Trois compétences : `html`, `css`, `javascript` |
| « AWS / EC2 » | `aws` seulement : EC2 est un service d'AWS, pas une compétence à part |
| « Développement d'APIs » | Seulement si c'est clair. « API REST » donne `rest-api` ; « APIs » tout court, sans « REST », **ne déduis pas** : laisse-le de côté et note-le |
| « Méthodologie Agile » | `agile-scrum` |
| Mot très vague (« tests », « qualité du code ») | Seulement s'il correspond clairement à une entrée (« tests unitaires » donne `unit-testing`). Dans le doute, ne l'ajoute pas et note-le |
| Outil utilisé par l'équipe, pas demandé (« utilisation de IA Claude ») | **Rien** |

La règle d'or est la même que pour l'annotation des paires : **ne note que ce qui est
écrit**, jamais ce que tu en déduis.

---

## Cas supplémentaires rencontrés dans ce corpus

Relevés pendant la collecte des 30 offres. Ils reviendront.

| Dans l'offre | Ce que tu fais |
|---|---|
| « Gérer le français, l'arabe et l'anglais » (JOB-15) | **Rien.** C'est une fonctionnalité **de l'application à développer**, pas une exigence faite au candidat. Idem « montant en lettres (fr/ar) » dans JOB-08 |
| « évaluation par IA » (JOB-09), « agents d'IA » (JOB-25) | **Rien** si aucune techno IA n'est nommée : c'est le thème du produit, pas une compétence demandée |
| « Encadrement par un mentor **senior** » | **Rien.** Décrit l'encadrant, pas le poste. Ne va pas non plus dans `gold_conditions.seniority` |
| « embauche possible en **CDI** après le stage » (JOB-24) | **Rien** dans `offer_type` : c'est une perspective, pas le contrat proposé |
| « lien Behance, **GitHub**, portfolio » dans la candidature | **Rien.** C'est où déposer son dossier, pas une compétence |
| « application Android / iOS » dans les livrables (JOB-15) | À arbitrer : plateformes cibles du produit. Si l'offre ne demande pas explicitement ces compétences, ne les mets pas |
| « Environnement **indicatif** : … » (JOB-28) | Les technologies restent `required` par défaut, mais note l'incertitude dans `notes` |
| Compétence à la fois dans « Compétences requises » **et** dans une phrase « souhaitées » (JOB-21, JOB-26, JOB-27) | Décision ouverte. En attendant : `required`, et note le chevauchement |

---

## Exemple

Sur l'offre fictive `docs/examples/JOB-01.example.json` :

> « …maîtrise de Java, Spring Boot et SQL… Anglais technique (B2) souhaité. Une
> connaissance de Docker serait un plus. Des notions de Kafka sont un atout. »

```json
"gold_skills": {
  "required": ["java", "spring-boot", "sql"],
  "preferred": ["docker", "kafka"],
  "annotated_by": "A1",
  "annotated_at": "2026-11-30"
},
"gold_conditions": {
  "languages": [{"lang": "en", "level": "B2"}]
}
```

« Anglais B2 souhaité » ne va **pas** dans `preferred` : c'est une condition, même
si elle est « souhaitée ».

---

## Vérifier que tes identifiants existent

Une faute de frappe (`springboot` au lieu de `spring-boot`) fausserait silencieusement
le F1 : la compétence compterait comme un faux négatif sans que rien ne le signale.

```powershell
python evaluation/scripts/check_gold_ids.py
```

Le script liste, pour chaque offre, les identifiants introuvables dans `skills.yaml`,
les doublons entre `required` et `preferred`, et les offres encore vides. Il renvoie
un code de sortie non nul s'il trouve une erreur, pour pouvoir être branché sur un
contrôle automatique plus tard.

/**
 * LES RÉFÉRENTIELS : les valeurs fermées de `dataset/schema/job.schema.json`.
 *
 * Elles étaient dans `matchmycv.ts`, à côté des appels réseau. Elles en sont
 * sorties à la refonte du 2026-12-15, pour une raison qui n'est pas de
 * rangement : un test qui simule `matchmycv.ts` — ce que font les tests
 * d'écran, puisque ce module appelle le serveur — perdait du même coup ces
 * deux listes, alors qu'elles ne sont pas des appels mais des DONNÉES. Un
 * composant partagé qui les lit n'a aucune raison d'être affecté par la
 * simulation du réseau.
 *
 * `matchmycv.ts` les ré-exporte : les écrans qui les importaient de là
 * continuent de le faire, et il n'y a toujours qu'une seule définition.
 */

/**
 * Les quatre `offer_type` de `dataset/schema/job.schema.json`, dans l'ordre du
 * schéma. Recopiés comme `TypesOffre.java` les recopie, et un test Java compare
 * cette liste-là au schéma.
 *
 * §5.1 : le type ne change JAMAIS le score. Il décrit l'opportunité, il ne la
 * note pas — l'expérience demandée relève du module de conditions.
 *
 * La liste vit ici et non dans un écran : elle sert au formulaire de
 * publication ET au filtre du catalogue, et deux copies divergeraient.
 */
export const TYPES_OFFRE = [
  { valeur: 'internship', libelle: 'Stage' },
  { valeur: 'apprenticeship', libelle: 'Alternance' },
  { valeur: 'junior_job', libelle: 'Emploi débutant' },
  { valeur: 'job', libelle: 'Emploi' },
] as const

/**
 * Les douze domaines de `dataset/schema/job.schema.json`, dans l'ordre du
 * schéma. Recopiés comme `DomainesOffre.java` les recopie, et pour la même
 * raison : le domaine facultatif d'une offre collée (D-043) doit être choisi
 * dans une liste, pas saisi. Le serveur revalide et refuse en 400 ce qui n'en
 * fait pas partie — « fullstak » passerait sinon pour une mesure.
 */
export const DOMAINES = [
  { valeur: 'backend', libelle: 'Backend' },
  { valeur: 'frontend', libelle: 'Frontend' },
  { valeur: 'fullstack', libelle: 'Fullstack' },
  { valeur: 'data', libelle: 'Data' },
  { valeur: 'ia', libelle: 'Intelligence artificielle' },
  { valeur: 'cybersecurite', libelle: 'Cybersécurité' },
  { valeur: 'mobile', libelle: 'Mobile' },
  { valeur: 'devops', libelle: 'DevOps' },
  { valeur: 'genie-logiciel', libelle: 'Génie logiciel' },
  { valeur: 'reseaux', libelle: 'Réseaux' },
  { valeur: 'embarque', libelle: 'Embarqué' },
  { valeur: 'autre', libelle: 'Autre' },
] as const

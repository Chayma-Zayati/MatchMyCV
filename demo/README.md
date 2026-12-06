# CV de démonstration

Trois CV **synthétiques**, à déposer pendant la démonstration. Ce sont des
copies à l'octet près de `dataset/cvs/synthetic/`, renommées pour dire ce
qu'elles illustrent. Aucune donnée personnelle : ils ont été générés à partir de
fiches de profil, sans consulter aucune offre (§5.4).

| Fichier | Original | Ce qu'il montre |
|---|---|---|
| `CV-demo-fullstack.pdf` | `SYN-01` | le cas nominal : profil fullstack, deux projets, bon classement |
| `CV-demo-deux-colonnes.pdf` | `SYN-07` | une mise en page **sur deux colonnes**, le cas qui a révélé trois défauts d'extraction (D-028) |
| `CV-demo-hors-domaine.pdf` | `SYN-10` | un profil **hors domaine** (gestion), **sans section Projets** : `S_projects = 0` et des scores bas, honnêtement |

## Pourquoi un dépôt manuel plutôt qu'un bouton « CV d'exemple »

Décidé le 2026-12-06 : un bouton préchargé convaincrait moins qu'un vrai dépôt
de fichier devant le jury, et il ajouterait un chemin de code à maintenir. Le
bouton reste une option si tout le reste est fini.

## Pourquoi `SYN-10` est dans la liste

Il ne flatte pas le moteur, et c'est l'intérêt. Un système de matching qui
donne un bon score à un profil de gestion sur une offre de développement est un
système qui ne mesure rien. Le montrer est un argument, pas un aveu.

**À ne pas dire pendant la démonstration** : que ces CV sont réels. Ils sont
synthétiques, le rapport le déclare, et le présenter autrement serait une
falsification de données (§5.2).

## Ce que ces fichiers ne sont pas

Ce ne sont **pas** les CV de test. Ceux-là sont les `CVT-*`, utilisés une seule
fois après le gel (§5.3), et ils ne servent pas à la démonstration.

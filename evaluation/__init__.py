"""Scripts et modules d'évaluation (sections 20 à 24).

Rien ici ne recopie une formule du moteur : `matching_engine` est importé
(section 15). Les deux seules exceptions apparentes sont les baselines, et elles
n'en sont pas : B1 est une méthode de comparaison qui ne doit RIEN emprunter au
moteur (pas de dictionnaire, section 20), et B2 importe l'encodeur du moteur
précisément pour ne pas recalculer un cosinus.
"""

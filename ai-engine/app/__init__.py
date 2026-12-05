"""Enveloppe HTTP du moteur gelé (section 15).

Ce paquet ne calcule RIEN. Il traduit du JSON vers les objets du moteur et
retour. Toute formule vit dans `matching_engine`, qui est figé au tag
`eval-test-v2` (D-039) : si un comportement du moteur gêne l'intégration, on
adapte l'enveloppe ou on l'écrit en limite, jamais le moteur.
"""

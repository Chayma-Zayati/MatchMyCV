"""matching_engine — le cœur du projet MatchMyCV.

Ce package est la SEULE implémentation des formules de score (section 15). FastAPI
l'appelle, les scripts d'évaluation l'importent. Rien n'est jamais recopié dans
`evaluation/` : une formule dupliquée finit toujours par diverger de l'autre.

Ordre de lecture des modules :
  split       garde-fou développement / test — tout accès à un CV passe par lui
  config      lecture de config/matching.yaml, ou de frozen.yaml après le gel
  text        PDF vers texte, normalisation NFKC
  sections    découpage en sections (compétences, projets, formation, expérience)
  skills      dictionnaire, correspondance la plus longue, frontières strictes
  evidence    preuves rattachées à chaque compétence trouvée
"""

__all__ = ["split", "config", "environnement", "text", "sections", "skills", "embeddings", "scoring"]

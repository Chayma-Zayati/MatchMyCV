# MatchMyCV — commandes réelles seulement (section 25 : « le Makefile ne
# contient que des commandes qui existent réellement »).
#
# Windows : ces cibles s'utilisent avec `make` depuis Git Bash, ou en recopiant
# la commande. Le lanceur `py` est celui de Windows ; sous Linux, remplacer par
# `python3`.
#
# AVERTISSEMENT HONNÊTE : `make` n'est PAS installé sur la machine de
# développement (2026-12-03). Chaque COMMANDE ci-dessous a été exécutée
# directement et fonctionne, mais les cibles elles-mêmes n'ont pas pu être
# essayées — une faute de frappe dans une cible ne se verrait donc pas encore.
# À vérifier dans le conteneur Docker, où `make` sera disponible, pendant la
# semaine du 13 décembre.

PY ?= py

.PHONY: help test coverage calibration tune-tau inspect-semantic tune-weights evaluate evaluate-test

help:
	@echo "test              lance les 441 tests du moteur et de l'evaluation"
	@echo "coverage          idem, avec le taux de couverture de matching_engine"
	@echo "calibration       section 11 etape 1 : les quatre bornes (developpement)"
	@echo "tune-tau          section 11 etape 2 : balayage de tau"
	@echo "inspect-semantic  section 11 etape 3 : rapprochements SEMANTIC a inspecter"
	@echo "tune-weights      section 11 etape 4 : jeux de poids A, B, C"
	@echo "evaluate          evaluation complete sur le DEVELOPPEMENT (repetition)"
	@echo "evaluate-test     EXECUTION UNIQUE sur le test — exige RAISON=..."

test:
	cd ai-engine && $(PY) -m pytest tests/ -q

coverage:
	cd ai-engine && $(PY) -m pytest tests/ -q --cov=matching_engine --cov-report=term-missing

calibration:
	$(PY) evaluation/scripts/compute_calibration.py

tune-tau:
	$(PY) evaluation/scripts/tune_threshold.py

# TAU vaut par defaut le seuil retenu a l'etape 2 avant correction (D-031).
TAU ?= 0.55
inspect-semantic:
	$(PY) evaluation/scripts/inspect_semantic.py --tau $(TAU)

tune-weights:
	$(PY) evaluation/scripts/tune_weights.py

evaluate:
	$(PY) -m evaluation.run --split dev

# L'execution sur le test est UNIQUE (section 24) et journalisee : la raison est
# obligatoire, et le Makefile refuse de la fabriquer a votre place.
evaluate-test:
	@test -n "$(RAISON)" || (echo "RAISON=... est obligatoire : l'acces aux CV de test est journalise (section 24)." && exit 1)
	$(PY) -m evaluation.run --split test --raison "$(RAISON)"

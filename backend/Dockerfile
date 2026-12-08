# =============================================================================
# Spring Boot — l'API REST et le seul propriétaire des données (§15)
# =============================================================================
# Le contexte de construction est la RACINE du dépôt, pas `backend/`. Ce n'est
# pas un détail : l'application lit trois choses qui vivent en dehors de
# `backend/` et qui doivent entrer dans l'image —
#
#   - `database/migrations/`   Flyway les applique au démarrage (§16) ;
#   - `database/seeds/jobs/`   le catalogue de démonstration (JOB-101+) ;
#   - `config/frozen.yaml`     τ, les quatre poids et la révision du modèle,
#                              lus au démarrage et rendus par GET /api/config.
#
# Si `frozen.yaml` manque, l'application REFUSE DE DÉMARRER (§17.2) : c'est
# voulu, et c'est la même règle que pour FastAPI. Un démarrage qui échoue vaut
# mieux qu'une interface qui affiche des poids que le moteur n'applique pas.
# =============================================================================

# --- étape de construction ---------------------------------------------------
# Maven dans l'image, et non le `mvnw` de l'hôte : la machine de développement
# porte un Java 25, alors que le projet cible Java 21 (§15). Construire ici,
# c'est aussi contourner le faux positif Kaspersky qui supprime des fichiers de
# classe dans le dépôt (voir docs/architecture/plan-backend.md).
FROM maven:3.9-eclipse-temurin-21 AS build

WORKDIR /build

# Les dépendances d'abord, pour que leur couche soit réutilisée tant que le
# `pom.xml` ne change pas. Une construction qui retélécharge Spring Boot à
# chaque modification de source serait inutilisable.
COPY backend/pom.xml ./pom.xml
RUN mvn -B -q dependency:go-offline

COPY backend/src ./src

# `-DskipTests` : la suite Java exige PostgreSQL **et** le moteur gelé derrière
# FastAPI (les tests d'identité de parcours), donc elle ne peut pas tourner
# pendant une construction d'image. Elle se lance par
# `py -3 backend/scripts/tests_java.py`, qui monte ce qu'il faut.
RUN mvn -B -q clean package -DskipTests

# --- image d'exécution -------------------------------------------------------
FROM eclipse-temurin:21-jre

# Pas de compte `root` pour exécuter l'application : §27 veut les CV stockés
# hors du dossier servi, et un service qui n'a pas besoin de privilèges n'en
# prend pas.
RUN useradd --system --create-home --uid 10001 matchmycv

WORKDIR /app

COPY --from=build /build/target/matchmycv-0.0.1-SNAPSHOT.jar /app/application.jar

# Les données hors de `backend/`, nommées une par une : copier `database/` en
# entier ferait aussi entrer `database/schema/`, dont l'image n'a pas besoin.
COPY database/migrations /app/database/migrations
COPY database/seeds/jobs /app/database/seeds/jobs
COPY config/frozen.yaml /app/config/frozen.yaml

# Les PDF téléversés vont dans un volume monté ici, JAMAIS dans l'image ni dans
# le dépôt (§27). Le dossier est créé maintenant pour qu'il appartienne au bon
# utilisateur même si le volume est vide au premier démarrage.
RUN mkdir -p /var/lib/matchmycv/cvs && chown -R matchmycv:matchmycv /var/lib/matchmycv /app

USER matchmycv

# Chemins absolus, parce que les valeurs par défaut de `application.yml` sont
# relatives au dossier de travail du développement (`backend/`).
ENV MATCHMYCV_MIGRATIONS=/app/database/migrations \
    MATCHMYCV_SEEDS=/app/database/seeds/jobs \
    MATCHMYCV_FROZEN_CONFIG=/app/config/frozen.yaml \
    MATCHMYCV_CV_STORAGE=/var/lib/matchmycv/cvs

EXPOSE 8080

ENTRYPOINT ["java", "-jar", "/app/application.jar"]

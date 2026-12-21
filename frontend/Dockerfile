# =============================================================================
# React — l'interface, servie en statique (§15 : « affichage uniquement »)
# =============================================================================
# Le contexte de construction est `frontend/`, contrairement aux deux autres
# services : cette image ne lit rien hors de ce dossier. Elle ne contient ni
# donnée, ni configuration du moteur — τ et les quatre poids sont lus à
# l'exécution par `GET /api/config`, et jamais écrits dans ce code (D-044).
# =============================================================================

# --- étape de construction ---------------------------------------------------
FROM node:22-alpine AS build

WORKDIR /build

# `npm ci` et non `npm install` : il installe exactement `package-lock.json`,
# que §25 range parmi les fichiers de versions figées. `npm install` pourrait
# résoudre autrement et rendre l'image non reproductible.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# `npm run build` lance la vérification TypeScript puis Vite. La vérification
# est voulue ici : une image qui se construit alors que les types ne tiennent
# plus servirait une interface dont on ne sait rien.
RUN npm run build

# --- image d'exécution -------------------------------------------------------
FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /build/dist /usr/share/nginx/html

EXPOSE 80

# `127.0.0.1` ET NON `localhost`, et c'est un défaut réel corrigé le 2026-12-21.
# Dans ce conteneur, `localhost` se résout d'abord en IPv6 (`[::1]`), alors que
# nginx n'écoute que sur `0.0.0.0:80` : le contrôle échouait donc toujours
# (« can't connect to remote host: Connection refused ») et le service restait
# « unhealthy » EN PERMANENCE, alors qu'il répondait parfaitement — les neuf
# routes rendent 200 depuis l'hôte. Rien ne dépendant de la santé de `frontend`,
# le défaut n'empêchait rien ; il affichait seulement « unhealthy » dans
# `docker compose ps`, c'est-à-dire exactement ce qu'on ne veut pas lire le matin
# de la soutenance. L'alternative — faire écouter nginx en IPv6 — répondrait à
# une autre question que celle posée : le contrôle demande si le serveur répond.
HEALTHCHECK --interval=10s --timeout=5s --retries=5 \
    CMD wget --quiet --spider http://127.0.0.1/ || exit 1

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

HEALTHCHECK --interval=10s --timeout=5s --retries=5 \
    CMD wget --quiet --spider http://localhost/ || exit 1

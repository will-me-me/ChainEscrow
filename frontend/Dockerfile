# ==========================================
# BASE
# ==========================================
FROM node:22-slim AS base

WORKDIR /app


# ==========================================
# DEVELOPMENT
# ==========================================
FROM base AS development

COPY package*.json ./

RUN npm ci

COPY . .

EXPOSE 3000

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]


# ==========================================
# BUILD
# ==========================================
FROM base AS build

COPY package*.json ./

RUN npm ci

COPY . .

RUN npm run build


# ==========================================
# PRODUCTION
# ==========================================
FROM base AS production

ENV NODE_ENV=production
ENV NITRO_HOST=0.0.0.0
ENV NITRO_PORT=3000

COPY --from=build /app/.output ./.output

EXPOSE 3000

CMD ["node", ".output/server/index.mjs"]
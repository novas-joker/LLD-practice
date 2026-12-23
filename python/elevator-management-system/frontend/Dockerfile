FROM node:24-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .
RUN npm run build

FROM gcr.io/distroless/nodejs24-debian12:nonroot

WORKDIR /app

COPY --from=build --chown=65532:65532 /app/dist ./dist
COPY --chown=65532:65532 server.mjs ./server.mjs

ENV PORT=3000
ENV BACKEND_URL=http://backend:8000

EXPOSE 3000

CMD ["/app/server.mjs"]

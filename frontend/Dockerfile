FROM node:24-alpine@sha256:0b019592717d952c939500c73f855a8441f7b6d0b9ad4b4cdcaf086c7de477c4 AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY tsconfig*.json vite.config.ts index.html ./
COPY src/ ./src/
RUN VITE_PUBLIC_DEMO_ONLY=true npm run build
RUN if grep -rqE "/api/v1/|Owner sign-in|Bearer |GITPILOT_OWNER_TOKEN|worker_pid|task_id" dist/assets; then exit 1; fi

FROM nginx:alpine-slim@sha256:16e1ee2677b0d3bd86f318c5d92e53e77fd84ee60a51313f712b805367059865
COPY nginx.conf /etc/nginx/nginx.conf
COPY --from=build /app/dist/ /srv/gitpilot/
USER nginx
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1
ENTRYPOINT ["nginx", "-g", "daemon off;"]

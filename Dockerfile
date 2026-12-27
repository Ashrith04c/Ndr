FROM node:24-bookworm-slim AS build
WORKDIR /app
COPY package*.json tsconfig.json ./
RUN npm ci --ignore-scripts
COPY ui ui
COPY public-demo public-demo
RUN npm run build

FROM python:3.13-slim-bookworm
WORKDIR /app
COPY --from=build /usr/local/bin/node /usr/local/bin/node
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=build /app/public-demo public-demo
COPY --from=build /app/ui ui
COPY rescue rescue
COPY launch.py local.js startup.js package.json render-demo.mjs ./
COPY data/ndr_events.jsonl data/sample_conversations.jsonl data/verified-pin.json ./data/
ENV DESK_HOST=0.0.0.0 DEMO_DB=/state/reference.sqlite PYTHONUNBUFFERED=1
EXPOSE 3182
# Keep the local desk private. Render serves only the visitor-scoped demo.
CMD if [ -n "$RENDER_EXTERNAL_URL" ]; then DEMO_DB=/tmp/redeliver-demo.sqlite exec node render-demo.mjs; else exec python launch.py; fi

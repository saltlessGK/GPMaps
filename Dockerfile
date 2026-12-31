# Step 1: build the website
FROM node:24-slim AS website
WORKDIR /site
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Step 2: run the API, which also serves the website
FROM python:3.13-slim
WORKDIR /srv/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=website /site/dist /srv/frontend/dist
ENV SERVE_FRONTEND=true PYTHONUNBUFFERED=1

# Loading the data again is safe: rows are updated, not duplicated.
CMD ["sh", "-c", "python -m app.import_seed && python -m app.import_news && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
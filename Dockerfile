# Multi-stage Dockerfile for Frontend + Backend
# Stage 1: Build Frontend
FROM node:18-alpine AS frontend-builder

WORKDIR /app/frontend

# Copy package files
COPY frontend/package*.json ./

# Install dependencies
RUN npm ci

# Copy frontend source
COPY frontend/ ./

# Build frontend for production
RUN npm run build

# Stage 2: Backend + Frontend Runtime
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for Python packages that may need them
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmagic1 \
    file \
    && rm -rf /var/lib/apt/lists/*

# Leverage cache: copy requirements first, then install
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy backend code
COPY backend/ /app/backend/

# Copy built frontend from builder stage
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

# Runtime env (storage path)
ENV STORAGE_ROOT=/data \
    ALLOWLIST_FILE=/app/backend/allowlist.txt \
    BLOCKLIST_FILE=/app/backend/blocklist.txt
RUN mkdir -p ${STORAGE_ROOT}

# Expose port for FastAPI (will serve both API and frontend)
EXPOSE 8000

# Run FastAPI app from /app with app-dir pointing to backend/
# The app will serve the built frontend static files
CMD ["uvicorn","orchestrator.main:app","--app-dir","backend","--host","0.0.0.0","--port","8000"]

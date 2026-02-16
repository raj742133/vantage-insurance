# 🚀 Deployment & Setup Guide - Vantage Insurance Platform

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Development Setup](#development-setup)
3. [Environment Configuration](#environment-configuration)
4. [Database Setup](#database-setup)
5. [Running the Application](#running-the-application)
6. [Production Deployment](#production-deployment)
7. [Docker Deployment](#docker-deployment)
8. [Monitoring & Debugging](#monitoring--debugging)
9. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements

**Minimum**:
- CPU: 4 cores
- RAM: 8 GB
- Disk: 20 GB free space
- OS: Windows 10/11, macOS 11+, Linux (Ubuntu 20.04+)

**Recommended**:
- CPU: 8+ cores (for ML training)
- RAM: 16 GB+
- Disk: 50 GB SSD
- GPU: Optional (for faster ML inference)

### Software Dependencies

```bash
# Required
- Node.js: >= 18.0.0
- npm: >= 9.0.0
- Python: >= 3.11.0
- pip: >= 23.0.0

# Optional (for production)
- Docker: >= 24.0.0
- Docker Compose: >= 2.20.0
- PostgreSQL: >= 15.0 (SQLite for dev)
- Nginx: >= 1.24.0 (reverse proxy)
```

**Verification Commands**:
```bash
# Check versions
node --version    # Expected: v18.x.x or higher
npm --version     # Expected: 9.x.x or higher
python --version  # Expected: 3.11.x or higher
pip --version     # Expected: 23.x.x or higher
```

---

## Development Setup

### 1. Clone Repository

```bash
# Clone the project
git clone https://github.com/your-org/vantage-insurance.git
cd vantage-insurance

# Or if already have the folder
cd "d:\Latest-vantage 16 feb 3-20 am\vantage (4)"
```

### 2. Backend Setup (Main Server)

```bash
# Navigate to server directory
cd server

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Verify installation
pip list | grep fastapi
pip list | grep sqlalchemy
```

**Expected Output**:
```
fastapi                  0.115.12
sqlalchemy               2.0.36
...
```

### 3. Fraud Detection Service Setup

```bash
# Navigate to fraud system directory
cd ../fraud_system

# Create separate virtual environment
python -m venv venv_fraud

# Activate
# Windows:
venv_fraud\Scripts\activate
# macOS/Linux:
source venv_fraud/bin/activate

# Install dependencies
pip install -r requirements.txt

# Verify XGBoost installation
python -c "import xgboost; print(xgboost.__version__)"
# Expected: 2.0.x or higher
```

### 4. Frontend Setup

```bash
# Navigate to root directory
cd ..

# Install Node.js dependencies
npm install

# Verify installation
npm list react
npm list typescript
```

**Expected Output**:
```
vantage@0.0.0
├── react@19.2.4
└── typescript@5.8.2
```

---

## Environment Configuration

### 1. Backend Environment (.env)

Create `.env` file in `server/` directory:

```bash
# server/.env

# Application
APP_NAME=Vantage Insurance Platform
APP_VERSION=1.0.0
ENVIRONMENT=development
DEBUG=True

# Server
HOST=0.0.0.0
PORT=8000

# Database
DATABASE_URL=sqlite+aiosqlite:///./vantage.db
# For PostgreSQL (production):
# DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/vantage

# Security
SECRET_KEY=your-super-secret-key-change-this-in-production-min-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_HOURS=24

# CORS (allowed origins)
CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]

# OpenRouter API (LLM)
OPENROUTER_API_KEY=sk-or-v1-your-openrouter-api-key-here
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1

# LangSmith (Observability)
LANGSMITH_API_KEY=ls__your-langsmith-api-key-here
LANGSMITH_PROJECT=vantage-insurance
LANGSMITH_TRACING=true

# ChromaDB
CHROMA_HOST=localhost
CHROMA_PORT=8002
CHROMA_PERSIST_DIR=./vector_data

# Fraud Detection Service
FRAUD_SERVICE_URL=http://localhost:8001
FRAUD_SERVICE_TIMEOUT=10

# Email (optional)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAIL_FROM=noreply@vantage.com
```

**Generate SECRET_KEY**:
```python
import secrets
print(secrets.token_urlsafe(32))
# Copy the output to SECRET_KEY
```

### 2. Fraud Service Environment

Create `.env` file in `fraud_system/` directory:

```bash
# fraud_system/.env

# Service Configuration
SERVICE_NAME=Fraud Detection Service
PORT=8001

# Model Paths
XGB_MODEL_PATH=./models/xgb_fraud_model.json
TFIDF_VECTORIZER_PATH=./models/tfidf_vectorizer.pkl

# ML Parameters
TABULAR_WEIGHT=0.45
DOCUMENT_WEIGHT=0.35
RULES_WEIGHT=0.20

# Thresholds
HIGH_RISK_THRESHOLD=60
MEDIUM_RISK_THRESHOLD=40

# OCR
TESSERACT_CMD=C:/Program Files/Tesseract-OCR/tesseract.exe
# For Linux: /usr/bin/tesseract
# For macOS: /usr/local/bin/tesseract
```

### 3. Frontend Environment

Create `.env` file in root directory:

```bash
# .env (root)

# API Endpoints
VITE_API_URL=http://localhost:8000
VITE_FRAUD_API_URL=http://localhost:8001

# Feature Flags
VITE_ENABLE_COPILOT=true
VITE_ENABLE_FRAUD_DETECTION=true
VITE_ENABLE_NOTIFICATIONS=true

# App Configuration
VITE_APP_NAME=Vantage Insurance
VITE_APP_VERSION=1.0.0
```

---

## Database Setup

### Development (SQLite)

```bash
# Navigate to server directory
cd server

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Run database migrations (Alembic)
alembic upgrade head

# Seed initial data
python seed_admin.py      # Create admin user
python seed_users.py      # Create test users
python upload_base_policies.py  # Upload policy documents

# Verify database
python verify_db.py
```

**Expected Output**:
```
✓ Database connection successful
✓ Tables created: users, policies, claims, documents, fraud_alerts, notifications
✓ Admin user created: admin@vantage.com (password: admin123)
✓ Test users created: 5 users
✓ Base policies uploaded: 12 policies
```

### Production (PostgreSQL)

```bash
# Install PostgreSQL
# Ubuntu:
sudo apt install postgresql postgresql-contrib

# macOS:
brew install postgresql

# Start PostgreSQL service
# Ubuntu:
sudo systemctl start postgresql
# macOS:
brew services start postgresql

# Create database
sudo -u postgres psql
CREATE DATABASE vantage;
CREATE USER vantage_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE vantage TO vantage_user;
\q

# Update DATABASE_URL in .env
DATABASE_URL=postgresql+asyncpg://vantage_user:secure_password@localhost:5432/vantage

# Run migrations
alembic upgrade head
```

---

## Running the Application

### Method 1: Manual Start (Development)

**Terminal 1 - Main Backend**:
```bash
cd server
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux
python main.py
```

Expected output:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

**Terminal 2 - Fraud Detection Service**:
```bash
cd fraud_system
venv_fraud\Scripts\activate  # Windows
uvicorn api.main:app --host 0.0.0.0 --port 8001 --reload
```

Expected output:
```
INFO:     Started server process [23456]
INFO:     Waiting for application startup.
✓ XGBoost model loaded successfully
✓ TF-IDF vectorizer loaded successfully
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8001
```

**Terminal 3 - Frontend**:
```bash
npm run dev
```

Expected output:
```
  VITE v6.2.0  ready in 2345 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
  ➜  press h + enter to show help
```

**Access the Application**:
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Fraud Service: http://localhost:8001
- Fraud API Docs: http://localhost:8001/docs

### Method 2: Quick Start Scripts (Windows)

**Start All Services**:
```bash
# From root directory
start_app.bat
```

This script runs:
1. Backend server (port 8000)
2. Fraud detection service (port 8001)
3. Frontend dev server (port 5173)

**Stop All Services**:
```bash
stop_app.bat
```

**Restart Backend Only**:
```bash
restart_backend.bat
```

### Method 3: Quick Start Scripts (macOS/Linux)

Create shell scripts:

**start_app.sh**:
```bash
#!/bin/bash

# Start backend
cd server
source venv/bin/activate
python main.py &
BACKEND_PID=$!
cd ..

# Start fraud service
cd fraud_system
source venv_fraud/bin/activate
uvicorn api.main:app --port 8001 &
FRAUD_PID=$!
cd ..

# Start frontend
npm run dev &
FRONTEND_PID=$!

# Save PIDs
echo $BACKEND_PID > .backend.pid
echo $FRAUD_PID > .fraud.pid
echo $FRONTEND_PID > .frontend.pid

echo "All services started!"
echo "Backend: http://localhost:8000"
echo "Fraud Service: http://localhost:8001"
echo "Frontend: http://localhost:5173"
```

**stop_app.sh**:
```bash
#!/bin/bash

# Read and kill PIDs
if [ -f .backend.pid ]; then
    kill $(cat .backend.pid)
    rm .backend.pid
fi

if [ -f .fraud.pid ]; then
    kill $(cat .fraud.pid)
    rm .fraud.pid
fi

if [ -f .frontend.pid ]; then
    kill $(cat .frontend.pid)
    rm .frontend.pid
fi

echo "All services stopped!"
```

**Make executable**:
```bash
chmod +x start_app.sh stop_app.sh
```

---

## Production Deployment

### Build for Production

**1. Build Frontend**:
```bash
# From root directory
npm run build
```

Output: `dist/` folder with optimized static files

**2. Configure Backend for Production**:

Update `server/.env`:
```bash
ENVIRONMENT=production
DEBUG=False
DATABASE_URL=postgresql+asyncpg://user:password@db.example.com:5432/vantage
SECRET_KEY=<strong-random-key-64-chars>
CORS_ORIGINS=["https://vantage.example.com"]
```

**3. Install Production Server (Gunicorn)**:
```bash
pip install gunicorn uvicorn[standard]
```

**4. Run with Gunicorn**:
```bash
cd server
gunicorn main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --access-logfile logs/access.log \
  --error-logfile logs/error.log
```

### Nginx Configuration

**nginx.conf**:
```nginx
# Frontend (static files)
server {
    listen 80;
    server_name vantage.example.com;
    
    root /var/www/vantage/dist;
    index index.html;
    
    # Frontend routes
    location / {
        try_files $uri $uri/ /index.html;
    }
    
    # Static assets
    location /assets {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}

# Backend API
server {
    listen 80;
    server_name api.vantage.example.com;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket support (if needed)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}

# Fraud Detection Service (internal only)
server {
    listen 80;
    server_name fraud.internal.vantage.com;
    
    # Restrict access
    allow 10.0.0.0/8;
    deny all;
    
    location / {
        proxy_pass http://localhost:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

**Enable SSL (Let's Encrypt)**:
```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d vantage.example.com -d api.vantage.example.com

# Auto-renewal
sudo systemctl enable certbot.timer
```

---

## Docker Deployment

### Dockerfile - Backend

**server/Dockerfile**:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### Dockerfile - Fraud Service

**fraud_system/Dockerfile**:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8001

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8001"]
```

### Dockerfile - Frontend

**Dockerfile**:
```dockerfile
FROM node:18-alpine AS builder

WORKDIR /app

COPY package*.json .
RUN npm ci

COPY . .
RUN npm run build

# Production stage
FROM nginx:alpine

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

### Docker Compose

**docker-compose.yml**:
```yaml
version: '3.8'

services:
  # PostgreSQL Database
  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: vantage
      POSTGRES_USER: vantage_user
      POSTGRES_PASSWORD: secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U vantage_user"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Main Backend
  backend:
    build:
      context: ./server
      dockerfile: Dockerfile
    environment:
      DATABASE_URL: postgresql+asyncpg://vantage_user:secure_password@db:5432/vantage
      SECRET_KEY: ${SECRET_KEY}
      OPENROUTER_API_KEY: ${OPENROUTER_API_KEY}
      LANGSMITH_API_KEY: ${LANGSMITH_API_KEY}
      FRAUD_SERVICE_URL: http://fraud:8001
    depends_on:
      db:
        condition: service_healthy
    ports:
      - "8000:8000"
    volumes:
      - ./server/logs:/app/logs
      - ./server/vector_data:/app/vector_data

  # Fraud Detection Service
  fraud:
    build:
      context: ./fraud_system
      dockerfile: Dockerfile
    ports:
      - "8001:8001"
    volumes:
      - ./fraud_system/models:/app/models

  # Frontend
  frontend:
    build:
      context: .
      dockerfile: Dockerfile
    environment:
      VITE_API_URL: http://backend:8000
      VITE_FRAUD_API_URL: http://fraud:8001
    ports:
      - "80:80"
    depends_on:
      - backend

volumes:
  postgres_data:
```

**Start with Docker Compose**:
```bash
# Build and start all services
docker-compose up -d --build

# View logs
docker-compose logs -f

# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

---

## Monitoring & Debugging

### Health Checks

**Backend Health**:
```bash
curl http://localhost:8000/health
# Expected: {"status": "healthy", "version": "1.0.0"}
```

**Fraud Service Health**:
```bash
curl http://localhost:8001/health
# Expected: {"status": "healthy", "model_loaded": true}
```

### Application Logs

**Backend Logs**:
```bash
cd server
tail -f logs/access.log   # Access logs
tail -f logs/error.log    # Error logs
```

**Python Logging Configuration** (server/main.py):
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
```

### Performance Monitoring

**1. LangSmith (LLM Tracing)**:
- Dashboard: https://smith.langchain.com/
- View RAG retrieval and LLM calls
- Trace latency and token usage

**2. Application Metrics** (add to backend):
```python
from prometheus_client import Counter, Histogram

# Metrics
api_requests = Counter('api_requests_total', 'Total API requests', ['method', 'endpoint'])
api_latency = Histogram('api_latency_seconds', 'API latency')

# Use in routes
@router.get("/claims")
async def get_claims():
    api_requests.labels(method='GET', endpoint='/claims').inc()
    with api_latency.time():
        # Handle request
        pass
```

**3. Database Monitoring**:
```python
# Log slow queries
from sqlalchemy import event
from sqlalchemy.engine import Engine
import time

@event.listens_for(Engine, "before_cursor_execute")
def receive_before_cursor_execute(conn, cursor, statement, params, context, executemany):
    conn.info.setdefault('query_start_time', []).append(time.time())

@event.listens_for(Engine, "after_cursor_execute")
def receive_after_cursor_execute(conn, cursor, statement, params, context, executemany):
    total = time.time() - conn.info['query_start_time'].pop()
    if total > 1.0:  # Log queries > 1 second
        logger.warning(f"Slow query ({total:.2f}s): {statement}")
```

---

## Troubleshooting

### Common Issues

#### 1. Port Already in Use

**Problem**:
```
Error: Address already in use: 8000
```

**Solution**:
```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# macOS/Linux
lsof -i :8000
kill -9 <PID>
```

#### 2. Module Not Found

**Problem**:
```
ModuleNotFoundError: No module named 'fastapi'
```

**Solution**:
```bash
# Ensure virtual environment is activated
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

#### 3. Database Connection Failed

**Problem**:
```
sqlalchemy.exc.OperationalError: (sqlite3.OperationalError) unable to open database file
```

**Solution**:
```bash
# Create database directory
mkdir -p server/
cd server

# Run migrations
alembic upgrade head
```

#### 4. CORS Errors in Frontend

**Problem**:
```
Access to fetch at 'http://localhost:8000/api/...' has been blocked by CORS policy
```

**Solution**:
Check `server/.env`:
```bash
CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]
```

#### 5. XGBoost Model Not Found

**Problem**:
```
FileNotFoundError: Model file not found: ./models/xgb_fraud_model.json
```

**Solution**:
```bash
cd fraud_system/training

# Train model
python train_xgb_model.py

# Verify model file exists
ls ../models/xgb_fraud_model.json
```

#### 6. OpenRouter API Errors

**Problem**:
```
openai.error.AuthenticationError: Invalid API key
```

**Solution**:
1. Get API key from https://openrouter.ai/keys
2. Update `server/.env`:
   ```bash
   OPENROUTER_API_KEY=sk-or-v1-your-actual-key-here
   ```

#### 7. ChromaDB Connection Issues

**Problem**:
```
ConnectionError: Could not connect to ChromaDB
```

**Solution**:
```python
# server/services/rag_service.py
# Use persistent storage instead of HTTP client

import chromadb
from chromadb.config import Settings

chroma_client = chromadb.Client(Settings(
    persist_directory="./vector_data",
    anonymized_telemetry=False
))
```

---

## Quick Commands Cheat Sheet

```bash
# Development
npm run dev              # Start frontend dev server
python main.py           # Start backend
uvicorn api.main:app --reload --port 8001  # Start fraud service

# Build
npm run build            # Build frontend for production
pip freeze > requirements.txt  # Update Python dependencies

# Database
alembic revision --autogenerate -m "message"  # Create migration
alembic upgrade head     # Apply migrations
alembic downgrade -1     # Rollback one migration

# Docker
docker-compose up -d     # Start all services
docker-compose logs -f   # View logs
docker-compose restart backend  # Restart service
docker-compose down      # Stop all services

# Debugging
python -m pdb main.py    # Python debugger
npm run dev -- --debug   # Vite debug mode
tail -f logs/error.log   # View error logs
```

---

## Next Steps

1. ✅ Environment configured
2. ✅ Database initialized
3. ✅ Application running locally
4. 📖 Read [API Documentation](./BACKEND_API_DOCUMENTATION.md)
5. 📖 Understand [Workflows](./COMPLETE_WORKFLOW.md)
6. 🔧 Start developing features!

---

**Deployment Guide Version**: 1.0  
**Last Updated**: February 16, 2026  
**Status**: ✅ Complete

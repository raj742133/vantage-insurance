# 🛠️ Technology Stack - Vantage Insurance Platform

## Table of Contents
1. [Stack Overview](#stack-overview)
2. [Frontend Technologies](#frontend-technologies)
3. [Backend Technologies](#backend-technologies)
4. [AI/ML Technologies](#aiml-technologies)
5. [Database & Storage](#database--storage)
6. [Development Tools](#development-tools)
7. [External Services & APIs](#external-services--apis)
8. [Version Matrix](#version-matrix)

---

## Stack Overview

### Technology Distribution

```
┌──────────────────────────────────────────────────────┐
│              PRESENTATION LAYER                       │
│  React 19 + TypeScript + Tailwind CSS                │
│  Vite (Build) | Three.js (3D) | Recharts (Charts)   │
└──────────────────────────────────────────────────────┘
                        ↓ REST API
┌──────────────────────────────────────────────────────┐
│                APPLICATION LAYER                      │
│  FastAPI (Python) + Async SQLAlchemy                 │
│  JWT Auth | CORS | Pydantic Validation              │
└──────────────────────────────────────────────────────┘
                        ↓
┌──────────────────────────────────────────────────────┐
│                 BUSINESS LOGIC                        │
│  AI Services | RAG | ML Models | Document Processing│
└──────────────────────────────────────────────────────┘
                        ↓
┌──────────────────────────────────────────────────────┐
│                   DATA LAYER                          │
│  SQLite (Dev) | ChromaDB (Vectors) | File Storage   │
└──────────────────────────────────────────────────────┘
```

---

## Frontend Technologies

### Core Framework

| Technology | Version | Purpose | Why Chosen |
|------------|---------|---------|------------|
| **React** | 19.2.4 | UI Framework | Latest features, concurrent rendering |
| **TypeScript** | 5.8.2 | Type Safety | Compile-time error detection |
| **Vite** | 6.2.0 | Build Tool | Lightning-fast HMR, optimized builds |

### UI Libraries & Components

| Library | Version | Purpose |
|---------|---------|---------|
| **Tailwind CSS** | Latest | Utility-first CSS framework |
| **tailwind-merge** | 3.4.0 | Merge Tailwind classes safely |
| **clsx** | 2.1.1 | Conditional className builder |
| **Framer Motion** | 12.33.0 | Animation library |
| **Lucide React** | 0.563.0 | Icon library (1000+ icons) |

### Visualization

| Library | Version | Purpose |
|---------|---------|---------|
| **Recharts** | 3.7.0 | Chart/graph library |
| **Three.js** | 0.182.0 | 3D graphics engine |
| **@react-three/fiber** | 9.5.0 | React renderer for Three.js |
| **@react-three/drei** | 10.7.7 | Three.js helpers |

### Authentication & Utilities

| Library | Version | Purpose |
|---------|---------|---------|
| **@react-oauth/google** | 0.13.4 | Google OAuth integration |
| **qrcode.react** | 4.2.0 | QR code generation (2FA) |
| **axios** | 1.13.5 | HTTP client |

### Frontend File Structure

```typescript
// Type Definitions (types.ts)
export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  avatar?: string;
}

export interface Claim {
  id: string;
  policy_number: string;
  amount: number;
  status: ClaimStatus;
  risk_score: number;
  risk_level: RiskLevel;
  ai_analysis?: AIAnalysisResponse;
}

export enum UserRole {
  ADMIN = "Admin",
  USER = "User"
}
```

---

## Backend Technologies

### Core Framework

| Technology | Version | Purpose | Key Features |
|------------|---------|---------|--------------|
| **FastAPI** | 0.109.0+ | Web Framework | Auto OpenAPI docs, async, Pydantic |
| **Uvicorn** | 0.27.0+ | ASGI Server | Production-grade, supports WebSockets |
| **Python** | 3.10+ | Language | Type hints, async/await |

### Web Framework Stack

```python
# FastAPI Application Structure
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

app = FastAPI(
    title="Vantage Insurance API",
    version="1.0.0",
    docs_url="/docs",        # Swagger UI
    redoc_url="/redoc"       # ReDoc
)

# Middleware
app.add_middleware(CORSMiddleware, ...)

# Routers (Modular)
app.include_router(auth_router, prefix="/auth")
app.include_router(claims_router, prefix="/claims")
app.include_router(ai_router, prefix="/ai")
```

### Database & ORM

| Technology | Version | Purpose |
|------------|---------|---------|
| **SQLAlchemy** | 2.0.0+ | ORM | Async support, relationship handling |
| **aiosqlite** | 0.19.0+ | SQLite Driver | Async SQLite connection |
| **Alembic** | Latest | Migrations | Database schema versioning |

#### SQLAlchemy Example

```python
from sqlalchemy import Column, String, Integer, Decimal
from sqlalchemy.orm import relationship
from database import Base

class Claim(Base):
    __tablename__ = "claims"
    
    id = Column(String, primary_key=True)
    policy_number = Column(String, ForeignKey("policies.policy_number"))
    amount = Column(Decimal(10, 2), nullable=False)
    risk_score = Column(Decimal(5, 2), default=0)
    
    # Async query example:
    # result = await db.execute(select(Claim).where(Claim.id == claim_id))
    # claim = result.scalar_one_or_none()
```

### Authentication & Security

| Technology | Version | Purpose |
|------------|---------|---------|
| **python-jose** | 3.3.0+ | JWT Tokens | Token creation/validation |
| **passlib** | 1.7.4+ | Password Hashing | bcrypt integration |
| **bcrypt** | 4.0.1+ | Hashing Algorithm | Secure password storage |
| **email-validator** | 2.1.0+ | Email Validation | RFC-compliant validation |

#### Security Implementation

```python
from passlib.context import CryptContext
from jose import jwt, JWTError
from datetime import datetime, timedelta

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Password hashing
hashed = pwd_context.hash("password123")

# JWT token creation
token_data = {"sub": user.id, "role": user.role}
token = jwt.encode(
    {**token_data, "exp": datetime.utcnow() + timedelta(hours=24)},
    SECRET_KEY,
    algorithm="HS256"
)
```

### Validation & Serialization

| Technology | Version | Purpose |
|------------|---------|---------|
| **Pydantic** | 2.0.0+ | Data Validation | Request/response schemas |
| **python-multipart** | 0.0.9+ | File Uploads | Handle multipart/form-data |

```python
from pydantic import BaseModel, Field, EmailStr

class ClaimCreate(BaseModel):
    policy_number: str = Field(..., min_length=1)
    amount: float = Field(..., gt=0)
    description: str = Field("", max_length=2000)
    incident_date: date
    
    class Config:
        json_schema_extra = {
            "example": {
                "policy_number": "H-500-2026-001",
                "amount": 50000.00,
                "description": "Hospital admission",
                "incident_date": "2026-02-15"
            }
        }
```

### Utilities

| Technology | Version | Purpose |
|------------|---------|---------|
| **python-dotenv** | 1.0.0+ | Environment Variables | .env file loading |
| **requests** | 2.31.0+ | HTTP Client | External API calls |

---

## AI/ML Technologies

### Large Language Models (LLMs)

| Service/Library | Version | Purpose | Model Used |
|-----------------|---------|---------|------------|
| **OpenAI SDK** | 1.0.0+ | LLM Client | OpenRouter integration |
| **OpenRouter** | API | LLM Gateway | `google/gemini-2.0-flash-001` |
| **Google Generative AI** | 0.3.0+ | Embeddings | `text-embedding-004` |

#### LLM Service Implementation

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY
)

response = client.chat.completions.create(
    model="google/gemini-2.0-flash-001",
    messages=[
        {"role": "system", "content": "You are an insurance assistant"},
        {"role": "user", "content": "What is covered?"}
    ],
    temperature=0.4,
    max_tokens=1024
)
```

### LangChain & Observability

| Technology | Version | Purpose |
|------------|---------|---------|
| **LangChain Core** | 0.1.0+ | LLM Orchestration | Chain building |
| **LangChain OpenAI** | 0.0.5+ | OpenAI Integration | ChatOpenAI wrapper |
| **LangSmith** | 0.1.0+ | AI Observability | Trace/monitor LLM calls |

#### LangChain Integration

```python
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

# Automatically traced to LangSmith
llm = ChatOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
    model="google/gemini-2.0-flash-001",
    temperature=0.4
)

messages = [
    SystemMessage(content="You are an insurance assistant"),
    HumanMessage(content="Explain my coverage")
]

response = llm.invoke(messages)  # Auto-traced
```

### Machine Learning

| Technology | Version | Purpose | Use Case |
|------------|---------|---------|----------|
| **XGBoost** | 2.0.0+ | Gradient Boosting | Tabular fraud scoring |
| **scikit-learn** | 1.3.0+ | ML Utilities | TF-IDF, preprocessing |
| **NumPy** | 1.24.0+ | Numerical Computing | Array operations |

#### XGBoost Fraud Detection

```python
import xgboost as xgb
import pickle

# Load trained model
with open("fraud_model_xgb.pkl", "rb") as f:
    model = pickle.load(f)

# Feature vector
features = [
    claim_amount,
    claim_ratio,
    days_to_report,
    prior_claims_count,
    policy_age_months,
    has_witnesses,
    description_length
]

# Predict fraud probability
X = np.array([features])
fraud_prob = model.predict_proba(X)[0][1]  # Class 1 probability
fraud_score = fraud_prob * 45  # Scale to 0-45
```

### Embeddings & Vector Search

| Technology | Version | Purpose |
|------------|---------|---------|
| **Sentence Transformers** | 2.2.0+ | Text Embeddings | `all-MiniLM-L6-v2` model |
| **FAISS** | 1.7.4+ | Vector Search | Fast similarity search |
| **ChromaDB** | Latest | Vector Database | Persistent vector store |

#### Embedding Generation

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('all-MiniLM-L6-v2')

# Generate 384-dimensional embedding
text = "Health insurance policy coverage details"
embedding = model.encode(text)  # numpy array (384,)
```

### Document Processing

| Technology | Version | Purpose |
|------------|---------|---------|
| **PyPDF2** | 3.0.0+ | PDF Text Extraction | Read PDF files |
| **PyMuPDF** | 1.23.0+ | Advanced PDF Processing | Better extraction |
| **pytesseract** | 0.3.10+ | OCR Engine | Tesseract wrapper |
| **Pillow** | 10.0.0+ | Image Processing | Image manipulation |

#### OCR Pipeline

```python
import fitz  # PyMuPDF
import pytesseract
from PIL import Image

# Extract text from PDF
doc = fitz.open("path/to/document.pdf")
page = doc[0]  # First page

# Option 1: Direct text extraction
text = page.get_text()

# Option 2: OCR on image
pix = page.get_pixmap()
img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
ocr_text = pytesseract.image_to_string(img)
```

---

## Database & Storage

### Primary Database

| Technology | Type | Purpose | Production Alternative |
|------------|------|---------|------------------------|
| **SQLite** | Relational | Development DB | PostgreSQL 14+ |
| **aiosqlite** | Driver | Async support | asyncpg |

### Vector Stores

| Technology | Type | Purpose |
|------------|------|---------|
| **ChromaDB** | Vector DB | Document embeddings, semantic search |
| **FAISS** | Vector Index | Fast similarity search |

#### ChromaDB Setup

```python
import chromadb

client = chromadb.PersistentClient(path="./chroma_data")
collection = client.get_or_create_collection(
    name="insurance_knowledge_base",
    metadata={"hnsw:space": "cosine"}
)

# Store document chunk
collection.add(
    documents=["Health insurance covers..."],
    embeddings=[[0.1, 0.2, ...]],  # 384-dim
    metadatas=[{
        "user_id": "user123",
        "claim_id": "CLM001",
        "source": "Health_Policy.pdf"
    }],
    ids=["chunk_001"]
)

# Query
results = collection.query(
    query_embeddings=[[0.15, 0.22, ...]],
    where={"user_id": "user123"},
    n_results=5
)
```

### File Storage

| Strategy | Purpose | Size Limit |
|----------|---------|------------|
| **Database BLOBs** | Store file binaries | 10 MB (dev) |
| **File System** | Large file storage | Unlimited |
| **Future: S3** | Cloud storage | Unlimited |

```python
# Store file in database
document.file_data = file.file.read()  # LargeBinary column

# Retrieve
file_bytes = document.file_data
return Response(content=file_bytes, media_type="application/pdf")
```

---

## Development Tools

### Frontend Development

| Tool | Version | Purpose |
|------|---------|---------|
| **Node.js** | 18+ | JavaScript runtime |
| **npm** | Latest | Package manager |
| **@types/node** | 22.14.0 | Node type definitions |
| **@vitejs/plugin-react** | 5.0.0 | Vite React support |

### Backend Development

| Tool | Purpose |
|------|---------|
| **pip** | Python package manager |
| **venv** | Virtual environment |
| **Black** | Code formatter |
| **Pylint** | Linter |

### Build Tools

```json
// package.json scripts
{
  "scripts": {
    "dev": "vite",                    // Dev server
    "build": "vite build",            // Production build
    "preview": "vite preview"         // Preview build
  }
}
```

### API Documentation

| Tool | URL | Purpose |
|------|-----|---------|
| **Swagger UI** | `/docs` | Interactive API explorer |
| **ReDoc** | `/redoc` | Alternative API documentation |
| **OpenAPI Schema** | `/openapi.json` | Machine-readable spec |

---

## External Services & APIs

### AI Services

| Service | Purpose | Model/Plan |
|---------|---------|------------|
| **OpenRouter** | LLM Gateway | `google/gemini-2.0-flash-001` |
| **Google Generative AI** | Embeddings | `text-embedding-004` |
| **LangSmith** | AI Observability | Free tier |

### Authentication

| Service | Purpose |
|---------|---------|
| **Google OAuth** | Social login |

### Environment Variables

```bash
# Server (.env)
DATABASE_URL=sqlite+aiosqlite:///./vantage.db
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_HOURS=24

# OpenRouter AI
OPENROUTER_API_KEY=sk-or-v1-...

# Google Generative AI
GOOGLE_API_KEY=AIza...

# LangSmith
LANGSMITH_API_KEY=lsv2_pt_...
LANGSMITH_PROJECT=vantage-app
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_TRACING_V2=true
LANGCHAIN_TRACING_V2=true

# Frontend (.env.local)
VITE_API_URL=http://localhost:8000
VITE_GEMINI_API_KEY=AIza...
VITE_GOOGLE_CLIENT_ID=...apps.googleusercontent.com
```

---

## Version Matrix

### Frontend Dependencies

```json
{
  "dependencies": {
    "@google/genai": "^1.40.0",
    "@react-oauth/google": "^0.13.4",
    "@react-three/drei": "^10.7.7",
    "@react-three/fiber": "^9.5.0",
    "axios": "^1.13.5",
    "clsx": "^2.1.1",
    "framer-motion": "^12.33.0",
    "lucide-react": "^0.563.0",
    "qrcode.react": "^4.2.0",
    "react": "^19.2.4",
    "react-dom": "^19.2.4",
    "recharts": "^3.7.0",
    "tailwind-merge": "^3.4.0",
    "three": "^0.182.0"
  },
  "devDependencies": {
    "@types/node": "^22.14.0",
    "@vitejs/plugin-react": "^5.0.0",
    "typescript": "~5.8.2",
    "vite": "^6.2.0"
  }
}
```

### Backend Dependencies (server/requirements.txt)

```txt
# Core API
fastapi>=0.109.0,<0.120.0
uvicorn[standard]>=0.27.0,<0.35.0
python-multipart>=0.0.9,<0.1.0

# Database
sqlalchemy>=2.0.0,<2.1.0
aiosqlite>=0.19.0,<0.21.0

# Auth & Validation
python-jose[cryptography]>=3.3.0,<4.0.0
passlib[bcrypt]>=1.7.4,<2.0.0
email-validator>=2.1.0,<3.0.0
pydantic>=2.0.0,<3.0.0
bcrypt>=4.0.1,<5.0.0

# Environment & HTTP
python-dotenv>=1.0.0,<2.0.0
requests>=2.31.0,<3.0.0

# AI / LLM
openai>=1.0.0,<2.0.0
google-generativeai>=0.3.0,<1.0.0

# LangChain & Observability
langsmith>=0.1.0,<1.0.0
langchain-openai>=0.0.5,<1.0.0
langchain-core>=0.1.0,<1.0.0

# RAG & Embeddings
faiss-cpu>=1.7.4,<2.0.0
sentence-transformers>=2.2.0,<4.0.0

# Document Processing
PyPDF2>=3.0.0,<4.0.0

# ML/Fraud Detection
xgboost>=2.0.0
scikit-learn>=1.3.0
numpy>=1.24.0
```

### Fraud System Dependencies

```txt
# Core API
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.0.0

# ML & Data Science
xgboost>=2.0.0
scikit-learn>=1.3.0
numpy>=1.24.0

# OCR & Document Processing
PyMuPDF>=1.23.0
pytesseract>=0.3.10
Pillow>=10.0.0

# Database
sqlalchemy>=2.0.0

# Utilities
python-multipart>=0.0.6
```

---

## Technology Selection Rationale

### Why FastAPI?
- ✅ Automatic OpenAPI documentation
- ✅ Native async/await support
- ✅ Pydantic integration for validation
- ✅ High performance (comparable to Node.js)
- ✅ Modern Python type hints

### Why React 19?
- ✅ Latest concurrent features
- ✅ Strong TypeScript support
- ✅ Large ecosystem
- ✅ Component reusability
- ✅ Excellent developer experience

### Why XGBoost for Fraud Detection?
- ✅ State-of-the-art gradient boosting
- ✅ Handles tabular data well
- ✅ Feature importance analysis
- ✅ Fast inference
- ✅ Production-proven

### Why ChromaDB?
- ✅ Purpose-built for AI applications
- ✅ Excellent Python integration
- ✅ Metadata filtering
- ✅ Persistent storage
- ✅ Easy to deploy

### Why Gemini 2.0 Flash?
- ✅ Cost-effective ($0.10/1M tokens)
- ✅ Fast inference (<2s typical)
- ✅ Good instruction following
- ✅ Long context window (1M tokens)
- ✅ Multimodal capabilities

---

**Technology Stack Status**: ✅ Production-Ready  
**Last Updated**: February 16, 2026  
**Total Dependencies**: 50+ packages  
**Minimum Python Version**: 3.10  
**Minimum Node Version**: 18.0  

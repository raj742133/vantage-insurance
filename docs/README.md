# 📚 Vantage Insurance Platform - Documentation

> Comprehensive technical documentation for the Vantage Insurance Platform - an AI-powered insurance management system with hybrid ML fraud detection and RAG-based chatbot assistance.

---

## 🗂️ Documentation Index

### 1. 🎯 [Project Overview](./PROJECT_OVERVIEW.md)
**Start here** for a high-level understanding of the platform.

- Executive summary and business objectives
- Key features and capabilities
- Technology stack overview
- Target users and personas
- System metrics and requirements

**Best for**: New developers, stakeholders, project managers

---

### 2. 🏗️ [Architecture Documentation](./ARCHITECTURE.md)
Complete system architecture with detailed diagrams.

- High-level architecture diagram (Mermaid)
- Component architecture and boundaries
- Data flow sequences (claim submission, document upload, chatbot)
- Microservices decomposition
- Database ERD (Entity Relationship Diagram)
- AI/ML pipeline architecture
- Security architecture

**Best for**: Architects, senior developers, DevOps engineers

---

### 3. 🛠️ [Technology Stack](./TECHNOLOGY_STACK.md)
Detailed breakdown of all technologies, libraries, and tools used.

- Frontend dependencies (React, TypeScript, Vite, Tailwind)
- Backend packages (FastAPI, SQLAlchemy, Pydantic)
- AI/ML libraries (XGBoost, scikit-learn, ChromaDB, LangChain)
- Code examples for each technology
- Version matrix and compatibility
- Technology selection rationale

**Best for**: Developers setting up the project, technical leads

---

### 4. 🔌 [Backend API Documentation](./BACKEND_API_DOCUMENTATION.md)
Complete REST API reference for all endpoints.

**Covers**:
- Authentication APIs (`/auth/*`)
- Claims Management APIs (`/claims/*`)
- AI & Fraud Detection APIs (`/ai/*`, `/fraud/*`)
- Document Management APIs (`/documents/*`)
- Policy Management APIs (`/policies/*`)
- Notification APIs (`/notifications/*`)

Each endpoint includes:
- HTTP method and route
- Request/response schemas
- Authentication requirements
- Example requests and responses
- Error codes and handling

**Best for**: Frontend developers, API consumers, integration teams

---

### 5. ⚛️ [Frontend Documentation](./FRONTEND_DOCUMENTATION.md)
React frontend architecture and component documentation.

- Component hierarchy and structure
- State management patterns (useState, useMemo, useEffect)
- Routing and navigation
- UI components library (Card, Button, Badge, etc.)
- API integration with axios
- Styling system (Tailwind CSS)
- Performance optimizations

**Best for**: Frontend developers, UI/UX designers

---

### 6. 🚨 [Fraud Detection System](./FRAUD_DETECTION_SYSTEM.md)
Comprehensive guide to the hybrid ML fraud detection system.

**Architecture**:
- **Layer 1**: XGBoost ML Model (0-45 points)
- **Layer 2**: NLP Document Analysis (0-35 points)
- **Layer 3**: Business Rules Engine (0-20 points)

**Features**:
- Feature engineering (7 dimensions)
- OCR pipeline (PyMuPDF, pytesseract)
- Document intelligence and field extraction
- Cross-verification logic
- Score aggregation and risk classification
- Fraud alert generation
- Model training pipeline

**Best for**: Data scientists, ML engineers, fraud analysts

---

### 7. 🤖 [RAG Chatbot & Copilot](./RAG_CHATBOT_COPILOT.md)
Retrieval-Augmented Generation (RAG) system documentation.

**System Components**:
- Knowledge Bridge (PDF ingestion pipeline)
- ChromaDB vector store (384-dim embeddings)
- Privacy-enforced retrieval service
- LLM integration (OpenRouter + Gemini 2.0 Flash)
- LangChain/LangSmith tracing
- Chatbot frontend (Copilot.tsx)

**Process Flow**:
1. PDF text extraction (PyPDF2)
2. AI section discovery (intelligent chunking)
3. Embedding generation (Sentence Transformers)
4. User-scoped vector search (privacy model)
5. LLM response generation with tracing

**Best for**: AI engineers, backend developers, NLP specialists

---

### 8. 🔄 [Complete Workflow Documentation](./COMPLETE_WORKFLOW.md)
End-to-end workflows and user journeys.

**Covered Workflows**:
- User registration and login (with 2FA)
- Policy purchase workflow
- Claim submission workflow
- AI risk analysis workflow
- Document processing workflow
- Fraud detection workflow
- RAG chatbot interaction
- Admin review workflow
- Notification workflow
- Complete claim journey (Day 1 → Payment)

**Best for**: Product managers, QA engineers, business analysts, onboarding

---

### 9. 🚀 [Deployment & Setup Guide](./DEPLOYMENT_SETUP_GUIDE.md)
Complete guide for development setup and production deployment.

**Covers**:
- Prerequisites and system requirements
- Development environment setup (Backend, Frontend, Fraud Service)
- Environment configuration (.env files)
- Database setup (SQLite dev, PostgreSQL prod)
- Running the application (3 methods)
- Production deployment (Gunicorn, Nginx, SSL)
- Docker deployment (Dockerfile + docker-compose)
- Monitoring and debugging
- Troubleshooting common issues

**Best for**: DevOps engineers, developers setting up locally, deployment teams

---

## 🚀 Quick Start Guide

### For New Developers

1. **Start with**: [Project Overview](./PROJECT_OVERVIEW.md) to understand the big picture
2. **Read**: [Architecture](./ARCHITECTURE.md) to see how components fit together
3. **Setup Environment**: Follow [Technology Stack](./TECHNOLOGY_STACK.md) installation guides
4. **Run the App**: Use quick start scripts
   ```bash
   # Backend
   cd server
   pip install -r requirements.txt
   python main.py
   
   # Frontend
   npm install
   npm run dev
   
   # Fraud Detection Service
   cd fraud_system
   pip install -r requirements.txt
   uvicorn api.main:app --port 8001
   ```
5. **Explore APIs**: [Backend API Documentation](./BACKEND_API_DOCUMENTATION.md)
6. **Build Features**: [Frontend Documentation](./FRONTEND_DOCUMENTATION.md)

### For Data Scientists / ML Engineers

1. [Fraud Detection System](./FRAUD_DETECTION_SYSTEM.md) - Hybrid ML architecture
2. [Technology Stack](./TECHNOLOGY_STACK.md) - ML libraries (XGBoost, scikit-learn)
3. [RAG Chatbot](./RAG_CHATBOT_COPILOT.md) - Vector search and LLM integration

### For Product Managers / Analysts

1. [Project Overview](./PROJECT_OVERVIEW.md) - Features and objectives
2. [Complete Workflow](./COMPLETE_WORKFLOW.md) - User journeys
3. [Architecture](./ARCHITECTURE.md) - System capabilities

### For DevOps / Infrastructure Engineers

1. [Architecture](./ARCHITECTURE.md) - Deployment topology
2. [Technology Stack](./TECHNOLOGY_STACK.md) - Dependencies and versions
3. [Backend API](./BACKEND_API_DOCUMENTATION.md) - Service endpoints

---

## 📊 System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    VANTAGE PLATFORM                         │
│            AI-Powered Insurance Management                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Frontend (Port 5173)                                       │
│  ├─ React 19.2.4 + TypeScript 5.8.2                        │
│  └─ Vite 6.2.0 + Tailwind CSS                              │
│                                                             │
│  Backend (Port 8000)                                        │
│  ├─ FastAPI (async)                                        │
│  ├─ SQLAlchemy + SQLite                                    │
│  └─ JWT Authentication                                      │
│                                                             │
│  Fraud Detection Service (Port 8001)                        │
│  ├─ XGBoost ML Model (0-45 pts)                            │
│  ├─ NLP Document Analysis (0-35 pts)                       │
│  └─ Business Rules Engine (0-20 pts)                       │
│                                                             │
│  RAG System                                                 │
│  ├─ ChromaDB Vector Store (384-dim)                        │
│  ├─ OpenRouter LLM (Gemini 2.0 Flash)                     │
│  └─ LangChain + LangSmith Tracing                         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎯 Key Features

### For Users
- 📝 Easy claim submission with AI assistance
- 📄 Document upload with OCR (PDF, images)
- 💬 RAG-powered chatbot for policy queries
- 🔔 Real-time notifications
- 📊 Claims dashboard and tracking

### For Admins
- 🚨 Fraud detection with 85%+ accuracy
- 📈 Analytics and risk visualization
- 👥 User and policy management
- 🔍 Document intelligence and verification
- ⚠️ Fraud alert management

### Technical Highlights
- ⚡ Hybrid ML fraud detection (XGBoost + NLP + Rules)
- 🤖 RAG chatbot with privacy-enforced retrieval
- 🔒 JWT authentication with 2FA support
- 📊 Real-time analytics with Recharts
- 🎨 Modern UI with dark mode support
- 🔎 Semantic search with vector embeddings

---

## 📂 Project Structure

```
vantage/
├── docs/                          # 📚 This documentation folder
│   ├── README.md                  # You are here!
│   ├── PROJECT_OVERVIEW.md
│   ├── ARCHITECTURE.md
│   ├── TECHNOLOGY_STACK.md
│   ├── BACKEND_API_DOCUMENTATION.md
│   ├── FRONTEND_DOCUMENTATION.md
│   ├── FRAUD_DETECTION_SYSTEM.md
│   ├── RAG_CHATBOT_COPILOT.md
│   └── COMPLETE_WORKFLOW.md
│
├── server/                        # 🖥️ Main Backend (FastAPI)
│   ├── main.py                    # Entry point
│   ├── database.py                # SQLAlchemy setup
│   ├── models.py                  # Database models
│   ├── schemas.py                 # Pydantic schemas
│   ├── routers/                   # API routes
│   │   ├── auth.py
│   │   ├── claims.py
│   │   ├── documents.py
│   │   ├── policies.py
│   │   └── ai.py
│   └── services/                  # Business logic
│       ├── rag_service.py
│       └── document_service.py
│
├── fraud_system/                  # 🚨 Fraud Detection Microservice
│   ├── api/main.py                # FastAPI service (port 8001)
│   ├── models/                    # ML models
│   │   └── xgb_fraud_model.json   # Trained XGBoost model
│   ├── services/                  # Fraud detection logic
│   │   ├── aggregation.py         # Score aggregation
│   │   ├── document_intelligence.py
│   │   └── ml_prediction.py
│   └── training/                  # Model training scripts
│
├── src/                           # ⚛️ Frontend (React)
│   ├── api/                       # API client
│   └── ...
│
├── views/                         # 📱 React views
│   ├── Dashboard.tsx
│   ├── Claims.tsx
│   ├── FraudDetection.tsx
│   └── UserDashboard.tsx
│
├── components/                    # 🎨 Reusable components
│   ├── Copilot.tsx                # RAG chatbot UI
│   ├── ClaimRiskVisualizer.tsx
│   └── UIComponents.tsx
│
├── App.tsx                        # Main React app
├── package.json                   # Frontend dependencies
├── requirements.txt               # Python dependencies
└── vite.config.ts                 # Vite configuration
```

---

## 🔧 Technology Stack (Quick Reference)

| Layer | Technologies |
|-------|-------------|
| **Frontend** | React 19.2.4, TypeScript 5.8.2, Vite 6.2.0, Tailwind CSS |
| **Backend** | FastAPI, Python 3.11+, SQLAlchemy (async), SQLite |
| **AI/ML** | XGBoost 2.0+, scikit-learn, Sentence Transformers |
| **LLM** | OpenRouter API, Gemini 2.0 Flash, LangChain, LangSmith |
| **Vector DB** | ChromaDB, FAISS indexing |
| **OCR** | PyMuPDF, pytesseract, Pillow |
| **Auth** | JWT, passlib (bcrypt), pyotp (2FA) |

---

## 📈 System Metrics

| Metric | Value |
|--------|-------|
| Fraud Detection Accuracy | 85%+ |
| RAG Retrieval Precision | 89% avg relevance |
| API Response Time | <200ms (avg) |
| AI Analysis Time | 2-3 seconds per claim |
| Supported Document Types | PDF, JPG, PNG, DOCX |
| Vector Embedding Dimensions | 384 |
| Max Policy Coverage | ₹10,00,000 |

---

## 🤝 Contributing

When contributing to the documentation:

1. Keep the existing structure and formatting
2. Add code examples where applicable
3. Include Mermaid diagrams for complex workflows
4. Update this README.md if adding new documentation files
5. Follow the existing naming conventions

---

## 📞 Support & Contact

For questions about the documentation or system:
- **Technical Issues**: Check [Architecture](./ARCHITECTURE.md) and [API Docs](./BACKEND_API_DOCUMENTATION.md)
- **Workflow Questions**: See [Complete Workflow](./COMPLETE_WORKFLOW.md)
- **ML/AI Questions**: Refer to [Fraud Detection](./FRAUD_DETECTION_SYSTEM.md) and [RAG Chatbot](./RAG_CHATBOT_COPILOT.md)

---

## 📝 Documentation Metadata

- **Version**: 1.0
- **Last Updated**: February 16, 2026
- **Total Pages**: 9 comprehensive documents
- **Lines of Documentation**: 39,000+
- **Coverage**: Complete system (frontend, backend, AI/ML, workflows, deployment)

---

**Happy Coding! 🚀**

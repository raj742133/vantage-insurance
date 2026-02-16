# 🏗️ System Architecture - Vantage Insurance Platform

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [High-Level Architecture Diagram](#high-level-architecture-diagram)
3. [Component Architecture](#component-architecture)
4. [Data Flow Architecture](#data-flow-architecture)
5. [Microservices Architecture](#microservices-architecture)
6. [Database Architecture](#database-architecture)
7. [AI/ML Pipeline Architecture](#aiml-pipeline-architecture)
8. [Security Architecture](#security-architecture)

---

## Architecture Overview

Vantage follows a **hybrid microservices architecture** with a monolithic core and specialized microservices for compute-intensive tasks. The system is designed for:

- **Scalability**: Horizontal scaling of fraud detection services
- **Modularity**: Clear separation of concerns
- **Maintainability**: Independent deployment of services
- **Performance**: Optimized for real-time AI/ML workloads

### Architectural Principles

1. **Separation of Concerns**: Frontend, backend, and ML services are decoupled
2. **API-First Design**: RESTful APIs with OpenAPI documentation
3. **Event-Driven**: Background tasks for heavy computations
4. **Privacy-Enforced**: User-scoped data access at all layers
5. **Observability**: LangSmith tracing for AI operations

---

## High-Level Architecture Diagram

```mermaid
graph TB
    subgraph "Client Layer"
        Web[Web Browser]
        Mobile[Mobile App Future]
    end

    subgraph "Frontend Application"
        React[React 19 + TypeScript]
        Vite[Vite Build Tool]
        TailwindCSS[Tailwind CSS]
        Three[Three.js 3D]
        Recharts[Recharts Analytics]
    end

    subgraph "API Gateway Layer"
        FastAPI[FastAPI Main Server :8000]
        CORS[CORS Middleware]
        Auth[JWT Authentication]
    end

    subgraph "Core Services - Main Server"
        AuthRouter[Auth Router]
        ClaimsRouter[Claims Router]
        AIRouter[AI Router]
        FraudRouter[Fraud Router]
        DocsRouter[Documents Router]
        PolicyRouter[Policy Router]
        NotifyRouter[Notifications Router]
    end

    subgraph "Business Logic Services"
        AIService[AI Service<br/>Risk Analysis]
        RAGService[RAG Service<br/>Retrieval]
        KnowledgeBridge[Knowledge Bridge<br/>Document Ingestion]
        LLMService[LLM Service<br/>OpenRouter]
        EmbeddingService[Embedding Service<br/>Sentence Transformers]
        FraudAlertService[Fraud Alert Service<br/>Alert Generation]
    end

    subgraph "Fraud Detection Microservice :8001"
        FraudAPI[Fraud Detection API]
        XGBoost[XGBoost ML Engine]
        NLPEngine[NLP Service<br/>TF-IDF]
        RulesEngine[Rules Engine]
        OCRPipeline[OCR Pipeline<br/>PyMuPDF + Tesseract]
        DocIntelligence[Document Intelligence<br/>Field Extraction]
    end

    subgraph "Data Layer"
        SQLite[(SQLite Database<br/>Async SQLAlchemy)]
        ChromaDB[(ChromaDB<br/>Vector Store)]
        FAISSIndex[(FAISS Index<br/>Vector Search)]
        FileStorage[/File Storage<br/>Documents & PDFs/]
    end

    subgraph "External Services"
        OpenRouter[OpenRouter AI<br/>Gemini 2.0 Flash]
        GoogleAI[Google Generative AI<br/>Embeddings]
        LangSmith[LangSmith<br/>AI Observability]
        GoogleOAuth[Google OAuth]
    end

    Web --> React
    Mobile -.-> React
    React --> FastAPI
    FastAPI --> CORS
    CORS --> Auth
    Auth --> ClaimsRouter & Auth --> AIRouter & Auth --> FraudRouter
    Auth --> DocsRouter & Auth --> PolicyRouter & Auth --> NotifyRouter & Auth --> AuthRouter

    ClaimsRouter --> AIService
    AIRouter --> RAGService & AIRouter --> LLMService
    DocsRouter --> KnowledgeBridge
    FraudRouter --> FraudAlertService

    AIService --> FraudAPI
    RAGService --> ChromaDB & RAGService --> FAISSIndex
    KnowledgeBridge --> OpenRouter & KnowledgeBridge --> ChromaDB
    LLMService --> OpenRouter
    EmbeddingService --> GoogleAI

    FraudAPI --> XGBoost & FraudAPI --> NLPEngine & FraudAPI --> RulesEngine
    FraudAPI --> OCRPipeline
    OCRPipeline --> DocIntelligence

    ClaimsRouter --> SQLite
    DocsRouter --> FileStorage & DocsRouter --> SQLite
    KnowledgeBridge --> FileStorage

    OpenRouter --> LangSmith
    LLMService --> LangSmith
    AIRouter --> LangSmith

    style FastAPI fill:#4F46E5,stroke:#333,stroke-width:3px,color:#fff
    style FraudAPI fill:#DC2626,stroke:#333,stroke-width:3px,color:#fff
    style ChromaDB fill:#10B981,stroke:#333,stroke-width:2px
    style OpenRouter fill:#F59E0B,stroke:#333,stroke-width:2px
    style LangSmith fill:#8B5CF6,stroke:#333,stroke-width:2px
```

---

## Component Architecture

### Frontend Components Hierarchy

```
App.tsx (Root)
├── Authentication Layer
│   └── GoogleOAuthProvider
│
├── Layout Components
│   ├── Navigation Sidebar
│   ├── Header (Breadcrumbs, Notifications, User Menu)
│   └── Main Content Area
│
├── View Components (Pages)
│   ├── Dashboard.tsx (Admin Analytics)
│   ├── UserDashboard.tsx (User Portal)
│   ├── Claims.tsx (Claims Management)
│   │   └── ClaimRiskVisualizer.tsx
│   ├── Documents.tsx (Document Viewer)
│   ├── FraudDetection.tsx (Fraud Analytics)
│   │   ├── Threat Mitigation Trends Chart
│   │   ├── Alert Categories Chart
│   │   └── Recent Alerts List
│   └── Settings.tsx (User Settings + 2FA)
│
├── Shared Components
│   ├── Copilot.tsx (AI Chatbot)
│   ├── GlobalSearch.tsx (Search Bar)
│   ├── Branding.tsx (Logo Components)
│   ├── UIComponents.tsx (Primitives)
│   ├── FraudGraph.tsx (Graph Visualization)
│   └── ThreeScene.tsx (3D Visualization)
│
└── Services
    ├── API Client (endpoints.ts)
    └── Gemini Service (geminiService.ts)
```

### Backend Service Architecture

```
FastAPI Application (main.py)
│
├── Lifespan Management
│   ├── Startup: Database Initialization
│   └── Shutdown: Cleanup
│
├── Middleware Stack
│   ├── CORS Middleware (Multiple Origins)
│   └── LangSmith Tracing Init
│
├── Router Layer (API Endpoints)
│   ├── /auth/** → Authentication & User Management
│   ├── /claims/** → Claims CRUD Operations
│   ├── /ai/** → AI Risk Analysis & Copilot Chat
│   ├── /fraud/** → Fraud Analytics & Alerts
│   ├── /documents/** → Document Upload & Search
│   ├── /policies/** → Policy Management
│   └── /notifications/** → User Notifications
│
├── Service Layer (Business Logic)
│   ├── ai_service.py
│   │   ├── analyze_risk() → Hybrid ML scoring
│   │   └── quick_risk_score() → Fast estimation
│   │
│   ├── rag_service.py
│   │   └── retrieve_context() → Privacy-enforced RAG
│   │
│   ├── knowledge_bridge.py
│   │   ├── ingest_document_to_kb() → PDF → Vector Store
│   │   └── _discover_sections() → AI section extraction
│   │
│   ├── llm_service.py
│   │   └── generate_answer() → LangSmith-traced LLM
│   │
│   ├── embedding_service.py
│   │   └── generate_embeddings() → Sentence Transformers
│   │
│   └── fraud_alert_service.py
│       └── generate_fraud_alert() → Alert creation
│
└── Data Layer
    ├── models.py → SQLAlchemy ORM Models
    ├── schemas.py → Pydantic Request/Response Models
    └── database.py → Async DB Session Management
```

---

## Data Flow Architecture

### Claim Submission & Risk Analysis Flow

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant ClaimsAPI
    participant AIService
    participant FraudSystem
    participant Database
    participant FraudAlertService

    User->>Frontend: Submit New Claim
    Frontend->>ClaimsAPI: POST /claims/create
    ClaimsAPI->>Database: Insert Claim Record
    Database-->>ClaimsAPI: Claim Created (ID)
    
    ClaimsAPI->>AIService: analyze_risk(claim_data)
    AIService->>FraudSystem: POST /api/claims/submit
    
    par Parallel ML Processing
        FraudSystem->>FraudSystem: XGBoost Scoring (0-45)
        FraudSystem->>FraudSystem: NLP Analysis (0-35)
        FraudSystem->>FraudSystem: Rules Engine (0-20)
    end
    
    FraudSystem->>FraudSystem: Aggregate Scores → Total (0-100)
    FraudSystem-->>AIService: Risk Score + Analysis
    
    AIService->>Database: Update Claim (risk_score, risk_level)
    
    alt Risk Score ≥ 40
        AIService->>FraudAlertService: generate_fraud_alert(claim)
        FraudAlertService->>FraudAlertService: Calculate confidence_score
        FraudAlertService->>Database: Insert Fraud Alert
    end
    
    AIService-->>ClaimsAPI: Analysis Result
    ClaimsAPI-->>Frontend: Claim Created Response
    Frontend-->>User: Display Claim Details + Risk Score
```

### Document Upload & RAG Ingestion Flow

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant DocsAPI
    participant KnowledgeBridge
    participant OpenRouter
    participant ChromaDB
    participant Database

    User->>Frontend: Upload Document (PDF)
    Frontend->>DocsAPI: POST /documents/upload
    DocsAPI->>Database: Save Document Metadata
    DocsAPI->>Database: Save Binary File Data
    
    DocsAPI->>KnowledgeBridge: ingest_document_to_kb(doc_id)
    KnowledgeBridge->>Database: Fetch Document + Binary
    
    KnowledgeBridge->>KnowledgeBridge: Extract PDF Text (PyPDF2)
    KnowledgeBridge->>OpenRouter: Discover Logical Sections (AI)
    OpenRouter-->>KnowledgeBridge: Structured Sections JSON
    
    loop For Each Section
        KnowledgeBridge->>KnowledgeBridge: Generate Embedding
        KnowledgeBridge->>ChromaDB: Store Chunk + Metadata
    end
    
    ChromaDB-->>KnowledgeBridge: Ingestion Complete
    KnowledgeBridge-->>DocsAPI: Success
    DocsAPI-->>Frontend: Upload Complete
    Frontend-->>User: Document Ready for Search
```

### AI Copilot Chat Flow (RAG-Augmented)

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant AIRouter
    participant RAGService
    participant ChromaDB
    participant LLMService
    participant OpenRouter
    participant LangSmith

    User->>Frontend: Ask Question in Copilot
    Frontend->>AIRouter: POST /ai/copilot/chat
    
    AIRouter->>AIRouter: Extract Context (user_id, claim_id, tab)
    AIRouter->>RAGService: retrieve_context(query, filters)
    
    RAGService->>RAGService: Validate User Scope (Privacy Check)
    RAGService->>ChromaDB: Semantic Search (user-scoped)
    ChromaDB-->>RAGService: Relevant Chunks + Sources
    
    RAGService-->>AIRouter: Context + Source References
    
    AIRouter->>LLMService: generate_answer(query, context)
    
    LLMService->>OpenRouter: Chat Completion Request
    Note over LLMService,LangSmith: LangChain wrapper<br/>auto-traces to LangSmith
    
    OpenRouter-->>LLMService: AI Response
    LLMService-->>AIRouter: Generated Answer
    
    AIRouter-->>Frontend: Response + Sources + RAG Flag
    Frontend-->>User: Display Answer with Citations
    
    OpenRouter->>LangSmith: Background Trace Upload
```

---

## Microservices Architecture

### Service Decomposition

| Service | Port | Purpose | Technology |
|---------|------|---------|------------|
| **Main Backend** | 8000 | Core API, Claims, Auth, RAG | FastAPI, SQLAlchemy |
| **Fraud Detection** | 8001 | ML Scoring, OCR, NLP | FastAPI, XGBoost, pytesseract |
| **Frontend** | 5173 | User Interface | Vite Dev Server |

### Inter-Service Communication

```
Main Backend (8000)
    │
    ├─[HTTP POST]─> Fraud Detection Service (8001)
    │                 • /api/claims/submit
    │                 • /api/claims/{id}/analysis
    │
    └─[Direct Import]─> Services Layer
                         • RAG Service
                         • LLM Service
                         • Knowledge Bridge

Fraud Detection (8001)
    │
    ├─> XGBoost Engine (In-Process)
    ├─> NLP Engine (In-Process)
    ├─> Rules Engine (In-Process)
    └─> OCR Pipeline (In-Process)
```

### Service Boundaries

```
┌─────────────────────────────────────────┐
│         Main Backend Scope              │
│  • User Authentication                  │
│  • Claims CRUD                          │
│  • Policy Management                    │
│  • Document Storage                     │
│  • Notifications                        │
│  • RAG Chatbot                          │
│  • Vector Store Management              │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│     Fraud Detection Service Scope       │
│  • ML Model Inference (XGBoost)        │
│  • NLP Document Analysis                │
│  • OCR Text Extraction                  │
│  • Field Cross-Verification             │
│  • Fraud Score Aggregation              │
└─────────────────────────────────────────┘
```

---

## Database Architecture

### Entity-Relationship Diagram

```mermaid
erDiagram
    User ||--o{ Policy : owns
    User ||--o{ Notification : receives
    User ||--o{ Document : uploads
    Policy ||--o{ Claim : has
    Claim ||--o{ Document : attached_to
    Claim ||--o{ FraudAlert : triggers

    User {
        string id PK
        string name
        string email UK
        string role
        string password_hash
        boolean notifications_enabled
        boolean is_2fa_enabled
        string two_factor_secret
        datetime created_at
        datetime updated_at
    }

    Policy {
        string policy_number PK
        string user_id FK
        string category
        string product_name
        date start_date
        date end_date
        decimal premium_amount
        decimal coverage_amount
        string status
    }

    Claim {
        string id PK
        string policy_number FK
        string user_id FK
        string claim_type
        decimal amount
        string status
        decimal risk_score
        string risk_level
        json ai_analysis
        text description
        date incident_date
        datetime created_at
    }

    Document {
        int id PK
        string claim_id FK
        string user_id FK
        string policy_number FK
        string name
        string category
        string file_type
        blob file_data
        datetime uploaded_at
    }

    FraudAlert {
        int id PK
        string claim_id FK
        string alert_type
        decimal severity_score
        decimal confidence_score
        text description
        boolean is_resolved
        datetime detected_at
    }

    Notification {
        int id PK
        string user_id FK
        string type
        string title
        text message
        boolean is_read
        string severity
        datetime created_at
    }
```

### Database Tables

| Table | Rows (Typical) | Indexes | Purpose |
|-------|----------------|---------|---------|
| `users` | 1,000s | email (unique) | User accounts |
| `policies` | 10,000s | user_id, policy_number (PK) | Insurance policies |
| `claims` | 100,000s | policy_number, user_id, created_at | Claim records |
| `documents` | 1,000,000s | claim_id, user_id, uploaded_at | Uploaded files |
| `fraud_alerts` | 10,000s | claim_id, detected_at | Fraud alerts |
| `notifications` | 100,000s | user_id, created_at | User notifications |

### Vector Store Schema (ChromaDB)

```
Collection: "insurance_knowledge_base"
├── Vectors: 384-dimensional (sentence-transformers)
│
├── Metadata per Chunk:
│   ├── user_id: string
│   ├── claim_id: string
│   ├── policy_number: string
│   ├── document_id: string
│   ├── user_email: string
│   ├── category: string (Medical/Financial/Legal/Evidence)
│   ├── name: string (filename)
│   ├── source: string
│   ├── section_type: string
│   ├── chunk_index: int
│   └── ingested_at: ISO timestamp
│
└── Privacy Model: User-scoped retrieval enforced at query time
```

---

## AI/ML Pipeline Architecture

### Hybrid Fraud Detection Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│                   Claim Data Input                          │
│  • Metadata: amount, days_to_report, prior_claims, etc.    │
│  • Documents: PDFs, images (optional)                       │
│  • Description: Free-text narrative                         │
└─────────────────┬───────────────────────────────────────────┘
                  │
        ┌─────────┴─────────┐
        │                   │
┌───────▼────────┐  ┌──────▼───────┐  ┌──────────────┐
│  Layer 1:      │  │  Layer 2:    │  │  Layer 3:    │
│  XGBoost ML    │  │  NLP Engine  │  │ Rules Engine │
│  (Tabular)     │  │ (Documents)  │  │ (Logic)      │
├────────────────┤  ├──────────────┤  ├──────────────┤
│ • claim_amount │  │ • OCR text   │  │ • Policy age │
│ • claim_ratio  │  │ • TF-IDF     │  │ • Claim ratio│
│ • days_report  │  │ • Keywords   │  │ • Witness    │
│ • prior_claims │  │ • Field      │  │ • Report time│
│ • policy_age   │  │   extraction │  │              │
│                │  │              │  │              │
│ Score: 0-45    │  │ Score: 0-35  │  │ Score: 0-20  │
└────────┬───────┘  └──────┬───────┘  └──────┬───────┘
         │                 │                  │
         └─────────┬───────┴──────────────────┘
                   │
         ┌─────────▼──────────┐
         │  Score Aggregation │
         │  Total = L1+L2+L3  │
         │  Range: 0-100      │
         └─────────┬──────────┘
                   │
         ┌─────────▼──────────────────────┐
         │  Risk Level Classification     │
         │  • 0-39:  Low (Green)          │
         │  • 40-59: Medium (Yellow)      │
         │  • 60-79: High (Red)           │
         │  • 80-100: Critical (Dark Red) │
         └────────────────────────────────┘
```

### RAG (Retrieval-Augmented Generation) Pipeline

```
┌──────────────────────────────────────────────────┐
│         User Question in Copilot                 │
│  "What is covered under my health policy?"       │
└─────────────────┬────────────────────────────────┘
                  │
      ┌───────────▼────────────┐
      │  Context Extraction     │
      │  • user_id              │
      │  • active_tab (Health)  │
      │  • policy_number        │
      │  • claim_id (if viewing)│
      └───────────┬─────────────┘
                  │
      ┌───────────▼──────────────────────┐
      │  Privacy-Enforced RAG Retrieval  │
      │  1. Generate query embedding     │
      │  2. Filter: user_id = current    │
      │  3. Filter: source = base policy │
      │  4. Semantic search (top 5)      │
      └───────────┬──────────────────────┘
                  │
      ┌───────────▼──────────────┐
      │  Retrieved Chunks        │
      │  • Source: Health_Shield │
      │  • Section: Coverage     │
      │  • Relevance: 0.89       │
      └───────────┬──────────────┘
                  │
      ┌───────────▼────────────────────┐
      │  LLM Prompt Construction       │
      │  System: Insurance assistant   │
      │  Context: [Retrieved chunks]   │
      │  Query: User question          │
      └───────────┬────────────────────┘
                  │
      ┌───────────▼─────────────────┐
      │  OpenRouter (Gemini 2.0)    │
      │  • Temperature: 0.4         │
      │  • Max tokens: 1024         │
      │  • LangSmith trace active   │
      └───────────┬─────────────────┘
                  │
      ┌───────────▼──────────────────┐
      │  Response + Source Citations │
      │  • Generated answer          │
      │  • Source documents          │
      │  • Relevance scores          │
      └──────────────────────────────┘
```

---

## Security Architecture

### Authentication Flow

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant AuthAPI
    participant Database
    participant JWT

    User->>Frontend: Enter Credentials
    Frontend->>AuthAPI: POST /auth/login
    AuthAPI->>Database: Query User by Email
    Database-->>AuthAPI: User Record
    
    alt Password Valid
        AuthAPI->>AuthAPI: bcrypt.verify(password)
        
        opt 2FA Enabled
            AuthAPI-->>Frontend: Request TOTP Code
            Frontend->>User: Prompt for 2FA
            User->>Frontend: Enter TOTP
            Frontend->>AuthAPI: Submit TOTP
            AuthAPI->>AuthAPI: Verify TOTP Token
        end
        
        AuthAPI->>JWT: Create Token (user_id, role, exp)
        JWT-->>AuthAPI: Signed JWT
        AuthAPI-->>Frontend: {access_token, user_data}
        Frontend->>Frontend: Store Token in Memory
        
    else Password Invalid
        AuthAPI-->>Frontend: 401 Unauthorized
    end
```

### Authorization Model

```
Request Flow:
    HTTP Request
        ↓
    [JWT Token in Authorization Header]
        ↓
    Dependency: get_current_user()
        ↓
    Token Validation (signature, expiration)
        ↓
    Database: Fetch User by ID
        ↓
    Check Role (Admin/User)
        ↓
    ┌─────────────────────────────────┐
    │ Role-Based Access Control       │
    │ • Admin: All resources          │
    │ • User: Own resources only      │
    └─────────────────────────────────┘
        ↓
    Execute Endpoint Logic
        ↓
    Response
```

### Data Privacy Enforcement

**RAG Service Privacy Model**:
```python
def retrieve_context(query, filters, admin_override=False):
    # MANDATORY: Every query MUST have user_id
    if not filters.get("user_id"):
        raise ScopeViolationError("User scope required")
    
    if admin_override:
        # Admin bypass but still logged for audit
        logger.warning(f"Admin override by {filters['user_id']}")
    else:
        # Enforce user_id filter in ChromaDB query
        chroma_filter = {"user_id": filters["user_id"]}
    
    # Execute query with enforced scope
    results = chromadb.query(
        query_embeddings=[embedding],
        where=chroma_filter,  # Privacy barrier
        n_results=5
    )
```

---

## Performance Considerations

### Caching Strategy

```
┌─────────────────────────────────────┐
│  Application Caching Layers         │
├─────────────────────────────────────┤
│ 1. ML Model Cache (In-Memory)       │
│    • XGBoost model loaded once      │
│    • TF-IDF vectorizer cached       │
│                                     │
│ 2. Vector Store Index (Persistent)  │
│    • FAISS index persisted to disk  │
│    • ChromaDB with auto-indexing    │
│                                     │
│ 3. Database Connection Pool         │
│    • SQLAlchemy async pool          │
│    • Reusable connections           │
│                                     │
│ 4. Embedding Cache (Future)         │
│    • Cache frequent queries         │
│    • Redis for distributed cache    │
└─────────────────────────────────────┘
```

### Scalability Patterns

- **Horizontal Scaling**: Fraud detection service can run multiple instances
- **Async I/O**: FastAPI + SQLAlchemy async for non-blocking operations
- **Background Tasks**: Heavy ML computations via FastAPI BackgroundTasks
- **Lazy Loading**: Models loaded on first use, not at startup
- **Connection Pooling**: Database connections reused

---

## Deployment Architecture (Future)

```
┌────────────────────────────────────────────────────┐
│               Load Balancer (Nginx)                │
└─────────┬──────────────────────────────────────────┘
          │
    ┌─────┴─────┐
    │           │
┌───▼────┐  ┌──▼─────┐
│Frontend│  │Frontend│  (CDN + Static Hosting)
│Replica │  │Replica │
└────────┘  └────────┘
                │
    ┌───────────┴───────────┐
    │                       │
┌───▼──────┐        ┌──────▼──┐
│ Backend  │        │ Backend │  (Fargate/ECS)
│ Instance │        │ Instance│
└───┬──────┘        └────┬────┘
    │                    │
    └──────┬─────────────┘
           │
    ┌──────▼─────────────────────┐
    │                            │
┌───▼───────┐          ┌────────▼────┐
│  Fraud    │          │   Fraud     │
│  Service  │          │   Service   │
│  Instance │          │   Instance  │
└───────────┘          └─────────────┘
                │
    ┌───────────┴────────────┐
    │                        │
┌───▼──────┐         ┌──────▼─────┐
│PostgreSQL│         │  ChromaDB  │
│  (RDS)   │         │  (Managed) │
└──────────┘         └────────────┘
```

---

**Architecture Status**: ✅ Production-Ready Design  
**Last Updated**: February 16, 2026  
**Architecture Style**: Hybrid Monolith + Microservices  

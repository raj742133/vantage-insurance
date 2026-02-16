# 🔄 Complete Workflow Documentation - Vantage Insurance Platform

## Table of Contents
1. [System Workflows Overview](#system-workflows-overview)
2. [User Registration & Login](#user-registration--login)
3. [Policy Purchase Workflow](#policy-purchase-workflow)
4. [Claim Submission Workflow](#claim-submission-workflow)
5. [AI Risk Analysis Workflow](#ai-risk-analysis-workflow)
6. [Document Processing Workflow](#document-processing-workflow)
7. [Fraud Detection Workflow](#fraud-detection-workflow)
8. [RAG Chatbot Interaction](#rag-chatbot-interaction)
9. [Admin Review Workflow](#admin-review-workflow)
10. [Notification Workflow](#notification-workflow)

---

## System Workflows Overview

```
┌──────────────────────────────────────────────────────────────┐
│                    VANTAGE PLATFORM                          │
│                  Complete System Workflow                    │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  1. User Registration → Authentication → Dashboard          │
│                                                              │
│  2. Policy Purchase → Policy Creation → Active Policy       │
│                                                              │
│  3. Claim Submission → Document Upload → AI Analysis        │
│                                                              │
│  4. Fraud Detection → Risk Scoring → Alert Generation       │
│                                                              │
│  5. Document Processing → OCR → Vector Store Ingestion      │
│                                                              │
│  6. Chatbot Query → RAG Retrieval → LLM Response           │
│                                                              │
│  7. Admin Review → Status Update → Notification             │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

---

## User Registration & Login

### Registration Workflow

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant AuthAPI
    participant Database
    participant Notification

    User->>Frontend: Fill Registration Form
    Note right of User: Name, Email, Password
    
    Frontend->>Frontend: Validate Input (Client-side)
    Frontend->>AuthAPI: POST /auth/register
    
    AuthAPI->>AuthAPI: Validate Email Format
    AuthAPI->>AuthAPI: Check Email Uniqueness
    
    alt Email Already Exists
        AuthAPI-->>Frontend: 400 Error: Email exists
        Frontend-->>User: Show Error Message
    else Email Available
        AuthAPI->>AuthAPI: Hash Password (bcrypt)
        Note right of AuthAPI: cost factor = 12
        
        AuthAPI->>Database: INSERT User Record
        Database-->>AuthAPI: User Created
        
        AuthAPI->>Notification: Send Welcome Email
        
        AuthAPI-->>Frontend: 201 User Created
        Frontend->>Frontend: Auto-login
        Frontend-->>User: Redirect to Dashboard
    end
```

### Login Workflow

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant AuthAPI
    participant Database
    participant TwoFA

    User->>Frontend: Enter Email & Password
    Frontend->>AuthAPI: POST /auth/login
    
    AuthAPI->>Database: Query User by Email
    Database-->>AuthAPI: User Record
    
    alt User Not Found
        AuthAPI-->>Frontend: 401 Unauthorized
        Frontend-->>User: Invalid Credentials
    else User Found
        AuthAPI->>AuthAPI: Verify Password (bcrypt)
        
        alt Password Invalid
            AuthAPI-->>Frontend: 401 Unauthorized
            Frontend-->>User: Invalid Credentials
        else Password Valid
            alt 2FA Enabled
                AuthAPI-->>Frontend: Request TOTP Code
                Frontend->>User: Show 2FA Input
                User->>Frontend: Enter TOTP Code
                Frontend->>AuthAPI: Submit TOTP
                AuthAPI->>TwoFA: Verify TOTP Token
                
                alt TOTP Invalid
                    TwoFA-->>AuthAPI: Verification Failed
                    AuthAPI-->>Frontend: 401 Unauthorized
                    Frontend-->>User: Invalid 2FA Code
                else TOTP Valid
                    TwoFA-->>AuthAPI: Verification Success
                end
            end
            
            AuthAPI->>AuthAPI: Generate JWT Token
            Note right of AuthAPI: exp: 24 hours
            
            AuthAPI-->>Frontend: 200 + Token + User Data
            Frontend->>Frontend: Store Token in Memory
            Frontend-->>User: Redirect to Dashboard
        end
    end
```

**Implementation Details**:
```python
# Password hashing
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

hashed_password = pwd_context.hash("user_password")  # Registration
is_valid = pwd_context.verify("user_password", hashed_password)  # Login

# JWT token generation
from jose import jwt
from datetime import datetime, timedelta

token_data = {
    "sub": user.id,
    "role": user.role.value,
    "exp": datetime.utcnow() + timedelta(hours=24)
}

access_token = jwt.encode(
    token_data,
    SECRET_KEY,
    algorithm="HS256"
)
```

---

## Policy Purchase Workflow

```mermaid
flowchart TD
    A[User Logs In] --> B[Navigate to Policies]
    B --> C[Browse Policy Categories]
    C --> D{Select Category}
    
    D -->|Health| E1[Health Shield Plans]
    D -->|Life| E2[Platinum Life Plans]
    D -->|Vehicle| E3[Drive Secure Plans]
    D -->|Home| E4[Home Protect Plans]
    
    E1 & E2 & E3 & E4 --> F[View Plan Details]
    F --> G[Select Coverage Amount]
    G --> H[Choose Policy Duration]
    H --> I[Review Premium Calculation]
    
    I --> J{Confirm Purchase?}
    J -->|No| C
    J -->|Yes| K[POST /policies/create]
    
    K --> L[Database: Insert Policy]
    L --> M[Generate Policy Number]
    M --> N[Set Status: Active]
    N --> O[Create Notification]
    O --> P[Return Policy Details]
    
    P --> Q[Frontend: Display Success]
    Q --> R[Email Policy Document]
    R --> S[Policy Active]
```

**API Request**:
```json
POST /policies/create

{
  "category": "Health",
  "product_name": "Health Shield H-500",
  "start_date": "2026-02-16",
  "end_date": "2027-02-16",
  "premium_amount": 12000.00,
  "coverage_amount": 500000.00
}
```

**Business Logic**:
```python
# Policy number generation
def generate_policy_number(category: str) -> str:
    prefix_map = {
        "Health": "H",
        "Life": "L",
        "Vehicle": "V",
        "Property": "P"
    }
    
    prefix = prefix_map[category]
    year = datetime.now().year
    
    # Get last policy number for this category
    last_policy = db.query(Policy)\
        .filter(Policy.policy_number.startswith(f"{prefix}-"))\
        .order_by(Policy.created_at.desc())\
        .first()
    
    if last_policy:
        last_num = int(last_policy.policy_number.split("-")[-1])
        next_num = last_num + 1
    else:
        next_num = 1
    
    return f"{prefix}-500-{year}-{next_num:03d}"
    # Example: H-500-2026-001
```

---

## Claim Submission Workflow

```mermaid
flowchart TD
    Start[User Clicks 'File New Claim'] --> Form[Fill Claim Form]
    
    Form --> Fields{Required Fields}
    Fields -->|Policy Number| F1[Select Policy]
    Fields -->|Claim Type| F2[Health/Vehicle/Life/Home]
    Fields -->|Amount| F3[Enter Amount ₹]
    Fields -->|Description| F4[Describe Incident]
    Fields -->|Incident Date| F5[Select Date]
    
    F1 & F2 & F3 & F4 & F5 --> Validate{Client Validation}
    
    Validate -->|Invalid| Error[Show Validation Errors]
    Error --> Form
    
    Validate -->|Valid| Submit[POST /claims/create]
    
    Submit --> Server[Backend Processing]
    
    Server --> DB1[Insert Claim Record]
    DB1 --> ID[Generate Claim ID]
    ID --> Status[Set Status: New]
    Status --> Initial[Set risk_score: 0]
    
    Initial --> Trigger[Trigger AI Analysis]
    
    Trigger --> AI[Background: analyze_risk]
    
    AI --> Response[Return Claim Details]
    Response --> Frontend[Display Claim Created]
    
    Frontend --> Next{Next Action?}
    Next -->|Upload Documents| DocFlow[Document Upload Workflow]
    Next -->|View Details| Details[Show Claim Details]
    Next -->|Done| Dashboard[Return to Dashboard]
```

**Complete Flow with Timing**:
```
t=0s     : User submits claim form
t=0.1s   : Backend receives request
t=0.2s   : Validate policy ownership
t=0.3s   : Insert claim into database
t=0.4s   : Return response to frontend
t=0.5s   : User sees "Claim created successfully"
t=1s     : Background AI analysis starts
t=3s     : AI analysis completes
t=3.1s   : Risk score updated in database
t=3.2s   : Fraud alert generated (if applicable)
t=3.3s   : Notification sent to user
```

**Implementation**:
```python
@router.post("/claims/create")
async def create_claim(
    claim_data: ClaimCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    background_tasks: BackgroundTasks = None
):
    # 1. Validate policy ownership
    policy = await db.get(Policy, claim_data.policy_number)
    if not policy or policy.user_id != current_user.id:
        raise HTTPException(404, "Policy not found")
    
    # 2. Create claim
    new_claim = Claim(
        id=generate_claim_id(),
        policy_number=claim_data.policy_number,
        user_id=current_user.id,
        claim_type=claim_data.claim_type,
        amount=claim_data.amount,
        description=claim_data.description,
        incident_date=claim_data.incident_date,
        status=ClaimStatus.NEW,
        risk_score=Decimal("0"),
        risk_level=RiskLevel.LOW
    )
    
    db.add(new_claim)
    await db.commit()
    await db.refresh(new_claim)
    
    # 3. Trigger background AI analysis
    if background_tasks:
        background_tasks.add_task(
            analyze_claim_async,
            claim.id,
            db
        )
    
    # 4. Generate fraud alert (if needed)
    await generate_fraud_alert(db, new_claim, None)
    
    return ClaimResponse.model_validate(new_claim)
```

---

## AI Risk Analysis Workflow

```mermaid
sequenceDiagram
    participant Trigger
    participant AIService
    participant FraudSystem
    participant XGBoost
    participant NLP
    participant Rules
    participant Database
    participant Alerts

    Trigger->>AIService: analyze_risk(claim_id)
    AIService->>Database: Fetch Claim Data
    Database-->>AIService: Claim + Policy + Documents
    
    AIService->>AIService: Prepare ML Features
    Note right of AIService: claim_amount, claim_ratio,<br/>days_to_report, etc.
    
    AIService->>FraudSystem: POST /api/claims/submit
    
    par Parallel ML Processing
        FraudSystem->>XGBoost: Predict Fraud Probability
        XGBoost-->>FraudSystem: fraud_prob, tabular_score (0-45)
        
        FraudSystem->>NLP: Analyze Documents (if uploaded)
        NLP-->>FraudSystem: document_score (0-35)
        
        FraudSystem->>Rules: Evaluate Business Rules
        Rules-->>FraudSystem: rules_score (0-20)
    end
    
    FraudSystem->>FraudSystem: Aggregate Scores
    Note right of FraudSystem: total = tabular + document + rules<br/>(max 100)
    
    FraudSystem->>FraudSystem: Classify Risk Level
    Note right of FraudSystem: Low: <40<br/>Medium: 40-59<br/>High: 60-79<br/>Critical: 80+
    
    FraudSystem-->>AIService: Analysis Result
    
    AIService->>Database: UPDATE Claim<br/>SET risk_score, risk_level, ai_analysis
    
    alt Risk Score >= 40
        AIService->>Alerts: generate_fraud_alert()
        Alerts->>Database: INSERT FraudAlert
        Alerts->>Database: INSERT Notification
    end
    
    AIService-->>Trigger: Analysis Complete
```

**Detailed Score Breakdown**:
```python
# Example claim analysis result
{
    "claim_id": "CLM-2026-001",
    "risk_score": 65.5,
    "risk_level": "High",
    
    "breakdown": {
        "tabular_score": 32.5,    # XGBoost: 72% fraud prob × 45
        "document_score": 18.0,    # NLP: 2 flagged documents
        "rules_score": 15.0        # Rules: 3 violations
    },
    
    "fraud_indicators": [
        "[Policy] New policy (2 months old) with high claim",
        "[Amount] Claim is 85% of policy limit",
        "[ML] XGBoost fraud probability: 72.2%",
        "[Document] Hospital Bill: suspicious patterns detected",
        "[Rule] Claim filed within 2 days of incident"
    ],
    
    "recommendation": "Flag for manual investigation",
    "confidence": 85.5,
    "processing_time_ms": 2345
}
```

---

## Document Processing Workflow

```mermaid
flowchart TD
    A[User Selects File] --> B[Choose Category]
    B --> C{Document Type?}
    
    C -->|Medical| C1[Medical Records]
    C -->|Financial| C2[Bills/Invoices]
    C -->|Legal| C3[Affidavits/Forms]
    C -->|Evidence| C4[Photos/Reports]
    
    C1 & C2 & C3 & C4 --> D[Upload File]
    
    D --> E[Frontend Validation]
    E --> F{Valid?}
    F -->|No| G[Show Error]
    G --> A
    
    F -->|Yes| H[POST /documents/upload]
    
    H --> I[Backend: Receive File]
    I --> J[Save to Database BLOB]
    J --> K[Create Document Record]
    
    K --> L{Admin Request<br/>Ingest to KB?}
    
    L -->|No| M[Document Uploaded]
    L -->|Yes| N[Knowledge Bridge Pipeline]
    
    N --> O[Extract PDF Text]
    O --> P[AI Section Discovery]
    P --> Q[Generate Embeddings]
    Q --> R[Store in ChromaDB]
    
    R --> S[Document Searchable]
    
    M & S --> T[Return Success]
    T --> U[Frontend: Show Success]
    
    U --> V{More Documents?}
    V -->|Yes| A
    V -->|No| W[Complete]
```

**OCR & Extraction Pipeline**:
```python
# Document processing steps
def process_document(document_id: int):
    # 1. Fetch document
    document = db.get(Document, document_id)
    
    # 2. Extract text (OCR)
    if document.file_type == DocumentType.PDF:
        text = extract_text_from_pdf(document.file_data)
    elif document.file_type in [DocumentType.JPG, DocumentType.PNG]:
        text = ocr_image(document.file_data)
    
    # 3. Field extraction (regex)
    extracted_fields = extract_fields(
        text,
        document.category
    )
    
    # 4. Cross-verification
    claim = db.get(Claim, document.claim_id)
    verification = cross_verify_fields(
        extracted_fields,
        claim_data=claim.to_dict()
    )
    
    # 5. Store OCR data
    document.ocr_text = text
    document.extracted_fields = extracted_fields
    document.verification_score = verification["verification_score"]
    
    db.commit()
    
    # 6. Trigger re-analysis if needed
    if verification["mismatches"]:
        reanalyze_claim(claim.id)
```

---

## Fraud Detection Workflow

```mermaid
flowchart TD
    Start[Claim Submitted] --> Check{Has Documents?}
    
    Check -->|No| Layer1[Layer 1: XGBoost Only]
    Check -->|Yes| Full[Full 3-Layer Analysis]
    
    Layer1 --> XGB[XGBoost Scoring]
    XGB --> XScore[Tabular Score: 0-45]
    
    Full --> Par{Parallel Processing}
    Par --> L1[Layer 1: XGBoost]
    Par --> L2[Layer 2: NLP]
    Par --> L3[Layer 3: Rules]
    
    L1 --> S1[Score: 0-45]
    L2 --> S2[Score: 0-35]
    L3 --> S3[Score: 0-20]
    
    XScore --> Agg[Aggregate Scores]
    S1 & S2 & S3 --> Agg
    
    Agg --> Total[Total Risk Score: 0-100]
    
    Total --> Classify{Classify Risk}
    
    Classify -->|0-39| Low[Risk Level: Low]
    Classify -->|40-59| Medium[Risk Level: Medium]
    Classify -->|60-79| High[Risk Level: High]
    Classify -->|80-100| Critical[Risk Level: Critical]
    
    Low --> NoAlert[No Fraud Alert]
    Medium & High & Critical --> GenAlert[Generate Fraud Alert]
    
    GenAlert --> Confidence[Calculate Confidence Score]
    Confidence --> AlertType[Determine Alert Type]
    
    AlertType --> Types{Pattern?}
    Types -->|Duplicate| T1[Duplicate Claims]
    Types -->|High Value| T2[High Value Anomaly]
    Types -->|Critical| T3[Critical Risk Pattern]
    Types -->|Document| T4[Documentation Issues]
    Types -->|Other| T5[General Risk Pattern]
    
    T1 & T2 & T3 & T4 & T5 --> SaveAlert[Insert FraudAlert]
    SaveAlert --> Notify[Create Notification]
    
    NoAlert & Notify --> Update[Update Claim Status]
    Update --> End[Analysis Complete]
```

**Alert Generation Logic**:
```python
# Fraud alert generation with confidence scoring
async def generate_fraud_alert(
    db: AsyncSession,
    claim: Claim,
    analysis: dict
) -> Optional[FraudAlert]:
    risk_score = analysis.get("risk_score", 0)
    
    # Threshold check
    if risk_score < 40:
        return None  # No alert for low-risk claims
    
    # Calculate confidence (0-100%)
    confidence = (risk_score / 100) * 70  # Base 70% from risk score
    
    # Add points for fraud indicators
    indicators = analysis.get("fraud_indicators", [])
    confidence += min(len(indicators) * 4, 20)
    
    # Add points for high-value claims
    if float(claim.amount) > 500000:
        confidence += 10
    elif float(claim.amount) > 200000:
        confidence += 5
    
    confidence = min(confidence, 100)
    
    # Determine alert type
    if risk_score >= 80:
        alert_type = "Critical Risk Pattern"
    elif "duplicate" in " ".join(indicators).lower():
        alert_type = "Duplicate Claims"
    elif "high value" in " ".join(indicators).lower():
        alert_type = "High Value Anomaly"
    else:
        alert_type = "Risk Pattern"
    
    # Create alert
    alert = FraudAlert(
        claim_id=claim.id,
        alert_type=alert_type,
        severity_score=Decimal(str(risk_score)),
        confidence_score=Decimal(str(confidence)),
        description=f"Claim {claim.id}: {analysis.get('recommendation')}",
        is_resolved=False,
        detected_at=datetime.utcnow()
    )
    
    db.add(alert)
    await db.commit()
    
    return alert
```

---

## RAG Chatbot Interaction

```mermaid
sequenceDiagram
    actor User
    participant Copilot
    participant AIRouter
    participant RAGService
    participant ChromaDB
    participant LLMService
    participant OpenRouter

    User->>Copilot: Type Question in Chat
    Note right of User: "What is covered under<br/>my health policy?"
    
    Copilot->>Copilot: Capture Context
    Note right of Copilot: user_id, active_tab (Health),<br/>policy_number
    
    Copilot->>AIRouter: POST /ai/copilot/chat
    Note right of Copilot: {message, active_category,<br/>policy_number}
    
    AIRouter->>AIRouter: Build RAG Filters
    Note right of AIRouter: user_id (privacy)<br/>policy_number<br/>category: Medical
    
    AIRouter->>RAGService: retrieve_context(query, filters)
    
    RAGService->>RAGService: Validate User Scope
    Note right of RAGService: Security check: user_id present?
    
    RAGService->>RAGService: Generate Query Embedding
    Note right of RAGService: Sentence Transformers<br/>384 dimensions
    
    RAGService->>ChromaDB: Semantic Search
    Note right of ChromaDB: Filter: user_id, policy_number<br/>Top 5 results
    
    ChromaDB-->>RAGService: Retrieved Chunks + Metadata
    Note right of ChromaDB: Source docs, sections,<br/>relevance scores
    
    RAGService->>RAGService: Build Context String
    RAGService-->>AIRouter: {context_text, sources}
    
    AIRouter->>LLMService: generate_answer(query, context)
    
    LLMService->>LLMService: Build Prompt
    Note right of LLMService: System: "Insurance assistant"<br/>Context: [Retrieved text]<br/>Query: User question
    
    LLMService->>OpenRouter: Chat Completion Request
    Note right of OpenRouter: Model: Gemini 2.0 Flash<br/>Temperature: 0.4<br/>Max tokens: 1024
    
    OpenRouter-->>LLMService: Generated Response
    
    LLMService-->>AIRouter: Answer Text
    
    AIRouter-->>Copilot: {response, sources, rag_context_used}
    
    Copilot->>Copilot: Format Message
    Note right of Copilot: Show answer + source citations
    
    Copilot-->>User: Display Answer with Sources
```

**Example Interaction**:
```
User: "What is covered under my health policy?"

[RAG Retrieval]
- Retrieved 3 chunks from "Health_Shield_H-500.pdf"
- Relevance: 89%, 85%, 78%

[LLM Response]
"Based on your Health Shield H-500 policy, you are covered for:

1. **Hospitalization expenses** up to ₹5,00,000
2. **Pre and post-hospitalization** (60 days before/after)
3. **Daycare procedures** (no hospitalization required)
4. **Ambulance charges** up to ₹5,000 per claim
5. **Organ donor expenses**

Please note that pre-existing diseases are covered after a waiting 
period of 2-4 years depending on the condition.

Sources:
• Health_Shield_H-500.pdf - Coverage Details (89% relevant)
• Health_Shield_H-500.pdf - Inclusions List (85% relevant)"
```

---

## Admin Review Workflow

```mermaid
flowchart TD
    A[Admin Logs In] --> B[Navigate to Admin Dashboard]
    B --> C[View All Claims]
    
    C --> D{Filter Claims}
    D -->|Status| F1[Flagged Claims]
    D -->|Risk Level| F2[High-Risk Claims]
    D -->|Date Range| F3[Recent Claims]
    D -->|User| F4[Specific User Claims]
    
    F1 & F2 & F3 & F4 --> E[Display Filtered List]
    
    E --> G[Select Claim for Review]
    G --> H[View Claim Details]
    
    H --> I{Review Components}
    I -->|Basic Info| I1[Amount, Date, Description]
    I -->|AI Analysis| I2[Risk Score, Fraud Indicators]
    I -->|Documents| I3[View Uploaded Documents]
    I -->|Fraud Alerts| I4[View Active Alerts]
    
    I1 & I2 & I3 & I4 --> J{Decision?}
    
    J -->|Approve| K1[PATCH /claims/{id}/status]
    J -->|Reject| K2[PATCH /claims/{id}/status]
    J -->|Need More Info| K3[Request Additional Documents]
    J -->|Flag for Investigation| K4[Escalate to Fraud Team]
    
    K1 --> L1[SET status = 'Approved']
    K2 --> L2[SET status = 'Rejected']
    K3 --> L3[Send Document Request]
    K4 --> L4[Create Investigation Ticket]
    
    L1 & L2 & L3 & L4 --> M[Update Database]
    M --> N[Generate Notification]
    N --> O[Send Email to User]
    
    O --> P{Resolve Fraud Alert?}
    P -->|Yes| Q[UPDATE fraud_alerts<br/>SET is_resolved = TRUE]
    P -->|No| R[Keep Alert Active]
    
    Q & R --> S[Return to Claims List]
    S --> T{Review More?}
    T -->|Yes| C
    T -->|No| U[Admin Dashboard]
```

**Admin Actions API**:
```python
@router.patch("/claims/{claim_id}/status")
async def update_claim_status(
    claim_id: str,
    status_update: ClaimStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Admin-only endpoint
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(403, "Admin privileges required")
    
    # Fetch claim
    result = await db.execute(
        select(Claim).where(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(404, "Claim not found")
    
    # Update status
    old_status = claim.status
    claim.status = status_update.status
    claim.admin_notes = status_update.admin_notes
    claim.updated_at = datetime.utcnow()
    
    await db.commit()
    
    # Create notification
    notification = Notification(
        user_id=claim.user_id,
        type="claim_update",
        title=f"Claim {claim.id} Status Updated",
        message=f"Your claim status changed from {old_status} to {status_update.status}",
        severity=Severity.HIGH if status_update.status == ClaimStatus.REJECTED else Severity.MEDIUM
    )
    db.add(notification)
    await db.commit()
    
    return {"message": "Status updated successfully"}
```

---

## Notification Workflow

```mermaid
flowchart TD
    A[Event Occurs] --> B{Event Type?}
    
    B -->|Claim Created| E1[Claim Submitted]
    B -->|Status Change| E2[Status Updated]
    B -->|Fraud Alert| E3[High Risk Detected]
    B -->|Document Upload| E4[Document Received]
    B -->|Policy Expiry| E5[Policy Expiring Soon]
    
    E1 & E2 & E3 & E4 & E5 --> C[Create Notification]
    
    C --> D[INSERT into notifications table]
    D --> F{User Preferences?}
    
    F -->|Enabled| G[Send Notification]
    F -->|Disabled| H[Store Only]
    
    G --> I{Delivery Method}
    I -->|In-App| J1[Show in UI]
    I -->|Email| J2[Send Email]
    I -->|Push| J3[Push Notification Future]
    
    J1 & J2 & J3 --> K[Mark as Sent]
    
    H & K --> L[Frontend Polling]
    L --> M[GET /notifications/]
    M --> N[Display Unread Count]
    
    N --> O{User Action}
    O -->|Click Notification| P[Mark as Read]
    O -->|Clear All| Q[DELETE notifications]
    
    P --> R[PATCH /notifications/{id}/read]
    Q --> S[DELETE /notifications/clear]
    
    R & S --> T[Update Database]
    T --> U[Refresh UI]
```

**Notification Types**:
```python
class NotificationType:
    CLAIM_SUBMITTED = "claim_submitted"
    CLAIM_APPROVED = "claim_approved"
    CLAIM_REJECTED = "claim_rejected"
    CLAIM_FLAGGED = "claim_flagged"
    DOCUMENT_REQUEST = "document_request"
    FRAUD_ALERT = "fraud_alert"
    POLICY_EXPIRY = "policy_expiry"
    PAYMENT_DUE = "payment_due"

# Notification creation
async def create_notification(
    db: AsyncSession,
    user_id: str,
    notif_type: str,
    title: str,
    message: str,
    severity: Severity = Severity.MEDIUM
):
    notification = Notification(
        user_id=user_id,
        type=notif_type,
        title=title,
        message=message,
        severity=severity,
        is_read=False,
        created_at=datetime.utcnow()
    )
    
    db.add(notification)
    await db.commit()
    
    # Also send email if user has notifications enabled
    user = await db.get(User, user_id)
    if user.notifications_enabled:
        await send_email(user.email, title, message)
```

---

## End-to-End Example: Complete Claim Journey

```
Day 1, 10:00 AM - User registers account
    → Database: User created with role=User
    → Email: Welcome email sent
    
Day 1, 10:05 AM - User purchases Health policy
    → Database: Policy created (H-500-2026-001)
    → Status: Active
    → Email: Policy document sent
    
Day 15, 09:00 AM - User hospitalized for surgery
    → (Real-world event)
    
Day 17, 02:00 PM - User files claim
    → Frontend: Claim form submitted
    → Backend: Claim created (CLM-2026-001)
    → Status: New, risk_score: 0
    → Notification: "Claim submitted successfully"
    
Day 17, 02:00 PM - Background AI analysis triggered
    → Fraud System: 3-layer analysis
    → XGBoost: 32.5/45 (fraud_prob: 72%)
    → NLP: 0/35 (no documents yet)
    → Rules: 15/20 (new policy + high claim ratio)
    → Total: 47.5/100 → Risk Level: Medium
    → Database: Claim updated with risk_score
    → Notification: "Claim under review"
    
Day 17, 03:00 PM - User uploads medical documents
    → Document 1: Hospital Bill (PDF)
    → Document 2: Discharge Summary (PDF)
    → Document 3: Lab Reports (PDF)
    → OCR: Text extracted from all documents
    → Field Extraction: Names, dates, amounts parsed
    → Cross-Verification: Mismatches detected
    
Day 17, 03:05 PM - Re-analysis with documents
    → XGBoost: 32.5/45 (unchanged)
    → NLP: 18/35 (documents flagged)
    → Rules: 15/20 (unchanged)
    → Total: 65.5/100 → Risk Level: High
    → Fraud Alert: Created with 85% confidence
    → Database: Fraud alert inserted
    → Notification: "Additional verification required"
    
Day 18, 10:00 AM - Admin reviews claim
    → Admin Dashboard: View claim details
    → Review: AI analysis, documents, fraud alerts
    → Decision: Approve (documents verified manually)
    → Action: PATCH /claims/CLM-2026-001/status
    → Database: Status → Approved
    → Notification: "Claim approved! ₹50,000"
    → Email: Payment details sent
    
Day 20, 11:00 AM - Payment processed
    → Status: Approved → Paid
    → Notification: "Payment of ₹50,000 processed"
    → Claim journey complete ✓
```

---

**Workflow Documentation Status**: ✅ Complete  
**Last Updated**: February 16, 2026  
**Covers**: All major user and system workflows  

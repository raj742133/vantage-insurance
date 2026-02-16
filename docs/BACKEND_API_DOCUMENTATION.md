# 🔌 Backend API Documentation - Vantage Insurance Platform

## Table of Contents
1. [API Overview](#api-overview)
2. [Authentication APIs](#authentication-apis)
3. [Claims Management APIs](#claims-management-apis)
4. [AI & Risk Analysis APIs](#ai--risk-analysis-apis)
5. [Document Management APIs](#document-management-apis)
6. [Policy Management APIs](#policy-management-apis)
7. [Fraud Detection APIs](#fraud-detection-apis)
8. [Notification APIs](#notification-apis)
9. [Error Handling](#error-handling)

---

## API Overview

### Base URL
```
Development: http://localhost:8000
Production: https://api.vantage-insurance.com
```

### Authentication
All protected endpoints require a JWT token in the `Authorization` header:
```
Authorization: Bearer <jwt_token>
```

### API Documentation
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

### Common Response Format

```json
{
  "id": "string",
  "created_at": "2026-02-16T10:30:00Z",
  "updated_at": "2026-02-16T10:30:00Z",
  ...
}
```

### HTTP Status Codes

| Code | Meaning | Usage |
|------|---------|-------|
| 200 | OK | Successful GET/PATCH/DELETE |
| 201 | Created | Successful POST |
| 400 | Bad Request | Invalid input data |
| 401 | Unauthorized | Missing/invalid token |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource doesn't exist |
| 422 | Unprocessable Entity | Validation error |
| 500 | Internal Server Error | Server-side error |

---

## Authentication APIs

### Register New User

```http
POST /auth/register
Content-Type: application/json
```

**Request Body:**
```json
{
  "name": "John Doe",
  "email": "john.doe@example.com",
  "password": "SecurePassword123!",
  "role": "User"
}
```

**Response (201):**
```json
{
  "id": "usr_abc123",
  "name": "John Doe",
  "email": "john.doe@example.com",
  "role": "User",
  "avatar": null,
  "notifications_enabled": true,
  "is_2fa_enabled": false,
  "created_at": "2026-02-16T10:30:00Z"
}
```

---

### Login

```http
POST /auth/login
Content-Type: application/x-www-form-urlencoded
```

**Request Body:**
```
username=john.doe@example.com
password=SecurePassword123!
totp_code=123456  # Optional: if 2FA enabled
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": "usr_abc123",
    "name": "John Doe",
    "email": "john.doe@example.com",
    "role": "User",
    "avatar": null,
    "notifications_enabled": true,
    "is_2fa_enabled": false
  }
}
```

---

### Get Current User

```http
GET /me
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "id": "usr_abc123",
  "name": "John Doe",
  "email": "john.doe@example.com",
  "role": "User",
  "avatar": "https://example.com/avatar.jpg",
  "notifications_enabled": true,
  "is_2fa_enabled": true,
  "created_at": "2026-02-16T10:30:00Z"
}
```

---

### Update Current User

```http
PATCH /me
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "name": "John Updated Doe",
  "avatar": "https://example.com/new-avatar.jpg",
  "notifications_enabled": false
}
```

**Response (200):**
```json
{
  "id": "usr_abc123",
  "name": "John Updated Doe",
  "email": "john.doe@example.com",
  "role": "User",
  "avatar": "https://example.com/new-avatar.jpg",
  "notifications_enabled": false
}
```

---

### Setup 2FA

```http
POST /auth/2fa/setup
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "secret": "JBSWY3DPEHPK3PXP",
  "qr_code_uri": "otpauth://totp/Vantage:john.doe@example.com?secret=JBSWY3DPEHPK3PXP&issuer=Vantage",
  "manual_entry_key": "JBSWY3DPEHPK3PXP"
}
```

---

### Verify & Enable 2FA

```http
POST /auth/2fa/verify
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "totp_code": "123456"
}
```

**Response (200):**
```json
{
  "message": "2FA enabled successfully",
  "enabled": true
}
```

---

## Claims Management APIs

### Create New Claim

```http
POST /claims/create
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "policy_number": "H-500-2026-001",
  "claim_type": "Health",
  "amount": 50000.00,
  "description": "Hospital admission for surgery",
  "incident_date": "2026-02-15"
}
```

**Response (201):**
```json
{
  "id": "CLM-2026-001",
  "policy_number": "H-500-2026-001",
  "user_id": "usr_abc123",
  "claim_type": "Health",
  "amount": 50000.00,
  "status": "New",
  "risk_score": 0.0,
  "risk_level": "Low",
  "description": "Hospital admission for surgery",
  "incident_date": "2026-02-15",
  "created_at": "2026-02-16T10:30:00Z",
  "updated_at": "2026-02-16T10:30:00Z",
  "ai_analysis": null
}
```

---

### Get All Claims (User)

```http
GET /claims/
Authorization: Bearer <token>
```

**Query Parameters:**
- `claim_type` (optional): Filter by type (Vehicle, Health, Life, Property)
- `status` (optional): Filter by status (New, In Review, Approved, etc.)

**Response (200):**
```json
[
  {
    "id": "CLM-2026-001",
    "policy_number": "H-500-2026-001",
    "claim_type": "Health",
    "amount": 50000.00,
    "status": "In Review",
    "risk_score": 35.5,
    "risk_level": "Low",
    "incident_date": "2026-02-15",
    "created_at": "2026-02-16T10:30:00Z"
  }
]
```

---

### Get All Claims (Admin)

```http
GET /claims/admin/all
Authorization: Bearer <token>
Requires: Admin role
```

**Response (200):**
```json
[
  {
    "id": "CLM-2026-001",
    "policy_number": "H-500-2026-001",
    "user_id": "usr_abc123",
    "user_email": "john.doe@example.com",
    "claim_type": "Health",
    "amount": 50000.00,
    "status": "In Review",
    "risk_score": 35.5,
    "risk_level": "Low",
    "created_at": "2026-02-16T10:30:00Z"
  }
]
```

---

### Get Single Claim

```http
GET /claims/{claim_id}
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "id": "CLM-2026-001",
  "policy_number": "H-500-2026-001",
  "user_id": "usr_abc123",
  "claim_type": "Health",
  "amount": 50000.00,
  "status": "In Review",
  "risk_score": 35.5,
  "risk_level": "Low",
  "description": "Hospital admission for surgery",
  "incident_date": "2026-02-15",
  "created_at": "2026-02-16T10:30:00Z",
  "updated_at": "2026-02-16T10:35:00Z",
  "ai_analysis": {
    "reasoning": "Low risk based on...",
    "fraud_indicators": [],
    "recommendation": "Approve"
  }
}
```

---

### Update Claim Status

```http
PATCH /claims/{claim_id}/status
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "status": "Approved",
  "admin_notes": "Verified all documents"
}
```

**Response (200):**
```json
{
  "id": "CLM-2026-001",
  "status": "Approved",
  "updated_at": "2026-02-16T11:00:00Z"
}
```

---

### Delete Claim

```http
DELETE /claims/{claim_id}
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "message": "Claim CLM-2026-001 deleted successfully"
}
```

---

## AI & Risk Analysis APIs

### Analyze Claim Risk (Full Analysis)

```http
POST /ai/analyze
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "claim_id": "CLM-2026-001"
}
```

**Response (200):**
```json
{
  "claim_id": "CLM-2026-001",
  "risk_score": 65.5,
  "risk_level": "High",
  "reasoning": "High risk due to claim amount exceeding 80% of policy coverage...",
  "fraud_indicators": [
    "[Policy] New policy (2 months old) with high claim",
    "[Amount] Claim is 85% of policy limit",
    "[ML] XGBoost fraud probability: 68.5%"
  ],
  "recommendation": "Flag for manual review",
  "processing_time_ms": 2345,
  "analysis_breakdown": {
    "tabular_score": 32.5,
    "document_score": 18.0,
    "rules_score": 15.0
  }
}
```

---

### Quick Risk Score

```http
POST /ai/quick-score
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "claim_id": "CLM-2026-001"
}
```

**Response (200):**
```json
{
  "claim_id": "CLM-2026-001",
  "risk_score": 42.0,
  "risk_level": "Medium",
  "estimated": true,
  "processing_time_ms": 156
}
```

---

### AI Copilot Chat

```http
POST /ai/copilot/chat
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "message": "What is covered under my health policy?",
  "active_category": "Health",
  "policy_number": "H-500-2026-001",
  "claim_id": null
}
```

**Response (200):**
```json
{
  "response": "Based on your Health Shield H-500 policy, you are covered for:\n\n1. Hospitalization expenses up to ₹5,00,000\n2. Pre and post-hospitalization (60 days)\n3. Daycare procedures...",
  "sources": [
    {
      "document": "Health_Shield_H-500.pdf",
      "section": "Coverage Details",
      "relevance": 0.89
    }
  ],
  "rag_context_used": true,
  "context_documents": 3
}
```

---

## Document Management APIs

### Upload Document

```http
POST /documents/upload
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

**Form Data:**
```
file: <binary>
claim_id: CLM-2026-001
category: Medical
```

**Response (201):**
```json
{
  "id": 123,
  "name": "medical_report.pdf",
  "claim_id": "CLM-2026-001",
  "user_id": "usr_abc123",
  "policy_number": "H-500-2026-001",
  "category": "Medical",
  "file_type": "PDF",
  "file_size_bytes": 245760,
  "uploaded_at": "2026-02-16T10:30:00Z",
  "ingestion_status": "pending"
}
```

---

### Get Documents for Claim

```http
GET /documents/claim/{claim_id}
Authorization: Bearer <token>
```

**Response (200):**
```json
[
  {
    "id": 123,
    "name": "medical_report.pdf",
    "claim_id": "CLM-2026-001",
    "category": "Medical",
    "file_type": "PDF",
    "uploaded_at": "2026-02-16T10:30:00Z"
  },
  {
    "id": 124,
    "name": "hospital_bill.pdf",
    "claim_id": "CLM-2026-001",
    "category": "Financial",
    "file_type": "PDF",
    "uploaded_at": "2026-02-16T10:32:00Z"
  }
]
```

---

### Download Document

```http
GET /documents/{document_id}/download
Authorization: Bearer <token>
```

**Response (200):**
```
Content-Type: application/pdf
Content-Disposition: attachment; filename="medical_report.pdf"

<binary PDF data>
```

---

### Search Documents (RAG)

```http
POST /documents/search
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "query": "What was the admission date?",
  "claim_id": "CLM-2026-001",
  "n_results": 5
}
```

**Response (200):**
```json
{
  "query": "What was the admission date?",
  "results": [
    {
      "document_name": "medical_report.pdf",
      "chunk": "Patient admitted on February 10, 2026 at 14:30 hours...",
      "relevance": 0.92,
      "metadata": {
        "section_type": "Admission Details",
        "page": 1
      }
    }
  ],
  "context_used": true
}
```

---

### Ingest Document to Knowledge Base

```http
POST /documents/{document_id}/ingest
Authorization: Bearer <token>
Requires: Admin role
```

**Response (200):**
```json
{
  "document_id": 123,
  "status": "success",
  "chunks_created": 15,
  "ingestion_time_ms": 8450
}
```

---

## Policy Management APIs

### Create Policy

```http
POST /policies/create
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "category": "Health",
  "product_name": "Health shield H-500",
  "start_date": "2026-01-01",
  "end_date": "2027-01-01",
  "premium_amount": 12000.00,
  "coverage_amount": 500000.00
}
```

**Response (201):**
```json
{
  "policy_number": "H-500-2026-001",
  "user_id": "usr_abc123",
  "category": "Health",
  "product_name": "Health Shield H-500",
  "start_date": "2026-01-01",
  "end_date": "2027-01-01",
  "premium_amount": 12000.00,
  "coverage_amount": 500000.00,
  "status": "Active",
  "created_at": "2026-02-16T10:30:00Z"
}
```

---

### Get All Policies (User)

```http
GET /policies/
Authorization: Bearer <token>
```

**Response (200):**
```json
[
  {
    "policy_number": "H-500-2026-001",
    "category": "Health",
    "product_name": "Health Shield H-500",
    "start_date": "2026-01-01",
    "end_date": "2027-01-01",
    "premium_amount": 12000.00,
    "coverage_amount": 500000.00,
    "status": "Active"
  }
]
```

---

### Get Single Policy

```http
GET /policies/{policy_number}
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "policy_number": "H-500-2026-001",
  "user_id": "usr_abc123",
  "category": "Health",
  "product_name": "Health Shield H-500",
  "start_date": "2026-01-01",
  "end_date": "2027-01-01",
  "premium_amount": 12000.00,
  "coverage_amount": 500000.00,
  "status": "Active",
  "created_at": "2026-02-16T10:30:00Z",
  "claims": [
    {
      "id": "CLM-2026-001",
      "amount": 50000.00,
      "status": "In Review"
    }
  ]
}
```

---

## Fraud Detection APIs

### Get Fraud Alerts

```http
GET /fraud/alerts
Authorization: Bearer <token>
Requires: Admin role
```

**Response (200):**
```json
[
  {
    "id": 1,
    "claim_id": "CLM-2026-001",
    "alert_type": "High Value Claim",
    "severity_score": 75.5,
    "confidence_score": 85.0,
    "description": "Claim amount ₹50,000 exceeds 85% of policy coverage",
    "is_resolved": false,
    "detected_at": "2026-02-16T10:35:00Z"
  }
]
```

---

### Get Fraud Trends

```http
GET /fraud/trends
Authorization: Bearer <token>
Requires: Admin role
```

**Query Parameters:**
- `months` (optional): Number of months (default: 6)

**Response (200):**
```json
[
  {
    "month": "2026-02",
    "detected": 15,
    "prevented": 12
  },
  {
    "month": "2026-01",
    "detected": 18,
    "prevented": 14
  }
]
```

---

### Get Alert Categories

```http
GET /fraud/alert-categories
Authorization: Bearer <token>
Requires: Admin role
```

**Response (200):**
```json
{
  "categories": {
    "Duplicate Claims": 3,
    "High Value Anomaly": 8,
    "Critical Risk Pattern": 5,
    "Documentation Issues": 2,
    "IP Anomalies": 1,
    "Velocity Check": 4
  },
  "total": 23
}
```

---

## Notification APIs

### Get User Notifications

```http
GET /notifications/
Authorization: Bearer <token>
```

**Query Parameters:**
- `is_read` (optional): Filter by read status (true/false)
- `limit` (optional): Max results (default: 50)

**Response (200):**
```json
[
  {
    "id": 1,
    "user_id": "usr_abc123",
    "type": "claim_update",
    "title": "Claim Status Updated",
    "message": "Your claim CLM-2026-001 is now In Review",
    "severity": "Medium",
    "is_read": false,
    "created_at": "2026-02-16T10:35:00Z"
  }
]
```

---

### Mark Notification as Read

```http
PATCH /notifications/{notification_id}/read
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "id": 1,
  "is_read": true,
  "updated_at": "2026-02-16T11:00:00Z"
}
```

---

### Clear All Notifications

```http
DELETE /notifications/clear
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "message": "All notifications cleared",
  "count": 5
}
```

---

## Error Handling

### Error Response Format

```json
{
  "detail": "Error message here",
  "error_code": "ERROR_CODE",
  "timestamp": "2026-02-16T10:30:00Z"
}
```

### Common Errors

#### 401 Unauthorized
```json
{
  "detail": "Could not validate credentials"
}
```

#### 403 Forbidden
```json
{
  "detail": "Admin privileges required"
}
```

#### 404 Not Found
```json
{
  "detail": "Claim CLM-2026-999 not found"
}
```

#### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["body", "amount"],
      "msg": "ensure this value is greater than 0",
      "type": "value_error.number.not_gt"
    }
  ]
}
```

---

## Rate Limiting (Future)

Planned rate limits:
- Authentication: 5 requests per minute
- General APIs: 100 requests per minute
- AI Analysis: 10 requests per minute
- File Upload: 20 requests per hour

---

**API Version**: 1.0.0  
**Last Updated**: February 16, 2026  
**Base Framework**: FastAPI 0.109.0+  
**Authentication**: JWT (HS256)  

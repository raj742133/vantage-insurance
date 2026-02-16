# Database Documentation

## Table of Contents
1. [Overview](#overview)
2. [Database Configuration](#database-configuration)
3. [Database Schema](#database-schema)
4. [Entity Relationships](#entity-relationships)
5. [Database Setup Instructions](#database-setup-instructions)
6. [Migration Guide](#migration-guide)
7. [Data Types & Enums](#data-types--enums)
8. [Best Practices](#best-practices)

---

## Overview

The Vantage Insurance Platform uses **SQLite** with asynchronous support (`aiosqlite`) for development, with the capability to switch to PostgreSQL for production. The database is managed using **SQLAlchemy ORM** with **Alembic** for migrations.

### Technology Stack
- **Database**: SQLite (Development) / PostgreSQL (Production capable)
- **ORM**: SQLAlchemy (Async)
- **Migration Tool**: Alembic
- **Python Driver**: aiosqlite (SQLite), asyncpg (PostgreSQL)

### Database File Location
- **Development**: `./vantage.db` (SQLite file in server root)

---

## Database Configuration

### Configuration File
**File**: `server/database.py`

```python
DATABASE_URL = "sqlite+aiosqlite:///./vantage.db"
```

### Key Components

#### 1. Async Engine
```python
engine = create_async_engine(
    DATABASE_URL,
    echo=True,  # Set to False in production
    future=True,
)
```

#### 2. Session Factory
```python
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
```

#### 3. Dependency Injection
```python
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provides database session for FastAPI routes"""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

---

## Database Schema

### Core Tables

#### 1. **Users** (`users`)
Stores user authentication and profile information.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | String (UUID) | PRIMARY KEY | Unique user identifier |
| `name` | String | NOT NULL | Full name of the user |
| `email` | String | UNIQUE, NOT NULL, INDEXED | User's email address |
| `role` | Enum(UserRole) | NOT NULL | Admin or User role |
| `password_hash` | String | NOT NULL | Bcrypt hashed password |
| `avatar` | String | NULLABLE | URL to user's avatar |
| `notifications_enabled` | Boolean | DEFAULT TRUE | Push notification preference |
| `is_2fa_enabled` | Boolean | DEFAULT FALSE | Two-factor authentication status |
| `two_factor_secret` | String | NULLABLE | TOTP secret for 2FA |
| `created_at` | DateTime | DEFAULT NOW | Record creation timestamp |
| `updated_at` | DateTime | AUTO UPDATE | Last update timestamp |

**Relationships**:
- One-to-Many with `policies` (user can have multiple policies)
- One-to-Many with `assigned_claims` (user can be assigned multiple claims)

---

#### 2. **Policies** (`policies`)
Insurance policies owned by users.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | String (UUID) | PRIMARY KEY | Unique policy identifier |
| `policy_number` | String | UNIQUE, NOT NULL, INDEXED | Human-readable policy number |
| `user_id` | String | FOREIGN KEY → users.id | Policy owner |
| `category` | Enum(PolicyCategory) | NOT NULL | Life, Health, Vehicle, Property, Travel |
| `title` | String | NOT NULL | Policy title/name |
| `coverage_amount` | Numeric(12,2) | NOT NULL | Maximum coverage in currency |
| `premium` | Numeric(10,2) | NOT NULL | Premium amount |
| `expiry_date` | Date | NOT NULL | Policy expiration date |
| `status` | Enum(PolicyStatus) | DEFAULT 'Active' | Active, Expired, Pending, Cancelled |
| `features` | JSON | NULLABLE | Array of feature strings |
| `created_at` | DateTime | DEFAULT NOW | Record creation timestamp |
| `updated_at` | DateTime | AUTO UPDATE | Last update timestamp |

**Relationships**:
- Many-to-One with `users` (belongs to one user)
- One-to-Many with `claims` (can have multiple claims)

---

#### 3. **Claims** (`claims`)
Insurance claim submissions and processing.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | String | PRIMARY KEY | Claim ID (e.g., CLM-2024-001) |
| `policy_number` | String | FOREIGN KEY → policies.policy_number | Associated policy |
| `claimant_name` | String | NOT NULL | Name of claimant |
| `type` | String | NOT NULL | Claim type (matches policy category) |
| `amount` | Numeric(12,2) | NOT NULL | Claim amount requested |
| `status` | Enum(ClaimStatus) | DEFAULT 'New' | New, In Review, Approved, Rejected, Flagged, Paid |
| `risk_score` | Integer | DEFAULT 0 | Fraud detection score (0-100) |
| `risk_level` | Enum(RiskLevel) | DEFAULT 'Low' | Low, Medium, High, Critical |
| `submission_date` | DateTime | DEFAULT NOW | When claim was submitted |
| `description` | Text | NOT NULL | Claim description |
| `assignee_id` | String | FOREIGN KEY → users.id, NULLABLE | Assigned adjuster |
| `assignment_note` | Text | NULLABLE | Notes about assignment |
| `ip_address` | String | NULLABLE | Submitter's IP address |
| `phone_number` | String | NULLABLE | Contact phone number |
| `device_fingerprint` | String | NULLABLE | Device fingerprint for fraud detection |
| `polymorphic_data` | JSON | NULLABLE | Type-specific data (vehicle/health/life/property info) |
| `ai_analysis` | JSON | NULLABLE | AI fraud analysis results |
| `created_at` | DateTime | DEFAULT NOW | Record creation timestamp |
| `updated_at` | DateTime | AUTO UPDATE | Last update timestamp |

**Polymorphic Data Structure**:
- **Vehicle Claims**: `vehicleInfo` (makeModel, regNumber, VIN, odometer, police report details)
- **Health Claims**: `healthInfo` (patient details, hospital info, diagnosis, treatment)
- **Life Claims**: `lifeInfo` (deceased details, nominee information, beneficiary)
- **Property Claims**: `propertyInfo` (address, incident type, damage location)
- **Itemized Losses**: `itemizedLoss` (array of items and costs)

**AI Analysis Structure**:
```json
{
  "score": 85,
  "reasoning": "High risk indicators detected",
  "recommendations": ["Verify documentation", "Cross-check with database"]
}
```

**Relationships**:
- Many-to-One with `policies` (belongs to one policy)
- Many-to-One with `users` (assigned to one user)
- One-to-Many with `documents` (can have multiple documents)

---

#### 4. **Documents** (`documents`)
Files and documents attached to claims.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | String (UUID) | PRIMARY KEY | Unique document identifier |
| `claim_id` | String | FOREIGN KEY → claims.id, NULLABLE | Associated claim (null for base policies) |
| `name` | String | NOT NULL | Original filename |
| `type` | Enum(DocumentType) | NOT NULL | PDF, DOCX, JPG, PNG |
| `url` | String | NOT NULL, DEFAULT "" | File path or URL |
| `size` | String | NOT NULL | Human-readable size (e.g., "2.3 MB") |
| `file_size_bytes` | Integer | NULLABLE | Actual size in bytes |
| `file_data` | LargeBinary | NULLABLE | Binary blob for stored files |
| `content_type` | String | NULLABLE | MIME type (e.g., application/pdf) |
| `date` | DateTime | DEFAULT NOW | Upload date |
| `summary` | Text | NULLABLE | AI-generated document summary |
| `category` | Enum(DocumentCategory) | NULLABLE | Legal, Evidence, Medical, Financial, Other |
| `extracted_entities` | JSON | NULLABLE | Key-value pairs extracted by AI |
| `user_id` | String | FOREIGN KEY → users.id, NULLABLE | Document uploader |
| `user_email` | String | NULLABLE | Uploader's email (for quick access) |
| `policy_number` | String | FOREIGN KEY → policies.policy_number, NULLABLE | Associated policy |
| `created_at` | DateTime | DEFAULT NOW | Record creation timestamp |
| `updated_at` | DateTime | AUTO UPDATE | Last update timestamp |

**Relationships**:
- Many-to-One with `claims` (belongs to one claim, or independent)
- Many-to-One with `users` (uploaded by one user)
- Many-to-One with `policies` (associated with one policy)

---

#### 5. **Fraud Alerts** (`fraud_alerts`)
System-generated fraud detection alerts.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | String (UUID) | PRIMARY KEY | Unique alert identifier |
| `severity` | Enum(Severity) | NOT NULL | High, Medium, Low |
| `type` | String | NOT NULL | Type of fraud detected |
| `description` | Text | NOT NULL | Detailed alert description |
| `confidence_score` | Numeric(5,2) | DEFAULT 0 | Confidence percentage (0-100) |
| `related_claims` | JSON | NOT NULL | Array of related claim IDs |
| `date` | DateTime | DEFAULT NOW | Alert generation date |
| `created_at` | DateTime | DEFAULT NOW | Record creation timestamp |
| `updated_at` | DateTime | AUTO UPDATE | Last update timestamp |

**No direct relationships** (uses JSON references to claims)

---

#### 6. **User Notifications** (`user_notifications`)
Real-time notifications for claim status updates.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | String (UUID) | PRIMARY KEY | Unique notification identifier |
| `user_id` | String | FOREIGN KEY → users.id | Recipient user |
| `claim_id` | String | FOREIGN KEY → claims.id | Related claim |
| `message` | Text | NOT NULL | Notification message |
| `is_read` | Boolean | DEFAULT FALSE | Read/unread status |
| `created_at` | DateTime | DEFAULT NOW | Notification timestamp |

**Relationships**:
- Many-to-One with `users` (sent to one user)
- Many-to-One with `claims` (related to one claim)

---

## Entity Relationships

### Entity Relationship Diagram (ERD)

```
┌──────────────┐
│    Users     │
│ (id, email)  │
└──────┬───────┘
       │
       │ 1:N
       ▼
┌──────────────┐         ┌──────────────────┐
│   Policies   │         │  User            │
│ (policy_num) │         │  Notifications   │
└──────┬───────┘         └────────┬─────────┘
       │                          │
       │ 1:N                      │ N:1
       ▼                          │
┌──────────────┐◄─────────────────┘
│    Claims    │
│  (claim_id)  │
└──────┬───────┘
       │
       │ 1:N
       ▼
┌──────────────┐
│  Documents   │
│  (doc_id)    │
└──────────────┘

┌──────────────┐
│ Fraud Alerts │  (Independent - references claims via JSON)
└──────────────┘
```

### Relationship Details

1. **User → Policies** (One-to-Many)
   - One user can own multiple insurance policies
   - Each policy belongs to exactly one user

2. **User → Claims** (One-to-Many) via `assignee_id`
   - One user (admin/adjuster) can be assigned multiple claims
   - Each claim can be assigned to one user or remain unassigned

3. **Policy → Claims** (One-to-Many)
   - One policy can have multiple claims filed
   - Each claim is associated with exactly one policy

4. **Claim → Documents** (One-to-Many)
   - One claim can have multiple supporting documents
   - Each document can belong to one claim or exist independently (base policy docs)

5. **User → Notifications** (One-to-Many)
   - One user can receive multiple notifications
   - Each notification is for one specific user

6. **Claim → Notifications** (One-to-Many)
   - One claim can trigger multiple notifications (to different users)
   - Each notification relates to one claim

---

## Database Setup Instructions

### Prerequisites
1. Python 3.10 or higher
2. pip (Python package manager)
3. Virtual environment (recommended)

### Initial Setup

#### Step 1: Install Dependencies
```bash
cd server
pip install -r requirements.txt
```

Key dependencies:
- `sqlalchemy>=2.0.0` - ORM framework
- `alembic>=1.12.0` - Database migrations
- `aiosqlite>=0.19.0` - Async SQLite driver
- `fastapi>=0.104.0` - Web framework
- `pydantic>=2.0.0` - Data validation

#### Step 2: Initialize Database
Run the initialization script or use the startup event:

```bash
# Option 1: Programmatic initialization (recommended)
# Database is auto-initialized when starting the server
python main.py
```

```python
# Option 2: Manual initialization script
from database import init_db
import asyncio

async def initialize():
    await init_db()
    print("Database initialized successfully!")

if __name__ == "__main__":
    asyncio.run(initialize())
```

#### Step 3: Verify Database Creation
```bash
# Check if vantage.db file exists
ls -la vantage.db  # Linux/Mac
dir vantage.db     # Windows
```

#### Step 4: Seed Initial Data
```bash
# Create admin user
python seed_admin.py

# Create test users and policies
python seed_users.py

# Upload base policy documents
python upload_base_policies.py

# (Optional) Create test data
python create_test_data.py
```

#### Step 5: Verify Setup
```bash
# Check database tables
python verify_db.py

# Check policies
python check_policies.py

# Test the setup
python test_setup.py
```

---

## Migration Guide

### Understanding Alembic Migrations

Alembic is used to manage database schema changes over time. Migrations are stored in `server/alembic/versions/`.

### Configuration Files
- **`alembic.ini`**: Main Alembic configuration
- **`alembic/env.py`**: Environment configuration for migrations
- **`alembic/versions/`**: Directory containing migration scripts

### Creating a New Migration

#### 1. Auto-generate Migration (Recommended)
```bash
cd server
alembic revision --autogenerate -m "Add new column to users table"
```

This will:
- Compare current models with database schema
- Generate a migration script in `alembic/versions/`
- Detect added/removed tables and columns

#### 2. Create Empty Migration (Manual)
```bash
alembic revision -m "Custom migration description"
```

Edit the generated file to add custom SQL or operations.

### Migration File Structure
```python
"""Add column description

Revision ID: abc123def456
Revises: previous_revision_id
Create Date: 2026-02-17 12:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = 'abc123def456'
down_revision = 'previous_revision_id'

def upgrade() -> None:
    """Apply forward migration"""
    op.add_column('users', 
        sa.Column('phone_number', sa.String(), nullable=True))

def downgrade() -> None:
    """Revert migration"""
    op.drop_column('users', 'phone_number')
```

### Applying Migrations

#### Run All Pending Migrations
```bash
alembic upgrade head
```

#### Upgrade to Specific Revision
```bash
alembic upgrade abc123def456
```

#### Rollback One Migration
```bash
alembic downgrade -1
```

#### Rollback to Specific Revision
```bash
alembic downgrade abc123def456
```

#### Check Current Revision
```bash
alembic current
```

#### View Migration History
```bash
alembic history --verbose
```

### Common Migration Operations

#### Adding a Column
```python
def upgrade():
    op.add_column('table_name',
        sa.Column('new_column', sa.String(50), nullable=True))
```

#### Removing a Column
```python
def upgrade():
    op.drop_column('table_name', 'old_column')
```

#### Creating a Table
```python
def upgrade():
    op.create_table('new_table',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True)
    )
```

#### Adding an Index
```python
def upgrade():
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
```

#### Adding a Foreign Key
```python
def upgrade():
    op.create_foreign_key(
        'fk_documents_claim_id',
        'documents', 'claims',
        ['claim_id'], ['id']
    )
```

### Existing Migration History

#### Initial Schema (5ffc303dd1ba)
**Date**: 2026-02-12  
**Description**: Created initial database schema with all core tables

**Tables Created**:
- `users` - User authentication and profiles
- `policies` - Insurance policies
- `claims` - Insurance claims
- `documents` - Claim documents
- `fraud_alerts` - Fraud detection alerts

#### Post-Initial Migrations (via Python scripts)
Several columns have been added via migration scripts:

1. **`migrate_claim_id.py`**: Modified documents table for claim_id relationship
2. **`migrate_documents.py`**: Added `user_id` and `policy_number` to documents
3. **`migrate_documents_email.py`**: Added `user_email` to documents
4. **`migrate_user_notifications.py`**: Added `notifications_enabled` to users
5. **`verify_and_update_db.py`**: Added `is_2fa_enabled` and `two_factor_secret` to users

### Best Practices for Migrations

1. **Always Review Auto-generated Migrations**: Check the generated code before applying
2. **Test Migrations**: Run migrations on development database first
3. **Write Reversible Migrations**: Always implement `downgrade()` function
4. **One Change Per Migration**: Keep migrations focused and atomic
5. **Backup Before Migration**: Always backup production database before applying migrations
6. **Version Control**: Commit migration files to git
7. **Document Complex Changes**: Add comments explaining non-obvious logic

---

## Data Types & Enums

### Python Enums (Defined in `models.py`)

#### UserRole
```python
class UserRole(str, enum.Enum):
    ADMIN = "Admin"
    USER = "User"
```

#### PolicyCategory
```python
class PolicyCategory(str, enum.Enum):
    LIFE = "Life"
    HEALTH = "Health"
    VEHICLE = "Vehicle"
    PROPERTY = "Property"
    TRAVEL = "Travel"
```

#### PolicyStatus
```python
class PolicyStatus(str, enum.Enum):
    ACTIVE = "Active"
    EXPIRED = "Expired"
    PENDING = "Pending"
    CANCELLED = "Cancelled"
```

#### ClaimStatus
```python
class ClaimStatus(str, enum.Enum):
    NEW = "New"
    IN_REVIEW = "In Review"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    FLAGGED = "Flagged"
    PAID = "Paid"
```

#### RiskLevel
```python
class RiskLevel(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"
```

#### DocumentType
```python
class DocumentType(str, enum.Enum):
    PDF = "PDF"
    DOCX = "DOCX"
    JPG = "JPG"
    PNG = "PNG"
```

#### DocumentCategory
```python
class DocumentCategory(str, enum.Enum):
    LEGAL = "Legal"
    EVIDENCE = "Evidence"
    MEDICAL = "Medical"
    FINANCIAL = "Financial"
    OTHER = "Other"
```

#### Severity
```python
class Severity(str, enum.Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
```

### SQLAlchemy Type Mappings

| Python Type | SQLAlchemy Type | SQLite Type | Description |
|-------------|-----------------|-------------|-------------|
| str | String | TEXT | Variable-length string |
| int | Integer | INTEGER | 32-bit integer |
| float | Numeric(12,2) | REAL | Decimal with precision |
| bool | Boolean | INTEGER (0/1) | Boolean value |
| datetime | DateTime | TEXT (ISO 8601) | Timestamp |
| date | Date | TEXT (ISO 8601) | Date only |
| dict/list | JSON | TEXT (JSON) | JSON data |
| bytes | LargeBinary | BLOB | Binary data |
| UUID | String | TEXT | UUID as string |

---

## Best Practices

### 1. Database Queries

#### Use Async/Await
```python
async def get_user(db: AsyncSession, user_id: str):
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    return result.scalar_one_or_none()
```

#### Use Proper Filtering
```python
# Good - Uses indexed column
result = await db.execute(
    select(User).where(User.email == email)
)

# Good - Uses relationship
result = await db.execute(
    select(Policy)
    .options(selectinload(Policy.user))
    .where(Policy.status == PolicyStatus.ACTIVE)
)
```

#### Avoid N+1 Queries
```python
# Bad - N+1 problem
policies = await db.execute(select(Policy))
for policy in policies:
    user = await db.execute(select(User).where(User.id == policy.user_id))

# Good - Use eager loading
policies = await db.execute(
    select(Policy).options(selectinload(Policy.user))
)
```

### 2. Transaction Management

#### Use Context Managers
```python
async def create_claim_with_docs(db: AsyncSession, claim_data, documents):
    try:
        # Create claim
        claim = Claim(**claim_data)
        db.add(claim)
        
        # Create documents
        for doc_data in documents:
            doc = Document(**doc_data, claim_id=claim.id)
            db.add(doc)
        
        await db.commit()
        return claim
    except Exception:
        await db.rollback()
        raise
```

### 3. Data Validation

#### Use Pydantic Schemas
```python
# Always validate input with Pydantic
@router.post("/claims")
async def create_claim(
    claim: ClaimCreate,  # Pydantic validation
    db: AsyncSession = Depends(get_db)
):
    # claim data is already validated
    pass
```

### 4. Security

#### Password Hashing
```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Hash password before storing
user.password_hash = pwd_context.hash(password)

# Verify password
pwd_context.verify(plain_password, user.password_hash)
```

#### Prevent SQL Injection
```python
# Good - Parameterized queries (SQLAlchemy handles this)
result = await db.execute(
    select(User).where(User.email == user_email)
)

# Bad - String concatenation (NEVER DO THIS)
query = f"SELECT * FROM users WHERE email = '{user_email}'"
```

### 5. Performance Optimization

#### Use Indexes
```python
# Add indexes to frequently queried columns
email = Column(String, unique=True, nullable=False, index=True)
policy_number = Column(String, unique=True, nullable=False, index=True)
```

#### Limit Query Results
```python
# Add pagination
result = await db.execute(
    select(Claim)
    .order_by(Claim.submission_date.desc())
    .limit(50)
    .offset(page * 50)
)
```

#### Use Proper Data Types
```python
# Good - Explicit precision for money
coverage_amount = Column(Numeric(12, 2), nullable=False)

# Bad - Float for money (precision issues)
coverage_amount = Column(Float, nullable=False)  # Don't use this!
```

### 6. Migrations

- **Always backup** database before migrations
- **Test migrations** in development first
- **Keep migrations small** and focused
- **Review auto-generated** migrations before applying
- **Version control** all migration files

### 7. Testing

#### Use Test Database
```python
# Create separate test database
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test_vantage.db"

# Clean up after tests
async def teardown():
    os.remove("./test_vantage.db")
```

#### Factory Functions
```python
async def create_test_user(db: AsyncSession, **kwargs):
    user_data = {
        "name": "Test User",
        "email": "test@example.com",
        "password_hash": "hashed_password",
        **kwargs
    }
    user = User(**user_data)
    db.add(user)
    await db.commit()
    return user
```

---

## Troubleshooting

### Common Issues

#### 1. Database Locked Error (SQLite)
```
sqlite3.OperationalError: database is locked
```
**Solution**: 
- Close all other connections to the database
- Use async operations correctly with `await`
- Increase timeout: `create_async_engine(..., connect_args={"timeout": 30})`

#### 2. Migration Conflicts
```
alembic.util.exc.CommandError: Can't locate revision identified by 'abc123'
```
**Solution**:
```bash
# Check current status
alembic current

# Stamp database to specific revision
alembic stamp head
```

#### 3. Foreign Key Violations
**Solution**:
- Ensure referenced records exist before creating dependent records
- Use cascade delete: `cascade="all, delete-orphan"`
- Check foreign key constraints

#### 4. Column Already Exists
```
sqlite3.OperationalError: duplicate column name: column_name
```
**Solution**:
- Check if migration was already applied
- Verify database schema matches models
- Run `verify_db.py` to inspect current schema

---

## Maintenance Tasks

### Regular Maintenance

#### 1. Database Backup
```bash
# SQLite backup
cp vantage.db vantage_backup_$(date +%Y%m%d).db

# Or use sqlite3
sqlite3 vantage.db ".backup 'vantage_backup.db'"
```

#### 2. Vacuum Database (SQLite)
```bash
sqlite3 vantage.db "VACUUM;"
```

#### 3. Check Database Integrity
```bash
sqlite3 vantage.db "PRAGMA integrity_check;"
```

#### 4. Analyze Query Performance
```python
# Enable SQL logging
engine = create_async_engine(DATABASE_URL, echo=True)
```

### Data Cleanup Scripts

Located in `server/`:
- `cleanup_users.py` - Remove test/inactive users
- `truncate_tables.py` - Clear tables (development only)
- `verify_db.py` - Verify database integrity
- `verify_documents.py` - Check document consistency

---

## Additional Resources

### Related Documentation
- [BACKEND_API_DOCUMENTATION.md](docs/BACKEND_API_DOCUMENTATION.md) - API endpoints
- [FRAUD_DETECTION_SYSTEM.md](docs/FRAUD_DETECTION_SYSTEM.md) - Fraud detection details
- [RAG_CHATBOT_COPILOT.md](docs/RAG_CHATBOT_COPILOT.md) - AI chatbot integration

### External Resources
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [FastAPI Database Guide](https://fastapi.tiangolo.com/tutorial/sql-databases/)
- [Pydantic Documentation](https://docs.pydantic.dev/)

---

## Appendix

### Utility Scripts Reference

| Script | Purpose | Location |
|--------|---------|----------|
| `seed_admin.py` | Create default admin user | `server/` |
| `seed_users.py` | Create test users and policies | `server/` |
| `create_test_data.py` | Generate sample claims/documents | `server/` |
| `verify_db.py` | Verify database schema | `server/` |
| `check_policies.py` | List all policies | `server/` |
| `inspect_db.py` | Database inspection tool | Root |
| `migrate_*.py` | Schema migration scripts | `server/` |
| `cleanup_users.py` | Remove test data | `server/` |
| `truncate_tables.py` | Clear all tables | `server/` |

### Quick Reference - Common Commands

```bash
# Start server (auto-initializes DB)
python server/main.py

# Create migration
cd server && alembic revision --autogenerate -m "Description"

# Apply migrations
cd server && alembic upgrade head

# Rollback migration
cd server && alembic downgrade -1

# Check migration status
cd server && alembic current

# Seed database
python server/seed_admin.py && python server/seed_users.py

# Verify database
python server/verify_db.py

# Backup database
cp vantage.db vantage_backup.db
```

---

**Document Version**: 1.0  
**Last Updated**: February 17, 2026  
**Maintainer**: Vantage Development Team

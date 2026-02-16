from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

Base = declarative_base()

class PolicyType(enum.Enum):
    AUTO = "auto"
    HOME = "home"
    HEALTH = "health"
    LIFE = "life"

class Claim(Base):
    __tablename__ = "claims"
    id = Column(Integer, primary_key=True)
    policy_id = Column(String, nullable=False)
    policy_type = Column(Enum(PolicyType), nullable=False)
    metadata = Column(JSON)
    status = Column(String)
    created_at = Column(DateTime)
    fraud_score = Column(Float)
    fraud_reasoning = Column(String)

    documents = relationship("ClaimDocument", back_populates="claim")
    analysis = relationship("FraudAnalysis", back_populates="claim", uselist=False)

class ClaimDocument(Base):
    __tablename__ = "claim_documents"
    id = Column(Integer, primary_key=True)
    claim_id = Column(Integer, ForeignKey("claims.id"))
    doc_type = Column(String)
    file_path = Column(String)
    ocr_text = Column(String)
    risk_score = Column(Float)

    claim = relationship("Claim", back_populates="documents")

class FraudAnalysis(Base):
    __tablename__ = "fraud_analysis"
    id = Column(Integer, primary_key=True)
    claim_id = Column(Integer, ForeignKey("claims.id"))
    tabular_score = Column(Float)
    document_score = Column(Float)
    rules_score = Column(Float)
    final_score = Column(Float)
    reasoning = Column(String)

    claim = relationship("Claim", back_populates="analysis")

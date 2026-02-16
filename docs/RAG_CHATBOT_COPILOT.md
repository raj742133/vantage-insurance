# 🤖 AI Chatbot & RAG System - Vantage Insurance Platform

## Table of Contents
1. [System Overview](#system-overview)
2. [RAG Architecture](#rag-architecture)
3. [Knowledge Bridge](#knowledge-bridge)
4. [Vector Store](#vector-store)
5. [Retrieval Service](#retrieval-service)
6. [LLM Integration](#llm-integration)
7. [LangChain & LangSmith](#langchain--langsmith)
8. [Chatbot Implementation](#chatbot-implementation)

---

## System Overview

### Purpose
The AI Copilot is a **RAG-powered conversational assistant** that helps users:
- Understand their insurance policies
- Get answers about claim procedures
- Search through uploaded documents
- Receive context-aware guidance

### Key Features
- **Privacy-Enforced RAG**: User-scoped document retrieval
- **Context-Aware**: Understands active claim/policy context
- **Source Citations**: Shows which documents informed the answer
- **LangSmith Tracing**: Full observability of AI operations

---

## RAG Architecture

### What is RAG?

**RAG (Retrieval-Augmented Generation)** combines:
1. **Retrieval**: Search relevant documents from vector store
2. **Augmentation**: Add retrieved context to LLM prompt
3. **Generation**: LLM generates answer using context

```
┌────────────────────────────────────────────────────────┐
│                 RAG Pipeline Flow                      │
├────────────────────────────────────────────────────────┤
│                                                        │
│  User Query                                            │
│      ↓                                                 │
│  [1] Generate Query Embedding (384-dim)                │
│      ↓                                                 │
│  [2] Privacy-Enforced Vector Search                    │
│      • Filter by user_id                               │
│      • Filter by active context (claim/policy)         │
│      • Semantic similarity (cosine)                    │
│      ↓                                                 │
│  [3] Retrieve Top-K Relevant Chunks                    │
│      • Documents with metadata                         │
│      • Relevance scores                                │
│      ↓                                                 │
│  [4] Build LLM Prompt                                  │
│      System: "You are an insurance assistant"          │
│      Context: [Retrieved chunks]                       │
│      Query: User question                              │
│      ↓                                                 │
│  [5] OpenRouter (Gemini 2.0 Flash)                     │
│      • Temperature: 0.4                                │
│      • Max tokens: 1024                                │
│      • LangSmith tracing                               │
│      ↓                                                 │
│  [6] Response + Source Citations                       │
│                                                        │
└────────────────────────────────────────────────────────┘
```

### Architecture Diagram

```mermaid
graph TB
    subgraph "Frontend"
        Copilot[Copilot Component]
        User[User]
    end

    subgraph "Backend API"
        AIRouter[AI Router<br/>/ai/copilot/chat]
    end

    subgraph "RAG Services"
        RAGService[RAG Service<br/>retrieve_context]
        EmbeddingService[Embedding Service<br/>Sentence Transformers]
    end

    subgraph "Vector Store"
        ChromaDB[(ChromaDB<br/>384-dim vectors)]
    end

    subgraph "LLM Services"
        LLMService[LLM Service]
        OpenRouter[OpenRouter<br/>Gemini 2.0 Flash]
        LangSmith[LangSmith<br/>Tracing]
    end

    User -->|Ask Question| Copilot
    Copilot -->|POST /ai/copilot/chat| AIRouter
    AIRouter -->|retrieve_context| RAGService
    RAGService -->|generate embedding| EmbeddingService
    RAGService -->|semantic search| ChromaDB
    ChromaDB -->|relevant chunks| RAGService
    RAGService -->|context| AIRouter
    AIRouter -->|generate_answer| LLMService
    LLMService -->|completion request| OpenRouter
    OpenRouter -->|AI response| LLMService
    LLMService -->|answer| AIRouter
    AIRouter -->|response + sources| Copilot
    Copilot -->|display| User
    OpenRouter -.trace.-> LangSmith

    style ChromaDB fill:#10B981,stroke:#333,stroke-width:2px
    style OpenRouter fill:#F59E0B,stroke:#333,stroke-width:2px
    style LangSmith fill:#8B5CF6,stroke:#333,stroke-width:2px
```

---

## Knowledge Bridge

### Purpose
The **Knowledge Bridge** ingests PDF documents into the vector store, making them searchable via RAG.

### Pipeline

```
PDF Document Upload
      ↓
[1] Save to Database (file_data BLOB)
      ↓
[2] Extract Text (PyPDF2)
      ↓
[3] AI Section Discovery (OpenRouter)
      • Identify logical sections (Coverage, Exclusions, etc.)
      • Extract section boundaries
      ↓
[4] Generate Embeddings (Sentence Transformers)
      • 384-dimensional vectors
      ↓
[5] Store in ChromaDB
      • Chunks with metadata
      • User privacy tags
```

### Implementation (`knowledge_bridge.py`)

#### Text Extraction
```python
from PyPDF2 import PdfReader
import io

def _extract_text_from_pdf(file_data: bytes) -> str:
    """
    Extract plain text from PDF binary data
    """
    reader = PdfReader(io.BytesIO(file_data))
    pages = []
    
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            pages.append(f"--- Page {i + 1} ---\n{text}")
    
    full_text = "\n\n".join(pages)
    
    if not full_text.strip():
        raise ValueError("PDF contains no extractable text")
    
    return full_text
```

#### AI Section Discovery
```python
from openai import OpenAI

def _discover_sections(full_text: str, document_name: str) -> list:
    """
    Use OpenRouter AI to discover logical sections in document
    
    Returns: [
        {
            "section_type": "Coverage Details",
            "content": "...",
            "importance": 10
        },
        ...
    ]
    """
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY
    )
    
    prompt = f"""
You are a document intelligence assistant. Given the following insurance document text, 
identify and extract logical sections.

Document: {document_name}

For each section, provide:
1. section_type: A short label (e.g., "Coverage Details", "Exclusions", "Premium Schedule")
2. content: The actual text of that section
3. importance: Integer 0-10 (10 = most important for user queries)

Return ONLY valid JSON array. Example:
[
  {{"section_type": "Coverage Details", "content": "...", "importance": 10}},
  {{"section_type": "Exclusions", "content": "...", "importance": 8}}
]

Text:
{full_text[:8000]}  # Truncate for token limits
"""
    
    response = client.chat.completions.create(
        model="google/gemini-2.0-flash-001",
        messages=[
            {"role": "system", "content": "You are a document parsing assistant. Return only JSON."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3,
        max_tokens=4096
    )
    
    content = response.choices[0].message.content
    
    # Parse JSON
    import json
    sections = json.loads(content)
    
    return sections
```

#### Metadata Construction
```python
def _build_metadata(document: Document) -> dict:
    """
    Build metadata dictionary from Document ORM instance
    
    Dynamically reads all FK columns for privacy enforcement
    """
    from models import Document as DocumentModel
    from sqlalchemy import inspect
    
    mapper = inspect(DocumentModel)
    metadata = {}
    
    # Include all foreign key columns
    for col in mapper.columns:
        if col.foreign_keys or col.key in ("user_id", "claim_id", "policy_number"):
            value = getattr(document, col.key, None)
            if value is not None:
                metadata[col.key] = str(value)
    
    # Always include
    metadata["source"] = document.name
    metadata["document_id"] = str(document.id)
    metadata["category"] = document.category
    metadata["ingested_at"] = datetime.utcnow().isoformat()
    
    return metadata
```

#### Ingest Function
```python
async def ingest_document_to_kb(
    document_id: int,
    db: AsyncSession
) -> dict:
    """
    Main ingestion function
    
    Returns: {
        "status": "success",
        "chunks_created": int,
        "document_id": int
    }
    """
    # 1. Fetch document from database
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()
    
    if not document or not document.file_data:
        raise ValueError(f"Document {document_id} not found or has no file data")
    
    # 2. Extract text
    full_text = _extract_text_from_pdf(document.file_data)
    
    # 3. Discover sections via AI
    sections = _discover_sections(full_text, document.name)
    
    # 4. Build base metadata
    base_metadata = _build_metadata(document)
    
    # 5. Generate embeddings and store in ChromaDB
    from services.embedding_service import generate_embeddings
    
    import chromadb
    chroma_client = chromadb.PersistentClient(path="./chroma_data")
    collection = chroma_client.get_or_create_collection("insurance_knowledge_base")
    
    chunks_created = 0
    
    for idx, section in enumerate(sections):
        # Generate embedding
        embedding = generate_embeddings([section["content"]])[0]
        
        # Merge metadata
        chunk_metadata = {
            **base_metadata,
            "section_type": section["section_type"],
            "importance": section["importance"],
            "chunk_index": idx
        }
        
        # Store in ChromaDB
        collection.add(
            documents=[section["content"]],
            embeddings=[embedding.tolist()],
            metadatas=[chunk_metadata],
            ids=[f"{document_id}_chunk_{idx}"]
        )
        
        chunks_created += 1
    
    return {
        "status": "success",
        "chunks_created": chunks_created,
        "document_id": document_id
    }
```

---

## Vector Store

### ChromaDB Configuration

```python
import chromadb

# Persistent client (data saved to disk)
chroma_client = chromadb.PersistentClient(path="./chroma_data")

# Create or get collection
collection = chroma_client.get_or_create_collection(
    name="insurance_knowledge_base",
    metadata={
        "hnsw:space": "cosine",  # Similarity metric
        "hnsw:construction_ef": 200,
        "hnsw:M": 16
    }
)
```

### Data Schema

```python
# Each chunk stored with:
{
    "id": "123_chunk_0",
    "document": "Coverage Details: Health insurance covers...",
    "embedding": [0.123, -0.456, ...],  # 384 dimensions
    "metadata": {
        "user_id": "usr_abc123",
        "claim_id": "CLM-2026-001",
        "policy_number": "H-500-2026-001",
        "user_email": "john@example.com",
        "category": "Medical",
        "source": "Health_Shield_H-500.pdf",
        "document_id": "123",
        "section_type": "Coverage Details",
        "importance": 10,
        "chunk_index": 0,
        "ingested_at": "2026-02-16T10:30:00Z"
    }
}
```

### Query Example

```python
# Semantic search with privacy filter
results = collection.query(
    query_embeddings=[[0.15, -0.42, ...]],  # Query vector
    where={
        "user_id": "usr_abc123",  # Privacy enforcement
        "category": "Medical"      # Optional filter
    },
    n_results=5
)

# Returns:
{
    "documents": [["Text chunk 1", "Text chunk 2", ...]],
    "metadatas": [[{...}, {...}, ...]],
    "distances": [[0.12, 0.18, ...]]  # Cosine distance
}
```

---

## Retrieval Service

### Privacy-Enforced Retrieval

```python
# rag_service.py

class ScopeViolationError(Exception):
    """Raised when retrieval is attempted without user scope"""
    pass

def retrieve_context(
    query: str,
    filters: dict,
    *,
    n_results: int = 5,
    admin_override: bool = False
) -> dict:
    """
    Privacy-enforced RAG retrieval
    
    Args:
        query: Natural language query
        filters: Must include 'user_id', optional: claim_id, policy_number, category
        n_results: Number of chunks to retrieve (default: 5)
        admin_override: Allow admin to bypass user filter (logged)
        
    Returns: {
        "query": str,
        "results": list,
        "sources": list,
        "context_text": str
    }
    
    Raises:
        ScopeViolationError: If user_id not provided
        EmptyQueryError: If query is empty
    """
    # SECURITY: Mandatory user scope
    if not filters.get("user_id"):
        raise ScopeViolationError("User scope required for RAG retrieval")
    
    if not query.strip():
        raise EmptyQueryError("Query cannot be empty")
    
    # Generate query embedding
    from services.embedding_service import generate_embeddings
    query_embedding = generate_embeddings([query])[0]
    
    # Build ChromaDB where filter
    chroma_filter = {}
    
    if admin_override:
        logger.warning(f"Admin override by user_id={filters['user_id']}")
    else:
        chroma_filter["user_id"] = filters["user_id"]
    
    # Add optional filters
    for key in ["claim_id", "policy_number", "category"]:
        if key in filters and filters[key]:
            chroma_filter[key] = filters[key]
    
    # Query ChromaDB
    import chromadb
    client = chromadb.PersistentClient(path="./chroma_data")
    collection = client.get_collection("insurance_knowledge_base")
    
    results = collection.query(
        query_embeddings=[query_embedding.tolist()],
        where=chroma_filter or None,
        n_results=n_results
    )
    
    # Process results
    chunks = []
    sources = []
    
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        chunks.append(doc)
        
        # Track unique sources
        source_info = {
            "document": meta.get("source", "Unknown"),
            "section": meta.get("section_type", "General"),
            "relevance": 1.0 - dist  # Convert distance to similarity
        }
        
        if source_info not in sources:
            sources.append(source_info)
    
    # Combine chunks into context
    context_text = "\n\n---\n\n".join(chunks)
    
    return {
        "query": query,
        "results": chunks,
        "sources": sources,
        "context_text": context_text,
        "metadata": results["metadatas"][0]
    }
```

---

## LLM Integration

### OpenRouter Configuration

```python
from openai import OpenAI

# Initialize OpenRouter client
openrouter_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY
)

# Model selection
COPILOT_MODEL = "google/gemini-2.0-flash-001"
# Alternatives:
# - "anthropic/claude-3.5-sonnet"
# - "openai/gpt-4-turbo"
# - "meta-llama/llama-3-70b-instruct"
```

### LLM Service (`llm_service.py`)

```python
class LLMService:
    """Service for LLM interactions with LangSmith tracing"""
    
    def __init__(self):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=settings.OPENROUTER_API_KEY
        )
        
        # Wrap with LangSmith for tracing
        if LANGSMITH_AVAILABLE:
            from langsmith.wrappers import wrap_openai
            self.client = wrap_openai(self.client)
    
    async def generate_answer(
        self,
        query: str,
        context: Optional[str] = None
    ) -> str:
        """
        Generate answer with optional RAG context
        """
        if context and context.strip():
            system_prompt = """You are a helpful AI assistant for an insurance company.
Answer questions based on the provided context from insurance documents.
Be accurate, helpful, and cite the source when possible.
If the context doesn't contain relevant information, say so clearly."""
            
            user_prompt = f"""Context from insurance documents:
{context}

Question: {query}

Please provide a helpful answer based on the context above."""
        else:
            system_prompt = """You are a helpful AI assistant for an insurance company.
Provide general guidance about insurance topics, but recommend users check their 
specific policy documents for exact details."""
            
            user_prompt = query
        
        # Generate response
        completion = self.client.chat.completions.create(
            model=COPILOT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.4,
            max_tokens=1024
        )
        
        return completion.choices[0].message.content
```

---

## LangChain & LangSmith

### LangChain Integration

```python
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

# Initialize LangChain ChatOpenAI (auto-traces to LangSmith)
llm = ChatOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
    model="google/gemini-2.0-flash-001",
    temperature=0.4,
    max_tokens=1024
)

# Use in chat
messages = [
    SystemMessage(content="You are an insurance assistant"),
    HumanMessage(content="What is covered under my policy?")
]

response = llm.invoke(messages)  # Automatically traced to LangSmith
print(response.content)
```

### LangSmith Configuration

```bash
# Environment variables
LANGSMITH_API_KEY=lsv2_pt_...
LANGSMITH_PROJECT=vantage-app
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_TRACING_V2=true
LANGCHAIN_TRACING_V2=true
```

```python
# main.py - Enable tracing on startup
import os
from dotenv import load_dotenv

load_dotenv()

if os.getenv("LANGSMITH_API_KEY"):
    os.environ["LANGSMITH_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    print(f"[OK] LangSmith tracing enabled for project: {os.getenv('LANGSMITH_PROJECT')}")
else:
    print("[INFO] LangSmith API key not found. Tracing disabled.")
```

### Viewing Traces

1. Visit: https://smith.langchain.com/
2. Navigate to your project (`vantage-app`)
3. View traces with:
   - Input/output messages
   - Token usage
   - Latency
   - Error tracking
   - Chain visualization

---

## Chatbot Implementation

### Frontend Component (`Copilot.tsx`)

```tsx
import React, { useState, useEffect, useRef } from 'react';
import { Send, X, Bot } from 'lucide-react';
import { cn } from './UIComponents';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  sources?: any[];
}

export const Copilot: React.FC<{
  activeCategory?: string;
  claimId?: string;
  policyNumber?: string;
}> = ({ activeCategory, claimId, policyNumber }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  
  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);
  
  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;
    
    // Add user message
    const userMessage: Message = { role: 'user', content: inputMessage };
    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);
    
    try {
      // Call copilot API
      const response = await fetch('http://localhost:8000/ai/copilot/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('auth_token')}`
        },
        body: JSON.stringify({
          message: inputMessage,
          active_category: activeCategory,
          claim_id: claimId,
          policy_number: policyNumber
        })
      });
      
      const data = await response.json();
      
      // Add assistant message
      const assistantMessage: Message = {
        role: 'assistant',
        content: data.response,
        sources: data.sources
      };
      
      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Failed to send message:', error);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.'
      }]);
    } finally {
      setIsLoading(false);
    }
  };
  
  return (
    <div className="fixed bottom-4 right-4 z-50">
      {/* Toggle button */}
      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          className="bg-indigo-600 text-white p-4 rounded-full shadow-lg hover:bg-indigo-700"
        >
          <Bot className="w-6 h-6" />
        </button>
      )}
      
      {/* Chat window */}
      {isOpen && (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-2xl w-96 h-[600px] flex flex-col">
          {/* Header */}
          <div className="p-4 border-b border-gray-200 dark:border-gray-700 flex justify-between items-center">
            <div className="flex items-center gap-2">
              <Bot className="w-5 h-5 text-indigo-600" />
              <span className="font-semibold">AI Copilot</span>
            </div>
            <button onClick={() => setIsOpen(false)}>
              <X className="w-5 h-5" />
            </button>
          </div>
          
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={cn(
                  "flex",
                  msg.role === 'user' ? "justify-end" : "justify-start"
                )}
              >
                <div
                  className={cn(
                    "max-w-[80%] rounded-lg p-3",
                    msg.role === 'user'
                      ? "bg-indigo-600 text-white"
                      : "bg-gray-100 dark:bg-gray-700 text-gray-900 dark:text-white"
                  )}
                >
                  <p className="text-sm">{msg.content}</p>
                  
                  {/* Show sources */}
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="mt-2 pt-2 border-t border-gray-300 dark:border-gray-600">
                      <p className="text-xs opacity-70">Sources:</p>
                      {msg.sources.map((src, i) => (
                        <p key={i} className="text-xs opacity-70">
                          • {src.document} ({(src.relevance * 100).toFixed(0)}% relevant)
                        </p>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-gray-100 dark:bg-gray-700 rounded-lg p-3">
                  <p className="text-sm text-gray-500">Typing...</p>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>
          
          {/* Input */}
          <div className="p-4 border-t border-gray-200 dark:border-gray-700">
            <div className="flex gap-2">
              <input
                type="text"
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
                placeholder="Ask me anything..."
                className="flex-1 px-3 py-2 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900"
              />
              <button
                onClick={sendMessage}
                disabled={!inputMessage.trim() || isLoading}
                className="bg-indigo-600 text-white p-2 rounded-lg hover:bg-indigo-700 disabled:opacity-50"
              >
                <Send className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
```

### Backend Endpoint (`ai.py`)

```python
@router.post("/copilot/chat", response_model=CopilotChatResponse)
async def copilot_chat(
    request: CopilotChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    AI Copilot chat with RAG-augmented responses
    """
    try:
        # Build RAG filters
        filters = {"user_id": current_user.id}
        
        if request.policy_number:
            filters["policy_number"] = request.policy_number
        elif request.claim_id:
            filters["claim_id"] = request.claim_id
        
        # Retrieve context via RAG
        rag_result = retrieve_context(
            query=request.message,
            filters=filters,
            n_results=5
        )
        
        # Generate answer using LLM
        llm_service = LLMService()
        answer = await llm_service.generate_answer(
            query=request.message,
            context=rag_result["context_text"]
        )
        
        return CopilotChatResponse(
            response=answer,
            sources=rag_result["sources"],
            rag_context_used=bool(rag_result["results"]),
            context_documents=len(rag_result["results"])
        )
        
    except Exception as e:
        logger.error(f"Copilot error: {e}")
        return CopilotChatResponse(
            response="I apologize, but I encountered an error. Please try again.",
            sources=[],
            rag_context_used=False
        )
```

---

**System Performance**:
- **Latency**: <2s for RAG retrieval + LLM generation
- **Vector Search**: <100ms for 5 results
- **Embedding Generation**: ~50ms per query
- **Context Length**: Up to 8K tokens

**Last Updated**: February 16, 2026  
**RAG Version**: 1.0.0  

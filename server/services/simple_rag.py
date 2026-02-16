"""
Simple RAG Service - Efficient JSON-based knowledge retrieval for Vantage Insurance.

This service provides fast, accurate policy information retrieval using:
1. Structured JSON knowledge base with 99 pre-chunked policy entries
2. Keyword and tag-based search for instant results
3. Policy type filtering for context-aware responses
"""

import json
import os
import re
import logging
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional

try:
    import numpy as np
    from sentence_transformers import SentenceTransformer
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    np = None
    SentenceTransformer = None
    EMBEDDINGS_AVAILABLE = False

logger = logging.getLogger("simple_rag")

# Constants
CHUNK_SIZE = 99  # Max results per query batch
KNOWLEDGE_BASE_PATH = Path(__file__).parent / "policy_knowledge_base.json"
EMBEDDINGS_CACHE_PATH = Path(__file__).parent / ".kb_embeddings.pkl"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIM = 384

# Hybrid scoring weights (total = 1.0)
SEMANTIC_WEIGHT = 0.65  # Semantic similarity via embeddings
KEYWORD_WEIGHT = 0.20   # Keyword/tag matching
INTENT_WEIGHT = 0.15    # Section-intent boosting (increased for better negation/question handling)

# Policy type mapping (frontend tab -> JSON policy_type)
TAB_TO_POLICY_TYPE = {
    "Vehicle": "vehicle_insurance",
    "Health": "health_insurance",
    "Life": "life_insurance",
    "Home": "home_insurance",
    "Property": "home_insurance",
}

# Cache for knowledge base and embeddings
_knowledge_base: List[Dict[str, Any]] = []
_embedding_model: Optional[SentenceTransformer] = None
_kb_embeddings: Optional[np.ndarray] = None
_kb_embeddings_loaded = False


def load_knowledge_base() -> List[Dict[str, Any]]:
    """Load and cache the knowledge base from JSON file."""
    global _knowledge_base
    
    if _knowledge_base:
        return _knowledge_base
    
    try:
        if KNOWLEDGE_BASE_PATH.exists():
            with open(KNOWLEDGE_BASE_PATH, "r", encoding="utf-8") as f:
                _knowledge_base = json.load(f)
            logger.info(f"Loaded {len(_knowledge_base)} knowledge base entries")
        else:
            logger.warning(f"Knowledge base not found at {KNOWLEDGE_BASE_PATH}")
            _knowledge_base = []
    except Exception as e:
        logger.error(f"Failed to load knowledge base: {e}")
        _knowledge_base = []
    
    return _knowledge_base


def _get_embedding_model() -> Optional[SentenceTransformer]:
    """Lazy-load the sentence transformer model."""
    global _embedding_model
    
    if not EMBEDDINGS_AVAILABLE:
        logger.warning("sentence-transformers not available. Using keyword-only search.")
        return None
    
    if _embedding_model is not None:
        return _embedding_model
    
    try:
        logger.info(f"Loading embedding model: {MODEL_NAME}")
        _embedding_model = SentenceTransformer(MODEL_NAME)
        logger.info("Embedding model loaded successfully")
        return _embedding_model
    except Exception as e:
        logger.error(f"Failed to load embedding model: {e}")
        return None


def _load_or_compute_kb_embeddings() -> Optional[np.ndarray]:
    """Load cached KB embeddings or compute them."""
    global _kb_embeddings, _kb_embeddings_loaded
    
    if _kb_embeddings_loaded:
        return _kb_embeddings
    
    if not EMBEDDINGS_AVAILABLE:
        _kb_embeddings_loaded = True
        return None
    
    kb = load_knowledge_base()
    if not kb:
        _kb_embeddings_loaded = True
        return None
    
    model = _get_embedding_model()
    if model is None:
        _kb_embeddings_loaded = True
        return None
    
    # Try loading from cache first
    if EMBEDDINGS_CACHE_PATH.exists():
        try:
            with open(EMBEDDINGS_CACHE_PATH, "rb") as f:
                cache_data = pickle.load(f)
            # Verify cache matches current KB size
            if len(cache_data) == len(kb):
                _kb_embeddings = cache_data
                logger.info(f"Loaded {len(_kb_embeddings)} cached embeddings")
                _kb_embeddings_loaded = True
                return _kb_embeddings
            else:
                logger.warning("Cached embeddings size mismatch. Recomputing.")
        except Exception as e:
            logger.warning(f"Failed to load cached embeddings: {e}. Recomputing.")
    
    # Compute embeddings
    try:
        logger.info(f"Computing embeddings for {len(kb)} KB entries (one-time operation)...")
        texts = [entry.get("text", "") for entry in kb]
        embeddings = model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
        
        # Normalize for cosine similarity
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        embeddings = embeddings / norms
        
        _kb_embeddings = embeddings.astype(np.float32)
        
        # Cache for next time
        try:
            with open(EMBEDDINGS_CACHE_PATH, "wb") as f:
                pickle.dump(_kb_embeddings, f)
            logger.info(f"Cached embeddings to {EMBEDDINGS_CACHE_PATH}")
        except Exception as e:
            logger.warning(f"Failed to cache embeddings: {e}")
        
        logger.info(f"Successfully computed {len(_kb_embeddings)} embeddings")
        _kb_embeddings_loaded = True
        return _kb_embeddings
    
    except Exception as e:
        logger.error(f"Failed to compute embeddings: {e}")
        _kb_embeddings_loaded = True
        return None


def normalize_query(query: str) -> str:
    """Normalize query for better matching."""
    # Convert to lowercase and remove extra whitespace
    query = query.lower().strip()
    query = re.sub(r'\s+', ' ', query)
    return query


def extract_keywords(query: str) -> List[str]:
    """Extract significant keywords from query."""
    # Remove common stop words
    stop_words = {
        'what', 'is', 'are', 'the', 'a', 'an', 'my', 'your', 'does', 'do',
        'how', 'can', 'i', 'me', 'we', 'you', 'this', 'that', 'these', 'those',
        'in', 'on', 'at', 'to', 'for', 'of', 'with', 'about', 'tell', 'please',
        'would', 'could', 'should', 'will', 'be', 'have', 'has', 'had', 'get',
        'know', 'want', 'need', 'like', 'give', 'show', 'explain'
    }
    
    # Tokenize and filter
    words = re.findall(r'\b\w+\b', query.lower())
    keywords = [w for w in words if w not in stop_words and len(w) > 2]
    
    return keywords


def _calculate_keyword_score(entry: Dict[str, Any], keywords: List[str], query: str) -> float:
    """Calculate keyword-based relevance score (0-1 normalized)."""
    score = 0.0
    max_possible = 50.0  # Normalization factor
    
    text_lower = entry.get("text", "").lower()
    topic_lower = entry.get("topic", "").lower()
    section_lower = entry.get("section", "").lower()
    tags = [t.lower() for t in entry.get("tags", [])]
    
    # Keyword matches in text
    for keyword in keywords:
        if keyword in text_lower:
            score += 3.0
        if keyword in topic_lower:
            score += 5.0
        if keyword in section_lower:
            score += 2.0
        if keyword in tags:
            score += 4.0
    
    # Exact phrase matches (bonus points)
    if len(keywords) >= 2:
        phrase = ' '.join(keywords[:3])
        if phrase in text_lower:
            score += 10.0
    
    return min(score / max_possible, 1.0)


def _calculate_intent_boost(entry: Dict[str, Any], query: str) -> float:
    """Calculate section-intent boost score (0-1 normalized).
    
    Handles:
    - Section-specific keywords
    - Negation detection ("not", "don't", "except")
    - Question type patterns ("how", "when", "where")
    """
    boost = 0.0
    max_boost = 8.0  # Increased from 5.0 for stronger intent signals
    
    section_lower = entry.get("section", "").lower()
    query_lower = query.lower()
    
    # ── Negation Detection ────────────────────────────────────────────────
    # Queries with negation should prioritize exclusions
    # Be careful to avoid false positives (e.g., "after I die" is not negation)
    negation_patterns = [
        r'\bnot\s+(covered|included|cover|include)',  # "not covered", "not included"
        r"\bdon't\s+(cover|include|pay)",  # "don't cover"
        r"\bdoesn't\s+(cover|include|pay)",
        r"\bwon't\s+(cover|include|pay)",
        r"\bisn't\s+(covered|included)",
        r"\baren't\s+(covered|included)",
        r"\bexcept\b",  # "except for"
        r"\bexcluding\b",
        r"\bexclude\b",
        r"\bwithout\s+coverage",  # "without coverage"
        r"\bwhat's\s+not\b",  # "what's not"
        r"\bwhat\s+is\s+not\b",  # "what is not"
        r"\bnot\s+covered\s+for\b",  # "not covered for"
    ]
    has_negation = any(re.search(pattern, query_lower) for pattern in negation_patterns)
    
    if has_negation:
        # Strong boost for exclusions when negation detected
        if section_lower == 'exclusions':
            boost += 8.0  # Maximum boost
            return boost / max_boost  # Early return with max score
        # Smaller boost for related sections
        elif section_lower in ['waiting_periods', 'limits']:
            boost += 3.0
    
    # ── Question Type Detection ────────────────────────────────────────────
    # Different question words indicate different intent
    
    # "How do I..." → Procedures, claims, processes
    if re.search(r'\bhow (do|can|to|should)\b', query_lower):
        if section_lower in ['claims', 'grievance']:
            boost += 5.0
        elif section_lower == 'general_terms':
            boost += 3.0
    
    # "When can/will..." → Timing, waiting periods
    if re.search(r'\bwhen (can|will|do|should)\b', query_lower):
        if section_lower in ['waiting_periods', 'claims']:
            boost += 5.0
    
    # "Where..." → Locations, network, grievance
    if re.search(r'\bwhere\b', query_lower):
        if section_lower in ['grievance', 'network_hospitals', 'claims']:
            boost += 5.0
    
    # "Why..." → Reasons, definitions, exclusions
    if re.search(r'\bwhy\b', query_lower):
        if section_lower in ['definitions', 'exclusions']:
            boost += 4.0
    
    # ── Section-Keyword Matching ──────────────────────────────────────────
    # (Original intent patterns preserved)
    
    # Coverage-related queries
    if any(w in query_lower for w in ['cover', 'covered', 'coverage', 'include', 'protect', 'benefit']):
        if not has_negation and section_lower == 'coverage':
            boost += 5.0
    
    # Limits-related queries
    if any(w in query_lower for w in ['limit', 'maximum', 'cap', 'amount', 'how much', 'max']):
        if section_lower == 'limits':
            boost += 5.0
    
    # Exclusion-related queries
    if any(w in query_lower for w in ['exclude', 'exclusion', 'not cover', 'exception', 'except']):
        if section_lower == 'exclusions':
            boost += 5.0
    
    # Claims/procedure queries
    if any(w in query_lower for w in ['claim', 'file', 'submit', 'process', 'procedure', 'apply']):
        if section_lower == 'claims':
            boost += 5.0
    
    # Waiting period queries
    if any(w in query_lower for w in ['wait', 'waiting', 'period', 'before', 'after']):
        if section_lower in ['waiting_periods', 'exclusions']:
            boost += 4.0
    
    # Definition queries
    if any(w in query_lower for w in ['define', 'definition', 'mean', 'what is', 'means']):
        if section_lower == 'definitions':
            boost += 4.0
    
    # Grievance/support queries
    if any(w in query_lower for w in ['contact', 'help', 'support', 'complaint', 'grievance', 'dispute']):
        if section_lower == 'grievance':
            boost += 5.0
    
    # Cancellation queries
    if any(w in query_lower for w in ['cancel', 'refund', 'terminate', 'discontinue']):
        if section_lower == 'general_terms':
            boost += 4.0
    
    # Hospital/network queries
    if any(w in query_lower for w in ['hospital', 'network', 'cashless', 'empanelled']):
        if section_lower in ['network_hospitals', 'claims']:
            boost += 4.0
    
    return boost / max_boost


def calculate_hybrid_score(
    entry: Dict[str, Any],
    semantic_similarity: float,
    keywords: List[str],
    query: str,
    use_semantic: bool = True
) -> float:
    """Calculate hybrid relevance score combining semantic + keyword + intent."""
    
    if use_semantic and semantic_similarity is not None:
        # Hybrid mode: 70% semantic + 20% keyword + 10% intent
        keyword_score = _calculate_keyword_score(entry, keywords, query)
        intent_score = _calculate_intent_boost(entry, query)
        
        total_score = (
            SEMANTIC_WEIGHT * semantic_similarity +
            KEYWORD_WEIGHT * keyword_score +
            INTENT_WEIGHT * intent_score
        )
    else:
        # Fallback to keyword-only mode (legacy behavior)
        keyword_score = _calculate_keyword_score(entry, keywords, query) * 50.0  # Denormalize
        intent_score = _calculate_intent_boost(entry, query) * 5.0  # Denormalize
        total_score = keyword_score + intent_score
    
    return total_score


def search_knowledge_base(
    query: str,
    policy_type: Optional[str] = None,
    max_results: int = CHUNK_SIZE
) -> List[Dict[str, Any]]:
    """
    Search the knowledge base for relevant entries using hybrid semantic + keyword search.
    
    Args:
        query: User's question or search query
        policy_type: Optional filter by policy type (Vehicle, Health, Life, Home)
        max_results: Maximum number of results to return
    
    Returns:
        List of relevant knowledge base entries with hybrid scores
    """
    kb = load_knowledge_base()
    
    if not kb:
        return []
    
    query_normalized = normalize_query(query)
    keywords = extract_keywords(query_normalized)
    
    # Filter by policy type if specified
    filtered_kb = kb
    filtered_indices = list(range(len(kb)))
    if policy_type:
        policy_type_key = TAB_TO_POLICY_TYPE.get(policy_type, policy_type.lower() + "_insurance")
        filtered_kb = []
        filtered_indices = []
        for idx, e in enumerate(kb):
            if e.get("policy_type") == policy_type_key:
                filtered_kb.append(e)
                filtered_indices.append(idx)
        logger.info(f"Filtered to {len(filtered_kb)} entries for {policy_type_key}")
    
    # Try to use semantic search with embeddings
    use_semantic = False
    semantic_similarities = None
    
    if EMBEDDINGS_AVAILABLE:
        kb_embeddings = _load_or_compute_kb_embeddings()
        model = _get_embedding_model()
        
        if kb_embeddings is not None and model is not None:
            try:
                # Encode query
                query_emb = model.encode([query_normalized], show_progress_bar=False, convert_to_numpy=True)[0]
                query_emb = query_emb / np.linalg.norm(query_emb)  # Normalize
                
                # Get embeddings for filtered entries
                if filtered_indices:
                    filtered_embeddings = kb_embeddings[filtered_indices]
                else:
                    filtered_embeddings = kb_embeddings
                
                # Compute cosine similarities (vectorized)
                semantic_similarities = np.dot(filtered_embeddings, query_emb)
                use_semantic = True
                
                logger.info(f"Semantic search enabled. Query: '{query_normalized[:50]}...'")
            except Exception as e:
                logger.warning(f"Semantic search failed, falling back to keyword: {e}")
    
    if not use_semantic:
        logger.info(f"Using keyword-only search. Keywords: {keywords}")
    
    # Score all entries with hybrid scoring
    scored_results = []
    for idx, entry in enumerate(filtered_kb):
        semantic_sim = float(semantic_similarities[idx]) if use_semantic else None
        
        score = calculate_hybrid_score(
            entry=entry,
            semantic_similarity=semantic_sim,
            keywords=keywords,
            query=query_normalized,
            use_semantic=use_semantic
        )
        
        if score > 0:
            scored_results.append({
                **entry,
                "_score": score,
                "_semantic_score": semantic_sim if use_semantic else None
            })
    
    # Sort by score descending and limit results
    scored_results.sort(key=lambda x: x["_score"], reverse=True)
    top_results = scored_results[:max_results]
    
    logger.info(
        f"Found {len(scored_results)} matches, returning top {len(top_results)}. "
        f"Top score: {top_results[0]['_score']:.3f}" if top_results else "No matches found."
    )
    
    return top_results


def get_all_by_section(
    section: str,
    policy_type: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Get all entries for a specific section."""
    kb = load_knowledge_base()
    
    results = [e for e in kb if e.get("section") == section]
    
    if policy_type:
        policy_type_key = TAB_TO_POLICY_TYPE.get(policy_type, policy_type.lower() + "_insurance")
        results = [e for e in results if e.get("policy_type") == policy_type_key]
    
    return results


def get_policy_summary(policy_type: str) -> str:
    """Get a brief summary of a policy type's key information."""
    kb = load_knowledge_base()
    policy_type_key = TAB_TO_POLICY_TYPE.get(policy_type, policy_type.lower() + "_insurance")
    
    entries = [e for e in kb if e.get("policy_type") == policy_type_key]
    
    if not entries:
        return f"No information available for {policy_type} insurance."
    
    # Get key sections
    coverage = [e for e in entries if e.get("section") == "coverage"]
    limits = [e for e in entries if e.get("section") == "limits"]
    exclusions = [e for e in entries if e.get("section") == "exclusions"]
    
    summary_parts = []
    
    # Product name
    product = entries[0].get("product", f"{policy_type} Insurance")
    summary_parts.append(f"**{product}**\n")
    
    # Key coverage points
    if coverage:
        summary_parts.append("**Key Coverage:**")
        for c in coverage[:5]:
            summary_parts.append(f"- {c.get('text', '')[:150]}...")
    
    # Limits
    if limits:
        summary_parts.append("\n**Limits:**")
        for l in limits[:3]:
            summary_parts.append(f"- {l.get('text', '')}")
    
    return "\n".join(summary_parts)


def retrieve_with_fallback(
    query: str,
    policy_type: Optional[str] = None,
    top_k: int = 10
) -> Dict[str, Any]:
    """
    Main retrieval function with formatted output for the AI router.
    
    Returns a dict compatible with the ai.py router expectations:
    {
        "context_text": str,  # Combined text from relevant entries
        "sources": List[Dict],  # Source information for each entry
        "source_type": str,  # "knowledge_base" or "no_match"
        "matched_sections": List[str]  # Sections that matched
    }
    """
    results = search_knowledge_base(query, policy_type, max_results=top_k)
    
    if not results:
        # Try without policy filter as fallback
        if policy_type:
            results = search_knowledge_base(query, policy_type=None, max_results=top_k)
    
    if not results:
        return {
            "context_text": "",
            "sources": [],
            "source_type": "no_match",
            "matched_sections": []
        }
    
    # Build context text
    context_parts = []
    sources = []
    matched_sections = set()
    
    for entry in results:
        # Format each entry
        product = entry.get("product", "Vantage Insurance")
        section = entry.get("section", "general")
        topic = entry.get("topic", "").replace("_", " ").title()
        text = entry.get("text", "")
        
        context_parts.append(f"[{product} - {section.title()}] {topic}: {text}")
        
        matched_sections.add(section)
        
        sources.append({
            "doc_id": entry.get("doc_id", ""),
            "product": product,
            "policy_type": entry.get("policy_type", ""),
            "section": section,
            "topic": topic,
            "source": product,
            "matched_sections": [section],
            "score": entry.get("_score", 0)
        })
    
    context_text = "\n\n".join(context_parts)
    
    return {
        "context_text": context_text,
        "sources": sources,
        "source_type": "knowledge_base",
        "matched_sections": list(matched_sections)
    }


# Alias for backward compatibility
async def retrieve_context_async(
    query: str,
    policy_type: Optional[str] = None,
    top_k: int = 10
) -> Dict[str, Any]:
    """Async wrapper for retrieve_with_fallback."""
    return retrieve_with_fallback(query, policy_type, top_k)


# Initialize on module load
load_knowledge_base()

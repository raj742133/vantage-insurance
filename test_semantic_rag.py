"""
Test script for hybrid semantic RAG implementation.
"""
import sys
sys.path.insert(0, 'server')

from services.simple_rag import search_knowledge_base, _load_or_compute_kb_embeddings, load_knowledge_base

def test_semantic_rag():
    print("=" * 70)
    print("HYBRID SEMANTIC RAG TEST")
    print("=" * 70)
    
    # Load knowledge base
    kb = load_knowledge_base()
    print(f"\n✓ Loaded {len(kb)} knowledge base entries")
    
    # Load/compute embeddings
    print("\n--- Loading Embeddings ---")
    embeddings = _load_or_compute_kb_embeddings()
    if embeddings is not None:
        print(f"✓ Embeddings ready: shape {embeddings.shape}")
    else:
        print("⚠ Embeddings not available (will use keyword-only mode)")
    
    # Test queries
    test_queries = [
        ("What's covered in health insurance?", "Health"),
        ("Am I covered if my basement floods?", "Home"),
        ("What are the exclusions for vehicle insurance?", "Vehicle"),
        ("hospital reimbursement", "Health"),  # Paraphrase test
        ("flood damage coverage", "Home"),  # Semantic test
    ]
    
    print("\n" + "=" * 70)
    print("RUNNING TEST QUERIES")
    print("=" * 70)
    
    for query, policy_type in test_queries:
        print(f"\n{'─' * 70}")
        print(f"Query: '{query}'")
        print(f"Policy Type: {policy_type}")
        print(f"{'─' * 70}")
        
        results = search_knowledge_base(query, policy_type=policy_type, max_results=3)
        
        if results:
            print(f"\nTop {len(results)} Results:")
            for i, result in enumerate(results, 1):
                score = result.get('_score', 0)
                sem_score = result.get('_semantic_score')
                section = result.get('section', 'unknown')
                topic = result.get('topic', 'unknown')
                text_preview = result.get('text', '')[:100] + "..."
                
                print(f"\n  [{i}] Score: {score:.3f}", end="")
                if sem_score is not None:
                    print(f" (semantic: {sem_score:.3f})", end="")
                print()
                print(f"      Section: {section} | Topic: {topic}")
                print(f"      Text: {text_preview}")
        else:
            print("\n  No results found.")
    
    print("\n" + "=" * 70)
    print("TEST COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    test_semantic_rag()

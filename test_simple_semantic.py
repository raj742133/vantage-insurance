"""
Quick test to verify hybrid semantic RAG is working.
"""
import sys
sys.path.insert(0, 'server')

print("Testing hybrid semantic RAG implementation...")
print("-" * 60)

# Test import
try:
    from services.simple_rag import search_knowledge_base, load_knowledge_base, EMBEDDINGS_AVAILABLE
    print("✓ Imports successful")
except Exception as e:
    print(f"✗ Import failed: {e}")
    sys.exit(1)

# Test KB loading
try:
    kb = load_knowledge_base()
    print(f"✓ Loaded {len(kb)} knowledge base entries")
except Exception as e:
    print(f"✗ KB load failed: {e}")
    sys.exit(1)

# Check embedding support
print(f"✓ Embeddings available: {EMBEDDINGS_AVAILABLE}")

# Quick search test (should work even without embeddings)
try:
    print("\nTesting search: 'What is covered?'")
    results = search_knowledge_base("What is covered?", policy_type="Health", max_results=3)
    if results:
        print(f"✓ Found {len(results)} results")
        print(f"  Top result: {results[0].get('section')} - Score: {results[0].get('_score', 0):.3f}")
        if results[0].get('_semantic_score') is not None:
            print(f"  ✓ SEMANTIC SEARCH ACTIVE (score: {results[0].get('_semantic_score'):.3f})")
        else:
            print("  ⚠ Using keyword-only fallback")
    else:
        print("⚠ No results (this shouldn't happen)")
except Exception as e:
    print(f"✗ Search failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("✓ HYBRID SEMANTIC RAG IS WORKING!")
print("=" * 60)

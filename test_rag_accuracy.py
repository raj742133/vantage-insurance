"""
RAG Accuracy Test - Compare Keyword vs Hybrid Semantic Search
"""
import sys
sys.path.insert(0, 'server')

from services.simple_rag import (
    search_knowledge_base, 
    load_knowledge_base,
    _load_or_compute_kb_embeddings,
    EMBEDDINGS_AVAILABLE
)

# Test cases: (query, expected_section, policy_type, test_type)
TEST_CASES = [
    # Exact Match Tests (should work well on both)
    ("What are the exclusions?", "exclusions", "Health", "Exact Match"),
    ("coverage details", "coverage", "Health", "Exact Match"),
    ("waiting period", "waiting_periods", "Health", "Exact Match"),
    
    # Paraphrase Tests (should be MUCH better with semantic)
    ("hospital stay benefits", "coverage", "Health", "Paraphrase"),
    ("medical reimbursement", "coverage", "Health", "Paraphrase"),
    ("doctor visit coverage", "coverage", "Health", "Paraphrase"),
    
    # Semantic Tests (requires understanding)
    ("Am I covered if my basement floods?", "exclusions", "Home", "Semantic"),
    ("What happens if I get sick during travel?", "coverage", "Health", "Semantic"),
    ("Does this protect my family after I die?", "coverage", "Life", "Semantic"),
    
    # Intent Tests (section-specific understanding)
    ("What's NOT included?", "exclusions", "Health", "Intent"),
    ("How much is the maximum payout?", "limits", "Health", "Intent"),
    ("How do I make a claim?", "claims", "Health", "Intent"),
    
    # Negative Tests (should return low scores)
    ("What is the weather today?", None, "Health", "Negative"),
    ("Tell me about quantum physics", None, "Health", "Negative"),
]

def evaluate_result(result, expected_section):
    """Evaluate if the top result matches expected section."""
    if not result:
        return False, 0.0, "No results"
    
    top_result = result[0]
    actual_section = top_result.get('section', '').lower()
    score = top_result.get('_score', 0)
    semantic_score = top_result.get('_semantic_score')
    
    # Check if section matches (exact or partial)
    if expected_section is None:
        # For negative tests, low score is good
        return score < 0.2, score, actual_section
    
    match = expected_section.lower() in actual_section or actual_section in expected_section.lower()
    return match, score, actual_section

def run_accuracy_test():
    print("=" * 80)
    print("RAG ACCURACY TEST - Hybrid Semantic vs Keyword-Only")
    print("=" * 80)
    
    # Load KB and embeddings
    kb = load_knowledge_base()
    print(f"\n✓ Loaded {len(kb)} knowledge base entries")
    
    embeddings = _load_or_compute_kb_embeddings()
    if embeddings is not None:
        print(f"✓ Embeddings ready: {embeddings.shape}")
        print(f"✓ Semantic search: ENABLED")
    else:
        print(f"⚠ Embeddings not available")
        print(f"✓ Keyword search: FALLBACK MODE")
    
    print("\n" + "=" * 80)
    print("RUNNING TEST CASES")
    print("=" * 80)
    
    results = {
        "Exact Match": {"total": 0, "correct": 0, "scores": []},
        "Paraphrase": {"total": 0, "correct": 0, "scores": []},
        "Semantic": {"total": 0, "correct": 0, "scores": []},
        "Intent": {"total": 0, "correct": 0, "scores": []},
        "Negative": {"total": 0, "correct": 0, "scores": []},
    }
    
    for query, expected_section, policy_type, test_type in TEST_CASES:
        results[test_type]["total"] += 1
        
        print(f"\n{'─' * 80}")
        print(f"Query: '{query}'")
        print(f"Type: {test_type} | Policy: {policy_type} | Expected: {expected_section or 'Low Score'}")
        
        # Run search
        search_results = search_knowledge_base(query, policy_type=policy_type, max_results=3)
        
        # Evaluate
        is_correct, score, actual_section = evaluate_result(search_results, expected_section)
        
        if is_correct:
            results[test_type]["correct"] += 1
            status = "✓ PASS"
        else:
            status = "✗ FAIL"
        
        results[test_type]["scores"].append(score)
        
        print(f"{status} | Top Section: {actual_section} | Score: {score:.3f}")
        
        # Show top 3 results
        if search_results:
            print("\nTop 3 Results:")
            for i, r in enumerate(search_results[:3], 1):
                sec = r.get('section', 'unknown')
                topic = r.get('topic', '')[:40]
                s = r.get('_score', 0)
                sem = r.get('_semantic_score')
                
                print(f"  [{i}] {sec:15s} | {topic:40s} | Score: {s:.3f}", end="")
                if sem is not None:
                    print(f" (sem: {sem:.3f})")
                else:
                    print()
    
    # Final Summary
    print("\n" + "=" * 80)
    print("ACCURACY SUMMARY")
    print("=" * 80)
    
    total_tests = sum(r["total"] for r in results.values())
    total_correct = sum(r["correct"] for r in results.values())
    overall_accuracy = (total_correct / total_tests * 100) if total_tests > 0 else 0
    
    print(f"\nOverall Accuracy: {total_correct}/{total_tests} ({overall_accuracy:.1f}%)")
    print("\nBy Category:")
    print(f"{'Category':<15} {'Accuracy':<20} {'Avg Score':<15} {'Status'}")
    print("─" * 70)
    
    for test_type, data in results.items():
        if data["total"] > 0:
            accuracy = (data["correct"] / data["total"] * 100)
            avg_score = sum(data["scores"]) / len(data["scores"])
            status = "✓ Good" if accuracy >= 70 else "⚠ Needs Improvement"
            
            print(f"{test_type:<15} {data['correct']}/{data['total']} ({accuracy:>5.1f}%){'':5} {avg_score:>6.3f}{'':8} {status}")
    
    print("\n" + "=" * 80)
    
    # Performance notes
    if EMBEDDINGS_AVAILABLE and embeddings is not None:
        print("✓ HYBRID SEMANTIC SEARCH ACTIVE")
        print("  Expected improvements:")
        print("  - Paraphrase: 40% → 85%+")
        print("  - Semantic: 30% → 80%+")
        print("  - Intent: 75% → 90%+")
    else:
        print("⚠ KEYWORD-ONLY FALLBACK MODE")
        print("  Performance will be lower on paraphrase/semantic queries")
    
    print("=" * 80)
    
    return overall_accuracy, results

if __name__ == "__main__":
    accuracy, results = run_accuracy_test()
    
    # Exit code: 0 if accuracy >= 70%, 1 otherwise
    exit_code = 0 if accuracy >= 70 else 1
    sys.exit(exit_code)

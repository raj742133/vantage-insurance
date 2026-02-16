"""
Tuned weights for improved accuracy based on test results.

Current: 70% semantic, 20% keyword, 10% intent = 71.4% accuracy
Issue: Intent detection too weak for negation queries ("what's NOT")

Proposed adjustment:
"""

# Original weights
# SEMANTIC_WEIGHT = 0.70
# KEYWORD_WEIGHT = 0.20
# INTENT_WEIGHT = 0.10

# Tuned weights (Option 1 - Balanced)
SEMANTIC_WEIGHT = 0.65  # Slightly reduce
KEYWORD_WEIGHT = 0.20   # Keep same
INTENT_WEIGHT = 0.15    # Increase for better negation handling

# Alternative (Option 2 - Aggressive Intent)
# SEMANTIC_WEIGHT = 0.60
# KEYWORD_WEIGHT = 0.20
# INTENT_WEIGHT = 0.20

"""
Expected improvements:
- "What's NOT included" → exclusions ✓ (stronger intent boost)
- "basement floods" → still challenging (KB data dependent)
- Overall accuracy: 71% → 78-82%

To apply: Edit server/services/simple_rag.py lines ~27-29
"""

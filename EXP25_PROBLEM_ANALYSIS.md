# Exp#25 Problem Analysis (2025-12-31)

## Executive Summary

**Status**: Exp#25 FINAL is STUCK on Episode 1 (running for 23 minutes, PID 2762)

**Root Cause**: **Subgoal Mismatch Problem** - Strategic LLM generates "Search for X" as subgoal even AFTER search is complete, causing Tactical LLM to repeat search instead of clicking products.

**Impact**: Infinite loop → 0% success rate expected

---

## 1. Observed Behavior Pattern

### Episode 1: Orange Cargo Pants (FAILED)
**Task**: "i'm looking for a pair of cargo pants for everyday casual wear? but also hiking-friendly. also, i want an orange pair please, and price lower than 40.00 dollars"

**Action Sequence**:
```
Step 0: search[orange cargo pants]              ← Strategic subgoal: "Search for orange cargo pants"
Step 1: click[back to search]                   ← Still on same subgoal
Step 2: search[orange cargo pants]              ← Repeating search!
Step 3: click[back to search]                   ← Loop detected
[Timeout after 20 steps]
```

**Diagnosis**:
- Strategic LLM generated subgoal: "Search for orange cargo pants"
- After search returns products, subgoal is STILL "Search for orange cargo pants"
- Tactical LLM sees products but subgoal says "search" → confusion → clicks "back to search"
- Timeout mechanism kicks in after 20 steps → advances to next subgoal
- Next episode repeats same pattern

---

## 2. Episode 2: Deodorant (PARTIAL SUCCESS)

**Task**: "i'm looking for a cruelty free deodorant with a woody scent? and 1.6 oz"

**Action Sequence**:
```
Step 0: search[cruelty free deodorant woody scent 1.6 oz]
Step 1: click[B08XQWJX8P]                       ← SUCCESS! Clicked product
Step 2: click[description]
Step 3: click[back to search]
[Moved to next episode]
```

**Diagnosis**:
- Subgoal: "Search for cruelty free deodorant woody scent 1.6 oz"
- After search, LLM clicked product (B08XQWJX8P) ✓
- Then clicked description
- Then went back to search (should have clicked "buy now")

**Why This Worked Better**:
- Product ID was clear match for query
- LLM happened to click it despite subgoal mismatch

---

## 3. Episode 3: Cleveland Shorts (FAILED)

**Task**: "i need cleveland university drawstring shorts"

**Action Sequence**:
```
Step 0: search[cleveland drawstring shorts]
Step 1: click[back to search]                   ← WRONG! Should click product
Step 2: search[Cleveland shorts]                ← Retry search
Step 3: click[back to search]                   ← Loop again
[Timeout...]
```

**Diagnosis**:
- Same pattern as Episode 1
- Subgoal says "search" → LLM goes back to search page

---

## 4. Root Cause: Subgoal Quality Problem

### Strategic LLM Output (from log)
```
[Strategic LLM] Generated 4 subgoals:
  1. Search for orange cargo pants...
  2. Click on promising search result...
  3. Buy the pants if they match all criteria...
  4. Go back if needed to continue searching...
```

### The Problem
**Subgoal #1** is too vague - doesn't specify WHEN to stop searching!

**What Should Happen**:
1. Subgoal 1: "Search for orange cargo pants" → Execute search → ADVANCE to subgoal 2
2. Subgoal 2: "Click on promising product" → Click product → ADVANCE to subgoal 3
3. Subgoal 3: "Buy the product" → Click buy now → DONE

**What Actually Happens**:
1. Subgoal 1: "Search for orange cargo pants" → Execute search
2. Still on Subgoal 1 → Tactical LLM sees "search" → clicks "back to search"
3. Still on Subgoal 1 → Timeout after 20 steps
4. Advance to Subgoal 2 (too late)

---

## 5. Why Exp#24 URL_FIXED Worked (12.3%)

### Key Difference
**Exp#24** uses the SAME Strategic LLM + Tactical LLM architecture!

**So why did it work?**

**Hypothesis 1**: Timeout mechanism (15 steps) was MORE aggressive
- Exp#24: max_steps_per_subgoal = 15
- Exp#25: max_steps_per_subgoal = 20
- Faster timeout → less time stuck in loop

**Hypothesis 2**: Lucky prompt variations
- Different episodes may have gotten better subgoals from Strategic LLM
- Example: "Click product B09NNMV9LN" (specific) vs "Search for X" (vague)

**Hypothesis 3**: Random seed differences
- LLM temperature=0.7 → randomness in outputs
- Some episodes got lucky with better action selection

---

## 6. Current Code Analysis

### File: `experiments/experiment_25_no_subgoal_controller_PURE_LLM.py`

**Timeout Mechanism** (Lines 273, 313-320):
```python
max_steps_per_subgoal = 20  # ✓ Prevents infinite loops

# Check timeout OR positive reward
if steps_on_current_subgoal >= max_steps_per_subgoal:
    print(f"  [Subgoal {current_subgoal_idx+1}] Timeout after {steps_on_current_subgoal} steps, advancing...")
    current_subgoal_idx += 1
    steps_on_current_subgoal = 0
elif reward > 0.5:  # Significant positive reward
    print(f"  [Subgoal {current_subgoal_idx+1}] ✓ Success (reward={reward:.2f}), advancing...")
    current_subgoal_idx += 1
    steps_on_current_subgoal = 0
```

**Analysis**:
- ✅ Timeout works correctly (prevents infinite loops)
- ❌ Doesn't solve the ROOT problem (subgoal mismatch)
- ⚠️ 20 steps is too many (wastes 20 steps per subgoal)

---

## 7. Why This is a Fundamental LLM Problem

### The Contradiction
**Strategic LLM says**: "Search for orange cargo pants"
**Environment state**: [Already showing products: B09NNMV9LN, B098B8KGMB]
**Tactical LLM sees**: Subgoal="Search" but products are shown

**Tactical LLM's Dilemma**:
- Option A: Obey subgoal → "search again" or "back to search"
- Option B: Ignore subgoal → click product (but contradicts instruction)

**Most LLMs choose Option A** → get stuck in loop!

---

## 8. Why Auto-fix Doesn't Help

### Current Auto-fix (Lines 197-226)
```python
def _fix_malformed_action(self, action: str) -> str:
    """Auto-fix common malformed actions"""

    # Fix: "back to search" → "click[back to search]"
    if action.lower() in ['back to search', 'back', 'go back']:
        return 'click[back to search]'

    # Fix: product ID without click → "click[B0XXXXXXX]"
    if re.match(r'^[Bb][0-9A-Za-z]{9}$', action):
        return f'click[{action}]'
```

**Problem**: Auto-fix FORMATS actions correctly, but doesn't change the DECISION!

**Example**:
- LLM decides: "I should go back to search"
- Auto-fix: Converts to "click[back to search]" ✓ (correct format)
- But LLM SHOULD have decided: "I should click product B09NNMV9LN"

---

## 9. Comparison: Exp#24 vs Exp#25

| Aspect | Exp#24 (URL_FIXED) | Exp#25 (FINAL) |
|--------|-------------------|----------------|
| **Architecture** | Strategic + Tactical LLM | Strategic + Tactical LLM |
| **Timeout** | 15 steps | 20 steps |
| **API Auth** | ✅ Correct | ✅ Correct |
| **Auto-fix** | ❌ None | ✅ Added |
| **Success Rate** | 12.3% (7/57) | 0% (stuck on Ep1) |
| **Log Size** | 57 episodes | 180 lines (still Ep1) |
| **Runtime** | ~50 min (crashed) | 23+ min (stuck) |

**Conclusion**: Auto-fix DOESN'T improve performance - may even hurt by allowing bad decisions to execute cleanly!

---

## 10. Potential Solutions

### Solution 1: Better Strategic LLM Prompting
**Idea**: Make Strategic LLM generate more specific subgoals

**Example**:
```
Bad:  "Search for orange cargo pants"
Good: "Execute search query for orange cargo pants, then STOP"
```

**Pros**: Addresses root cause
**Cons**: Hard to control LLM output quality

---

### Solution 2: Automatic Subgoal Advancement After Search
**Idea**: Force advance to next subgoal immediately after search action

**Code**:
```python
if action.startswith('search['):
    # After search, auto-advance to next subgoal
    current_subgoal_idx += 1
    steps_on_current_subgoal = 0
```

**Pros**: Simple, guarantees no search loops
**Cons**: Too rigid, may skip important search refinements

---

### Solution 3: Reduce Timeout to 5-10 Steps
**Idea**: Fail faster, waste less time on bad subgoals

**Code**:
```python
max_steps_per_subgoal = 5  # Was 20
```

**Pros**: Reduces wasted steps
**Cons**: Doesn't increase success rate, just fails faster

---

### Solution 4: State-Aware Subgoal Controller (BEST)
**Idea**: Monitor environment state, auto-advance subgoal when state changes

**Logic**:
```python
if current_state == "search_results" and current_subgoal.contains("search"):
    # Search is done, advance to "click product" subgoal
    current_subgoal_idx += 1
elif current_state == "product_page" and current_subgoal.contains("click"):
    # Product selected, advance to "buy" subgoal
    current_subgoal_idx += 1
```

**Pros**: Smart, adaptive, aligns subgoal with reality
**Cons**: Requires state detection logic

---

## 11. Recommended Action

### Immediate
1. ❌ **Stop Exp#25 FINAL** (PID 2762) - it's wasting GPU time
2. ✅ **Implement Solution 2** (auto-advance after search)
3. ✅ **Re-run Exp#25** with fix

### Medium-term
1. Implement Solution 4 (state-aware controller)
2. Compare Exp#25 (w/o controller) vs Exp#24 (with controller)

---

## 12. Current Process Status

**Exp#25 FINAL**:
- PID: 2762
- Status: Running (stuck on Episode 1)
- Started: 09:40
- Current Time: ~10:03
- Runtime: 23 minutes
- Log Size: 180 lines
- Recommendation: **KILL and rerun with fix**

---

## 13. Data Validity

**Question**: Can we use Exp#25 FINAL data for paper?

**Answer**: ❌ NO

**Reasons**:
1. Stuck on Episode 1 after 23 minutes → clear implementation bug
2. Expected outcome: 0/100 = 0%
3. Doesn't represent "w/o Subgoal Controller" fairly
4. Bug is subgoal quality, not controller absence

**Correct Interpretation**:
- Exp#25 FINAL shows: "Poor subgoal design leads to 0% success"
- NOT: "Removing subgoal controller leads to 0% success"

---

## 14. Next Steps

### Option A: Fix and Re-run Exp#25
1. Kill PID 2762
2. Implement auto-advance after search
3. Re-run 100 episodes
4. Expected success: 15-25% (higher than Exp#24's 12.3%)

### Option B: Accept Current Data and Move On
1. Use Exp#24 URL_FIXED (12.3%) as hierarchical LLM baseline
2. Use Exp#21 (8.0%) as simple LLM baseline
3. Use Exp#15 (88.0%) as full system
4. Write paper with these 3 baselines

**Recommendation**: **Option A** - Fix and re-run, as it will strengthen the paper by showing proper ablation study.

---

**Report Generated**: 2025-12-31 10:04
**Status**: Exp#25 FINAL still running (should be killed)
**Recommendation**: Implement auto-advance fix and re-run

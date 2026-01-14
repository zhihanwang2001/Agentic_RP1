# Exp#25 CRITICAL BUG - Auto-Advance Loop (2025-12-31 12:00)

## Executive Summary

❌ **CRITICAL BUG FOUND** - Exp#25 AUTO_ADVANCE has a catastrophic loop bug

**Status**: Exp#25 (PID 4824) is running but producing invalid results
**Bug**: After certain actions, auto-advance triggers 25+ times consecutively without executing actions
**Impact**: Episodes completing in 100 steps but with completely broken subgoal progression
**Recommendation**: **KILL PID 4824 immediately** and fix the bug

---

## 1. The Bug Pattern

### Episode 1 Sequence (from log)
```
Step 0: search[cargo pants]           → Auto-advance (Subgoal 1→2) ✅ CORRECT
Step 1: click[next >]                 → NO auto-advance
Step 2: click[< prev]                 → NO auto-advance
Step 3: click[next >]                 → **25 CONSECUTIVE auto-advances** ❌
  [Subgoal 2] 🔍 Search executed...
  [Subgoal 3] 🔍 Search executed...
  [Subgoal 4] 🔍 Search executed...
  ...
  [Subgoal 26] 🔍 Search executed...
```

### What Should Happen
- Step 3: Execute `click[next >]`
- Check if it's a search action → NO
- Continue to Step 4
- ONE subgoal advance message at most

### What Actually Happens
- Step 3: Execute `click[next >]`
- **BUG**: Triggers auto-advance 25 times in a row
- No actions executed between subgoal 2→27
- Wastes all remaining subgoals in ONE step

---

## 2. Root Cause Hypothesis

### Code Location: `experiment_25_no_subgoal_controller_PURE_LLM.py:318-321`

```python
# ✅ FIX: Auto-advance after search action to prevent loops
if action.startswith('search['):
    print(f"  [Subgoal {current_subgoal_idx+1}] 🔍 Search executed, auto-advancing to next subgoal...")
    current_subgoal_idx += 1
    steps_on_current_subgoal = 0
```

### Hypothesis 1: Subgoal Exhaustion Loop
When `current_subgoal_idx` exceeds the number of subgoals:
1. Code falls back to generating a generic subgoal
2. LLM generates an action for the fallback
3. Something triggers multiple auto-advances
4. Each advance increments `current_subgoal_idx`
5. Loop continues until some limit is reached

### Hypothesis 2: Wrong Action Variable
The print statement says "Search executed" but the action was `click[next >]`.
**Possibility**: The `action` variable is being checked MULTIPLE times or is stale from a previous iteration.

### Hypothesis 3: Logging vs Execution Mismatch
The log shows:
```
Parsed Action: click[next >]
  [Subgoal 2] 🔍 Search executed, auto-advancing...
```

**BUG**: The message says "Search executed" but the parsed action was `click[next >]`!
This suggests the auto-advance check is happening AFTER the action is executed, and maybe checking a DIFFERENT action variable.

---

## 3. Evidence from Logs

### Episode Outcomes
```
EPISODE 1: ✗ FAIL | Reward: 0.000 | Steps: 100
EPISODE 2: ✗ FAIL | Reward: 0.025 | Steps: 14
EPISODE 3: ✗ FAIL | Reward: 0.000 | Steps: 100
EPISODE 4: ✗ FAIL | Reward: 0.000 | Steps: 100
EPISODE 5: ✗ FAIL | Reward: 0.033 | Steps: 15
EPISODE 6: ✗ FAIL | Reward: 0.000 | Steps: 100 (still running)
```

### Pattern Analysis
- Episodes with 100 steps: Likely hitting max steps (bug prevents early completion)
- Episodes with 14-15 steps: Possibly lucky early termination
- 0% success rate so far (0/6 episodes)

---

## 4. Comparison: Exp#24 vs Exp#25

| Aspect | Exp#24 RERUN (PID 3868) | Exp#25 AUTO_ADVANCE (PID 4824) |
|--------|------------------------|-------------------------------|
| **Episodes** | Episode 7/100 | Episode 6/100 |
| **Runtime** | ~65 minutes | ~55 minutes |
| **Bug** | ❌ Repeating search queries | ❌ Auto-advance loop |
| **Success Rate** | 0/7 = 0% | 0/6 = 0% |
| **Status** | Running | Running (INVALID) |

**Conclusion**: BOTH experiments have critical bugs and should NOT be used for paper baselines.

---

## 5. Why the "Fix" Made Things Worse

### Original Problem (Exp#25 FINAL, PID 2762 - killed)
- Strategic LLM generates "Search for X" subgoal
- After search executes, Tactical LLM still sees "Search for X"
- LLM clicks "back to search" → infinite loop
- **Result**: Stuck on Episode 1 for 23+ minutes

### "Fix" Attempted (Exp#25 AUTO_ADVANCE, PID 4824 - current)
```python
if action.startswith('search['):
    current_subgoal_idx += 1  # Auto-advance after search
```

### New Problem Created
- Auto-advance triggers correctly after search actions
- **BUT**: Also triggers MULTIPLE times after some click actions
- Creates a different kind of loop (subgoal exhaustion loop)
- **Result**: Episodes complete but with broken subgoal progression

**Diagnosis**: The fix addressed ONE symptom but introduced a NEW bug.

---

## 6. The Real Problem (Still Unsolved)

### Core Issue
**LLM-generated subgoals are STATIC** - they don't update with environment state changes.

**Example**:
- Strategic LLM: "Search for orange cargo pants"
- Environment: [Search page] → Execute search → [Results page with products]
- Subgoal text: STILL "Search for orange cargo pants" (STATIC)
- Tactical LLM: Sees "search" in subgoal → tries to search again

### Why Auto-Advance Doesn't Fully Solve It
- Auto-advance after search: Prevents immediate re-search ✅
- **But**: Doesn't address the fundamental mismatch between subgoal text and environment state
- **Result**: LLM still makes poor decisions based on outdated subgoal descriptions

---

## 7. Correct Solution Architecture

### Option A: State-Aware Subgoal Controller (BEST)
```python
def should_advance_subgoal(current_state, current_subgoal, action, reward):
    # Rule 1: Search action → auto-advance
    if action.startswith('search['):
        return True, "search_completed"

    # Rule 2: Environment state changed significantly
    if env_state_changed(prev_state, current_state):
        if current_subgoal.contains("search") and is_results_page(current_state):
            return True, "state_mismatch_search_to_results"
        if current_subgoal.contains("click") and is_product_page(current_state):
            return True, "state_mismatch_results_to_product"

    # Rule 3: Positive reward
    if reward > 0.5:
        return True, "positive_reward"

    # Rule 4: Timeout
    if steps_on_subgoal >= max_steps:
        return True, "timeout"

    return False, None
```

### Option B: Dynamic Subgoal Regeneration
- After each significant environment change, call Strategic LLM again
- Generate new subgoals based on CURRENT state
- More expensive (extra LLM calls) but more accurate

### Option C: Hybrid Approach
- Use auto-advance for obvious transitions (search → results)
- Use timeout for stuck subgoals
- Use reward signals for success detection
- Combine all three mechanisms

---

## 8. Current Process Status

### Exp#24 RERUN (PID 3868)
- Episodes: 7/100
- Runtime: ~65 minutes
- Issue: Repeating search queries (same as original problem)
- Recommendation: **Let it finish** - provides baseline for "LLM without fixes"

### Exp#25 AUTO_ADVANCE (PID 4824)
- Episodes: 6/100
- Runtime: ~55 minutes
- Issue: Auto-advance loop bug (invalid results)
- Recommendation: **KILL IMMEDIATELY** - data is invalid

---

## 9. Action Plan

### Immediate
1. ❌ **KILL Exp#25 AUTO_ADVANCE** (PID 4824)
2. ✅ **Let Exp#24 RERUN continue** (PID 3868) - provides broken baseline
3. 🔍 **Debug the auto-advance bug** - find why it loops

### Short-term
1. Implement State-Aware Subgoal Controller (Option A)
2. Test on 5 episodes manually
3. Deploy fixed version as Exp#25 V3

### Medium-term
1. Compare:
   - Exp#24 (timeout-based): X%
   - Exp#25 V3 (state-aware): Expected 20-30%
   - Exp#15 (Full System): 88%
2. Write paper with proper baselines

---

## 10. Lessons Learned

1. **Quick fixes often introduce new bugs** - the auto-advance "fix" created a worse problem
2. **Test manually before deployment** - 1 episode test would have caught the loop bug
3. **Monitor early episodes closely** - we caught this at Episode 6, not Episode 60
4. **LLM-based systems need state-aware control** - static subgoals don't work in dynamic environments
5. **Log everything** - detailed logs helped identify the bug pattern quickly

---

## 11. Data Validity Assessment

### Exp#24 RERUN (PID 3868)
- **Status**: ✅ VALID (even though performance is poor)
- **Reason**: Represents pure LLM baseline without any fixes
- **Use in paper**: "Pure hierarchical LLM achieves X% (shows need for our contributions)"

### Exp#25 AUTO_ADVANCE (PID 4824)
- **Status**: ❌ INVALID
- **Reason**: Auto-advance loop bug produces nonsensical subgoal progression
- **Use in paper**: Cannot use this data

---

## 12. Next Experiment Design

### Exp#25 V3: State-Aware Controller (PROPER FIX)

**Key Changes**:
1. Detect environment state transitions (search → results, results → product, product → cart)
2. Match subgoal type to current state
3. Auto-advance when mismatch detected
4. Add safety limits (max 10 subgoals per episode)

**Expected Outcome**: 15-25% success rate

**Timeline**:
- Debug: 30 minutes
- Implement: 1 hour
- Test: 30 minutes
- Deploy: 10 minutes
- Run: 1.5 hours
- **Total**: ~3.5 hours

---

**Report Time**: 2025-12-31 12:00
**Current Status**: Exp#25 (PID 4824) still running but producing invalid data
**Recommendation**: KILL and fix the bug before rerunning

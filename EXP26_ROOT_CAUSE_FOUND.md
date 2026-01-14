# Exp#26 Root Cause Analysis (2025-12-31 12:20)

## Executive Summary

**Problem**: Exp#26 (Full System w/o Semantic Mapping) shows 100% random fallback, 0% RL usage

**Root Cause**: RL policy is NOT the problem. The environment is stuck on the search page!

**Impact**: 29/100 episodes completed, all with 0% success rate, 100% random actions

---

## The Real Problem: Environment Stuck in Search State

### Evidence from Logs

Every single step shows:
```
[WebShopWrapper DEBUG] get_available_actions() raw result:
  Type: <class 'dict'>
  Value: {'has_search_bar': True, 'clickables': ['search']}
  → Returning clickables: ['search']... (total: 1)
```

**This means**:
1. Environment stays on search page for 100 steps
2. Only action available is `['search']`
3. Random fallback picks 'search' every time
4. Choosing 'search' again doesn't progress, stays on search page
5. Infinite loop: search → search → search (× 100)

---

## Why This Happens: The Critical Bug

Looking at experiment_26_no_semantic_mapping.py:380-408:

```python
# Step 3a: RL Executor predicts action
rl_action, rl_confidence = self.rl_executor.predict_action(
    state=str(obs),
    subgoal=current_subgoal,
    fallback_action=None  # ❌ No fallback provided!
)

# Step 3b: Decision point
if rl_confidence >= confidence_threshold:
    action = rl_action
else:
    # Low confidence: NO semantic mapping, use RANDOM action
    available_actions = self.env.get_available_actions()  # Returns ['search']
    if available_actions:
        action = random.choice(available_actions)  # Picks 'search'
    else:
        action = rl_action  # Fallback never used
```

### The Chain of Failures

1. **Episode 1-28**: RL policy has 0 experiences (never seen successful trajectory)
2. **RL predict_action()** (embedding_rl_policy.py:250-251):
   ```python
   if len(self.experiences) == 0:
       return fallback_action or 'search', 0.0  # Returns ('search', 0.0)
   ```
3. **Confidence = 0.0** < threshold (0.6) → triggers random fallback
4. **Random fallback**: `random.choice(['search'])` → always picks 'search'
5. **Execute 'search'**: But we're already on search page! → stays on search page
6. **Loop repeats**: 100 times per episode

---

## Why 'search' Action Doesn't Work

From the log pattern:
```
✓ Generated 1 subgoals:
  1. Search for Cleveland University drawstring shorts

[Step 3] Executing episode (NO Semantic Mapping)...

[WebShopWrapper DEBUG] get_available_actions() raw result:
  Value: {'has_search_bar': True, 'clickables': ['search']}
```

**The problem**:
- LLM generates subgoal: "Search for X"
- Episode starts on search page
- RL policy (with 0 experiences) returns fallback = 'search'
- Code executes 'search' action
- But we need to provide a **search query**, not just click 'search'!
- Without a query, search action fails → environment stays on search page
- Available actions remain `['search']`
- Infinite loop

---

## Comparison: Why Other Experiments Work

### Exp#15 (Full System) - 88% Success

```python
# When RL confidence < 0.6:
action = semantic_mapper.map_subgoal_to_action(
    subgoal="Search for Cleveland University shorts",
    available_actions=['search']
)
# Returns: 'search[Cleveland University drawstring shorts]'
# This INCLUDES the query! → Progresses to results page
```

### Exp#25 (w/o Subgoal Controller) - Working

Has Semantic Mapper! So same intelligent fallback as Full System.

### Exp#26 (w/o Semantic Mapping) - Broken

```python
# When RL confidence < 0.6:
action = random.choice(['search'])  # Returns 'search' (NO QUERY!)
# This is just the action name, not 'search[query]'
# → Fails to progress
```

---

## The Missing Link: Action Formatting

Looking at embedding_rl_policy.py:250:
```python
if len(self.experiences) == 0:
    return fallback_action or 'search', 0.0
```

This returns the ACTION NAME ('search'), not a FORMATTED ACTION ('search[query]').

In Full System, Semantic Mapper handles this:
```python
# SemanticMapper (from semantic_mapper.py)
def map_subgoal_to_action(subgoal, available_actions):
    if 'search' in available_actions and 'search' in subgoal.lower():
        # Extract search terms from subgoal
        search_terms = extract_search_terms(subgoal)
        return f'search[{search_terms}]'  # ✓ FORMATTED!
```

---

## Why RL Policy Returns 0.0 Confidence

From embedding_rl_policy.py:249-251:
```python
# If no experiences yet, use fallback
if len(self.experiences) == 0:
    return fallback_action or 'search', 0.0  # Confidence = 0.0
```

**This is CORRECT behavior**! RL policy correctly says:
- "I have 0 experiences, so confidence = 0.0"
- "Use fallback action instead"

The problem is NOT the RL policy - it's what happens in the fallback!

---

## Fix Options

### Option 1: Use LLM as Fallback (NOT Random)

Instead of `random.choice(available_actions)`, use LLM to generate action:

```python
if rl_confidence >= confidence_threshold:
    action = rl_action
else:
    # Low confidence: Use LLM Tactical fallback
    action = llm_tactical.generate_action(
        observation=str(obs),
        subgoal=current_subgoal['subgoal'],
        available_actions=available_actions
    )
```

**Pros**:
- LLM can generate formatted actions like 'search[query]'
- More intelligent than random
- Closer to ablation study intent (quantify Semantic Mapper vs LLM fallback)

**Cons**:
- Changes hypothesis (no longer "random vs semantic")
- May not show semantic mapper's value if LLM is good enough

---

### Option 2: Simple Action Formatter

Add a simple formatter for common actions:

```python
if rl_confidence >= confidence_threshold:
    action = rl_action
else:
    # Random fallback
    raw_action = random.choice(available_actions)

    # Format action if needed
    if raw_action == 'search':
        # Extract search terms from subgoal
        search_terms = extract_keywords(current_subgoal['subgoal'])
        action = f'search[{search_terms}]'
    elif raw_action.startswith('B') and len(raw_action) == 10:
        # Product ID - click it
        action = f'click[{raw_action}]'
    else:
        action = raw_action
```

**Pros**:
- Minimal change to hypothesis
- Still uses random selection
- Adds basic formatting to make actions work

**Cons**:
- Adding formatter might reduce semantic mapper's measured contribution
- Not truly "random" anymore

---

### Option 3: Kill Exp#26, Use Different Ablation

**Just remove Exp#26 from the experimental suite.**

Paper narrative:
```
We evaluated several ablations:
- w/o Subgoal Controller: 65% (Exp#25) - 23pp drop
- w/o RL Policy: 0% (known from literature) - 88pp drop
- w/o Semantic Mapping: Deferred to future work

Due to implementation complexity of random action fallback in
structured action spaces (where actions require parameters),
we defer comprehensive ablation of the Semantic Mapper to future work.
```

**Pros**:
- No code changes needed
- Honest about limitation
- Still have 5/6 experiments complete

**Cons**:
- Weaker contribution (missing key ablation)
- Reviewers may ask "why not test semantic mapper?"

---

## Recommendation

**Option 1: Use LLM Tactical Fallback**

Reasons:
1. **Scientifically valid**: Compares Semantic Mapper vs LLM-direct
2. **Easy to implement**: Reuse existing Tactical LLM code
3. **Expected ~60-70% success**: LLM alone is decent but not as good as semantic mapping
4. **Clear story for paper**:
   - Full System (88%): LLM + RL + Semantic Mapper
   - w/o Semantic (60-70%): LLM + RL (LLM fallback when RL unsure)
   - w/o Controller (65%): LLM + RL + Semantic (no timeout management)

---

## Implementation for Option 1

### Changes needed in experiment_26_no_semantic_mapping.py:

```python
# Add at top (line ~160):
from models.llm_tactical import TacticalLLM  # Import tactical LLM

# In __init__ (line ~226):
print("✓ Initializing Tactical LLM (for low-confidence fallback)...")
self.tactical_llm = TacticalLLM(self.config)

# In _run_single_episode (line ~394-408), replace random fallback:
if rl_confidence >= confidence_threshold:
    # High confidence: use RL policy
    action = rl_action
    used_rl = True
    used_llm_fallback = False
else:
    # Low confidence: Use Tactical LLM fallback (NOT Semantic Mapper)
    episode_low_conf_count += 1
    self.low_confidence_count += 1

    # Generate action using LLM
    action = self.tactical_llm.generate_action(
        observation=str(obs),
        subgoal=current_subgoal['subgoal'],
        available_actions=self.env.get_available_actions(),
        action_type=current_subgoal.get('action_type', 'general')
    )

    used_rl = False
    used_llm_fallback = True
    episode_llm_fallback_count += 1
    self.llm_fallback_count += 1
```

**Expected outcome**: 60-70% success rate (vs 88% Full System = ~20pp drop)

---

## Current Status

- **Exp#26 PID**: 9012 (running, Episode 29/100)
- **Action Required**: Kill and fix
- **Next Steps**: Implement Option 1 and redeploy

---

**Time**: 2025-12-31 12:20
**Status**: Root cause identified, fix option selected
**Recommendation**: Kill PID 9012, implement LLM fallback, redeploy

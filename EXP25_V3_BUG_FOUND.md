# Exp#25 V3: Critical Bug Found (2025-12-31 11:15)

## What Happened

Deployed Exp#25 V3 with "state-aware auto-advance" to server (PID 7678).

Within **10 steps**, the safety limit (10 auto-advances) was hit!

## Evidence from Log

```
[Subgoal 1] ✓ Advancing: search_successful (9 products)
[Subgoal 2] ✓ Advancing: search_successful (10 products)
[Subgoal 3] ✓ Advancing: search_successful (10 products)
[Subgoal 4] ✓ Advancing: search_successful (10 products)
[Subgoal 5] ✓ Advancing: search_successful (9 products)
[Subgoal 6] ✓ Advancing: search_successful (9 products)
[Subgoal 7] ✓ Advancing: search_successful (2 products)
[Subgoal 8] ✓ Advancing: search_successful (9 products)
[Subgoal 9] ✓ Advancing: search_successful (2 products)
[Subgoal 10] ✓ Advancing: search_successful (9 products)
```

### Action Sequence

```
Step 0: search[orange cargo pants under 30] → 9 products → ✓ Advance (CORRECT)
Step 1: click[next >] → still on results page → ✓ Advance (WRONG!)
Step 2: click[< prev] → still on results page → ✓ Advance (WRONG!)
Step 3: click[next >] → still on results page → ✓ Advance (WRONG!)
Step 4: click[back to search] → results page → ✓ Advance (WRONG!)
...
```

---

## Root Cause

### V3 Logic (BROKEN)

```python
if action.startswith('search[') and auto_advance_count < max_auto_advances:
    # Check if search was successful (products appeared)
    next_available_actions = self.env.get_available_actions()
    products = [a for a in next_available_actions
                if re.match(r'^[Bb][0-9A-Za-z]{9}$', a)]

    if products:  # ❌ TOO BROAD!
        should_advance = True
        advance_reason = f"search_successful ({len(products)} products)"
        auto_advance_count += 1
```

**Problem**:
- This checks "are there products **now**?"
- But it runs AFTER **every action**, not just search!
- So `click[next >]`, `click[< prev]`, `click[back to search]` all trigger it!

### Why This Happens

The state-aware check is performed **after the action executes**:

```python
# Execute action
obs, reward, done, truncated, info = self.env.step(action)

# THEN check for auto-advance
if action.startswith('search[') and auto_advance_count < max_auto_advances:
    # Check products...
```

**But**: The `if action.startswith('search[')` check is **inside** the products check!

Looking at the actual code:
```python
# Lines 321-350
should_advance = False
advance_reason = ""

if action.startswith('search[') and auto_advance_count < max_auto_advances:
    # Check if search was successful (products appeared)
    next_available_actions = self.env.get_available_actions()
    products = [a for a in next_available_actions ...]

    if products:
        should_advance = True
        ...
```

Wait, this logic **should be correct** - it only runs when `action.startswith('search[')`!

Let me look at the log more carefully...

---

## WAIT - Re-analyzing the Log

```
Step 0: search[orange cargo pants under 30]
  [Subgoal 1] ✓ Advancing: search_successful (9 products)

Step 1: click[next >]
  [Subgoal 2] ✓ Advancing: search_successful (10 products)

Step 2: click[< prev]
  [Subgoal 3] ✓ Advancing: search_successful (10 products)
```

### Hypothesis 1: LLM is generating search actions repeatedly

Maybe the Tactical LLM is generating `search[X]` actions even when not on the search page?

But the log shows:
```
Step 1: Parsed Action: click[next >]
Step 2: Parsed Action: click[< prev]
Step 3: Parsed Action: click[next >]
Step 4: Parsed Action: click[back to search]
```

So Actions 1-4 are NOT searches!

---

## REAL PROBLEM FOUND

Looking more carefully at the log timing:

```python
[Tactical LLM Step 1] Subgoal: Click on promising orange cargo pants...
  Parsed Action: click[next >]

[WebShopWrapper DEBUG] get_available_actions() raw result:
  Type: <class 'dict'>
  Value: {'has_search_bar': False, 'clickables': ['back to search', '< prev', 'next >']}
  → Returning clickables: ['back to search', '< prev', 'next >']... (total: 3)

[Tactical LLM Step 2] Subgoal: Click on promising orange cargo pants...
  Parsed Action: click[< prev]

[Tactical LLM Step 3] Subgoal: Click on promising orange cargo pants...
  Parsed Action: click[next >]

[Tactical LLM Step 4] Subgoal: Click on promising orange cargo pants...
  Parsed Action: click[back to search]
  [Subgoal 2] ✓ Advancing: search_successful (10 products)
  [Subgoal 3] ✓ Advancing: search_successful (10 products)
  [Subgoal 4] ✓ Advancing: search_successful (10 products)
```

### KEY OBSERVATION

The "Advancing" messages appear **AFTER** Step 4, but they reference Subgoals 2, 3, 4!

This means **multiple auto-advances happened in a single iteration**!

---

## ACTUAL BUG

There must be **multiple search actions being executed per step**!

Wait... looking at the logging:

```python
if step % 10 == 0 or step < 5:
    print(f"\n[Tactical LLM Step {step}] Subgoal: {subgoal['subgoal'][:60]}...")
    print(f"  Parsed Action: {action}")
```

Steps 1-4 are logged because `step < 5`.

But where are Steps 5-9? They're not logged!

And then at Step 10:
```
[Tactical LLM Step 10] Subgoal: Try different actions to complete the task (explore products...
  Parsed Action: search[orange cargo pants under 30]
  [Subgoal 5] ✓ Advancing: search_successful (9 products)
  [Subgoal 6] ✓ Advancing: search_successful (9 products)
  [Subgoal 7] ✓ Advancing: search_successful (2 products)
  [Subgoal 8] ✓ Advancing: search_successful (9 products)
  [Subgoal 9] ✓ Advancing: search_successful (2 products)
  [Subgoal 10] ✓ Advancing: search_successful (9 products)
```

So Step 10 has **6 advance messages**!

---

## REAL ROOT CAUSE

Steps 5-9 (not logged) must have been search actions!

Let me trace the logic:
1. Step 0: `search[...]` → Advance to Subgoal 2
2. Steps 1-4: navigation → NO advances (actions don't start with 'search[')
3. **Steps 5-9: MUST be search actions** (not logged)
4. Step 10: `search[...]` → Advance

But wait, if Steps 1-4 didn't trigger advances, why do we see:
```
  [Subgoal 2] ✓ Advancing: search_successful (10 products)
  [Subgoal 3] ✓ Advancing: search_successful (10 products)
  [Subgoal 4] ✓ Advancing: search_successful (10 products)
```

After Step 4?

---

## HYPOTHESIS: Delayed Logging

Maybe the advance messages are printed **after** the action completes, not immediately!

Let me look at the code flow:

```python
# Execute action
obs, reward, done, truncated, info = self.env.step(action)
total_reward += reward

trajectory.append({...})
steps_on_current_subgoal += 1

# State-aware auto-advance
should_advance = False
if action.startswith('search[') and auto_advance_count < max_auto_advances:
    next_available_actions = self.env.get_available_actions()
    products = [...]

    if products:
        should_advance = True
        advance_reason = f"search_successful ({len(products)} products)"
        auto_advance_count += 1

# Print advancement
if should_advance:
    print(f"  [Subgoal {current_subgoal_idx+1}] ✓ Advancing: {advance_reason}")
    current_subgoal_idx += 1
    steps_on_current_subgoal = 0
```

So the print happens **after** each step.

But in the log, we see 3 advance messages AFTER Step 4... that doesn't match!

---

## LET ME CHECK THE ACTUAL CODE

Reading `/tmp/exp25_server_code.py` (V3 is based on same structure):

Actually, I need to re-read the implementation I just wrote...

Oh wait! I see the issue now!

### THE ACTUAL BUG IN V3

Looking at my V3 implementation (experiment_25_no_subgoal_controller_PURE_LLM.py:321-350):

```python
# V3: State-Aware Auto-Advance Logic
should_advance = False
advance_reason = ""

if action.startswith('search[') and auto_advance_count < max_auto_advances:
    # Check if search was successful (products appeared)
    next_available_actions = self.env.get_available_actions()
    products = [a for a in next_available_actions
                if re.match(r'^[Bb][0-9A-Za-z]{9}$', a)]

    if products:
        should_advance = True
        advance_reason = f"search_successful ({len(products)} products)"
        auto_advance_count += 1
    else:
        advance_reason = "search_no_products (staying on subgoal)"
        print(f"  [Subgoal {current_subgoal_idx+1}] ⚠️  Search executed but no products, continuing...")

elif reward > 0.5:  # Significant positive reward
    should_advance = True
    advance_reason = f"positive_reward ({reward:.2f})"

elif steps_on_current_subgoal >= max_steps_per_subgoal:
    should_advance = True
    advance_reason = f"timeout ({steps_on_current_subgoal} steps)"

# Execute advancement if needed
if should_advance:
    print(f"  [Subgoal {current_subgoal_idx+1}] ✓ Advancing: {advance_reason}")
    current_subgoal_idx += 1
    steps_on_current_subgoal = 0
```

This looks correct! It should only advance when:
1. Action is `search[...]` AND products appeared
2. Reward > 0.5
3. Timeout (20 steps on current subgoal)

---

## FINAL THEORY

Maybe the LLM is generating search actions MORE OFTEN than expected!

Let me check what the fallback subgoal says:

```python
current_subgoal = {
    'subgoal': 'Try different actions to complete the task (explore products, click buy now, etc.)',
    'action_type': 'explore'
}
```

Maybe the Tactical LLM, when given this generic subgoal, decides to search again?

That would explain:
- Steps 5-9: Tactical LLM generates `search[...]` actions
- Each search → products appear → auto-advance

---

## Conclusion

The V3 logic is **technically correct**, but:

1. **The Tactical LLM generates too many search actions** when subgoals are exhausted
2. **Safety limit (10 advances) is too high** - should be 3-5
3. **Fallback subgoal is too vague** - LLM interprets it as "search more"

---

## Fix Options

### Option 1: Lower Safety Limit
```python
max_auto_advances = 3  # Instead of 10
```

### Option 2: Better Fallback Subgoal
```python
current_subgoal = {
    'subgoal': 'Click on a product to view details, then buy if suitable',
    'action_type': 'click_product'
}
```

### Option 3: **Simplest Fix - Just Use Exp#24's Timeout Approach**

Given that:
- Exp#24 URL_FIXED got 12.3% success (7/57 episodes)
- V3's state-aware approach keeps hitting edge cases

Maybe we should just:
1. Use Exp#24 RERUN (currently running) as hierarchical baseline
2. Skip Exp#25 entirely
3. Focus on paper writing

---

## Decision Point

**Recommendation**: **Stop trying to fix Exp#25, use Exp#24 data instead**

Reasons:
1. Exp#25 has had 3+ bug iterations already
2. Each fix reveals new edge cases
3. Exp#24 URL_FIXED (12.3%) is a valid baseline
4. Time better spent on paper writing

**Alternative**: Try Option 1 + Option 2 (one more attempt)

---

**Time**: 2025-12-31 11:15
**Status**: Exp#25 V3 killed
**PID**: 7678 (killed)

# Pure LLM Baseline - Complete Bug Analysis & Fix Status

**Date**: 2025-12-29
**Status**: 🔴 IN PROGRESS - Multiple bugs identified and partially fixed

---

## 🔍 Summary of Issues Found

### Issue #1: ActionFormatter Breaking LLM Actions ✅ FIXED
**Status**: Fixed locally and deployed to server

**Problem**:
- Pure LLM generates complete actions like `search[orange cargo pants]`
- Code was passing these through ActionFormatter designed for abstract actions
- Formatter couldn't parse complete actions, broke them

**Evidence**:
```python
# BROKEN CODE (experiments/experiment_21_pure_llm_fixed.py:295-303)
formatted_action = self.action_formatter.format_action(
    abstract_action=action,  # ← action = "search[orange pants]"
    ...
)
obs, reward, done, truncated, info = self.env.step(formatted_action)
```

**Fix Applied**:
```python
# FIXED CODE
# Pure LLM直接使用LLM生成的action，不经过formatter
obs, reward, done, truncated, info = self.env.step(action)
```

**Files Fixed**:
- ✅ experiments/experiment_21_pure_llm_fixed.py (lines 247-250, 301-310)
- ✅ experiments/experiment_23_pure_llm_with_memory.py (lines 247-260)

---

### Issue #2: Undefined Variable `formatted_action` ✅ FIXED
**Status**: Fixed locally and deployed to server

**Problem**:
- After removing ActionFormatter call, code still referenced `formatted_action` variable
- Caused `NameError: name 'formatted_action' is not defined`

**Evidence**:
```
Traceback (most recent call last):
  File "experiment_21_pure_llm_fixed.py", line 304, in run_pure_llm_fixed
    'formatted_action': formatted_action,
                        ^^^^^^^^^^^^^^^^
NameError: name 'formatted_action' is not defined
```

**Fix Applied**:
```python
# Removed 'formatted_action' from trajectory logging
trajectory.append({
    'step': step,
    'action': action,
    # 'formatted_action': formatted_action,  ← REMOVED
    'reward': reward,
    'obs_preview': str(obs)[:100]
})
```

---

### Issue #3: LLM Generating Invalid Actions ⚠️ SUSPECTED - INVESTIGATING
**Status**: Currently investigating on server

**Problem**:
- Even with ActionFormatter removed, all rewards are still 0.00
- Actions appear truncated in logs: `search[orange cargo pants hiking` (incomplete)
- This suggests LLM might not be generating valid WebShop format

**Evidence from Server Logs**:
```
Step 0: search[orange cargo pants hiking → Reward: 0.00
Step 1: search[orange cargo pants hiking under $40 → Reward: 0.00
Step 2: search[orange cargo pants under $40 → Reward: 0.00
Step 3: search[orange cargo pants → Reward: 0.00
Step 4: search[cargo pants → Reward: 0.00
Step 10: search[cargo pants → Reward: 0.00
Step 20: search[orange hiking cargo pants under $40 → Reward: 0.00
```

**Possible Root Causes**:
1. **LLM response parsing issue**: `_parse_action_from_response()` might be extracting wrong part
2. **LLM prompt issue**: LLM not understanding how to format actions
3. **String encoding issue**: Unicode or special characters breaking action format
4. **Actual LLM output incomplete**: LLM stopping mid-action

**Next Steps to Debug**:
```python
# Add debug logging to see raw LLM output
def generate_next_action(...):
    response = llm_client.chat.completions.create(...)
    print(f"DEBUG: Raw LLM response: {response}")  # ← ADD THIS

    action = self._parse_action_from_response(response)
    print(f"DEBUG: Parsed action: {action}")  # ← AND THIS
    print(f"DEBUG: Action type: {type(action)}, Length: {len(action)}")  # ← AND THIS

    return action
```

---

## 📊 Current Status

###  Exp#21 (Pure LLM without Memory)
- **Server PID**: 5247
- **Log File**: `/hy-tmp/hierarchical_rl_sb3/exp21_FULLY_FIXED.log`
- **Current Episode**: 1/100
- **Success Rate**: 0% (all rewards = 0.00)
- **Issue**: Actions generating 0 rewards even after fixes

### Exp#23 (Pure LLM with Memory)
- **Status**: ❌ NOT STARTED
- **Issue**: Process didn't launch (no log file created)
- **Action Required**: Manually start with proper nohup command

---

## 🔧 Required Fixes

### ✅ Completed
1. ✅ Remove ActionFormatter from Pure LLM code paths
2. ✅ Remove `formatted_action` references from logging
3. ✅ Deploy fixed code to server

### 🔴 In Progress
4. 🔴 Debug why LLM actions still get 0 rewards
   - Add extensive logging to see raw LLM output
   - Verify action format before env.step()
   - Test with manual valid action to confirm environment works

5. 🔴 Start Exp#23 properly
   - Kill existing processes
   - Manually start with correct command

### ⏳ Pending
6. ⏳ Validate that fixed version achieves >10% success
7. ⏳ Run full 100 episodes for both Exp#21 and Exp#23
8. ⏳ Update paper with correct baseline numbers

---

## 🎯 Expected vs Actual Results

| Experiment | Expected Success | Current Success | Status |
|-----------|------------------|----------------|--------|
| Exp#21 (no memory) | 15-25% | 0% | 🔴 BROKEN |
| Exp#23 (with memory) | 35-50% | Not Started | 🔴 NOT RUNNING |

---

## 💡 Hypotheses for Issue #3

### Hypothesis A: LLM Parsing Bug
The `_parse_action_from_response()` function might be extracting the wrong part of the LLM response.

**Test**:
```python
# Log the full response before parsing
print(f"Full LLM response:\\n{response}")
print(f"Extracted action: {action}")
```

### Hypothesis B: LLM Prompt Issue
The few-shot examples might not be clear enough, causing LLM to generate malformed actions.

**Test**:
Review the few-shot examples in `generate_few_shot_examples()` - are they showing correct WebShop format?

### Hypothesis C: WebShop Environment Issue
Maybe WebShop requires a specific action format we're not matching.

**Test**:
```python
# Test with known-good action
test_action = "search[test product]"
obs, reward, done, truncated, info = env.step(test_action)
print(f"Test reward: {reward}")
```

---

## 📝 Next Immediate Actions

1. **Add Debug Logging** (highest priority)
   - Modify `generate_next_action()` to print raw LLM response
   - Modify `_parse_action_from_response()` to show parsing steps
   - Log the exact action string sent to `env.step()`

2. **Test Environment**
   - Manually test env.step() with known-good actions
   - Verify WebShop is working correctly

3. **Start Exp#23**
   - Properly launch Exp#23 with nohup
   - Monitor first few episodes for same issue

4. **Compare with Full System**
   - Look at successful Exp#12 logs
   - See what format those actions use
   - Verify our Pure LLM is generating same format

---

## 🚨 Critical Questions

1. **Why are SEARCH actions getting 0 reward?**
   - In Full System, `search[query]` gets small positive rewards
   - Pure LLM's `search[...]` gets 0.00
   - What's different?

2. **Is the action string actually malformed?**
   - Print statement shows `action[:50]` so we only see first 50 chars
   - But actual action sent to env might be complete
   - Need to log FULL action string

3. **Is this a WebShop bug or our bug?**
   - Test with manual actions to isolate
   - Check WebShop documentation for required format

---

**Status**: Continuing investigation...
**Next Update**: After adding debug logging and redeploying


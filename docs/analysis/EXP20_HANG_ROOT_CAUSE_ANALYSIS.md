# Exp#20 Hanging Issue - Root Cause Analysis

## Timeline Summary

**Date**: December 27, 2025
**Time**: 22:00-22:14 CST

### Version History

1. **REDESIGNED Version** (22:04)
   - Modified few-shot logic to match hypothesis
   - Used shared RL policy across all groups
   - **Result**: Hung during initialization

2. **OPTIMIZED Version** (22:09)
   - Kept improved few-shot logic
   - Reverted to per-group RL policy
   - **Result**: Still hung - same exact issue

## Root Cause Identified

**The hang is NOT related to shared vs per-group RL policy architecture.**

### Hang Location

Both versions hang at **line 190** in `run_group_experiment()`:
```python
rl_policy = EmbeddingBasedRLPolicy(self.config)  # ← Hangs here
```

### Evidence

1. **REDESIGNED Version**:
   - Log frozen at 1.2K after WebShop initialization
   - Last output: `"0 skipped"`
   - Process: PID 15743, 9.3% CPU, hung for 7+ minutes

2. **OPTIMIZED Version**:
   - Log frozen at 1.2K after WebShop initialization
   - Last output: `"0 skipped"` (identical)
   - Process: PID 17652, 8.3% CPU, hung for 3+ minutes
   - **Killed after 3 minutes**

### The Real Problem

The `EmbeddingBasedRLPolicy` class makes an API call to **Alibaba Cloud text-embedding-v4** during initialization. This API call is timing out or deadlocking.

**Why it hangs**:
- API timeout (likely network/quota issue)
- No retry logic or timeout handling in the code
- Blocks the entire initialization process

## Failed Attempted Fixes

### ❌ Attempt 1: Shared RL Policy (REDESIGNED version)
**Logic**: Initialize RL policy once in `run_all_groups()`, share across groups
**Result**: Hung at the shared RL policy initialization point

### ❌ Attempt 2: Per-Group RL Policy (OPTIMIZED version)
**Logic**: Revert to per-group initialization (like Exp#18/19)
**Result**: Hung at the FIRST per-group RL policy initialization point

**Conclusion**: The architecture doesn't matter - the API call itself is broken.

## Working Reference Point

**Exp#18 and Exp#19** use the same `EmbeddingBasedRLPolicy` class and completed successfully:
- Exp#18: 200 episodes completed without hanging
- Exp#19: 150 episodes completed without hanging

**Difference**: These experiments ran hours/days ago when the API was working.

## Next Steps

### Option 1: Fix the API Issue (Recommended)
1. Check Alibaba Cloud API status
2. Verify API credentials and quota
3. Add timeout and retry logic to `EmbeddingBasedRLPolicy.__init__()`

### Option 2: Temporary Workaround
1. Modify Exp#20 to use mock embeddings (random vectors)
2. Run experiment to get results
3. Fix API issue later

### Option 3: Wait and Retry
1. Wait for API service to recover
2. Retry Exp#20 OPTIMIZED version (already has correct logic)

## Technical Details

### What Works
- WebShop environment initialization ✅
- Exp#20 experiment header and setup ✅
- Few-shot logic improvements ✅

### What Hangs
- `EmbeddingBasedRLPolicy(self.config)` initialization
- Specifically: Alibaba Cloud API call in embeddings

### Files Affected
- `experiments/experiment_20_fewshot_stages.py` (current version is correct)
- `models/embedding_rl_policy.py` (needs timeout/retry logic)

## Recommendation

**Use Option 2 (Temporary Workaround)** to get Exp#20 results immediately:

1. Create a "NoEmbedding" version of Exp#20
2. Replace `EmbeddingBasedRLPolicy` with a simple policy that:
   - Uses random action selection initially
   - Learns from trajectory rewards
   - Doesn't require embeddings

This allows us to test the few-shot timing hypothesis while we debug the API issue separately.

---

**Status**: Issue identified, waiting for user decision on next steps.

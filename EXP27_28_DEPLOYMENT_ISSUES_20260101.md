# Exp#27 & Exp#28 Deployment Issues Report (2026-01-01 10:20)

## Critical Issues Discovered

### Issue #1: Exp#27 Showing 0% Success Rate ❌

**Observation**:
```
Episode 15/50: 0/15 = 0.0%
Episode 16/50: 0/16 = 0.0%
RL Usage: 0/100 (0.0%)
```

**Expected**:
- Full System configuration should achieve 85-90% success rate
- RL should be used when confidence > 0.6

**Root Cause Analysis**:
This 0% success rate with 0% RL usage suggests Exp#27 may be:
1. Using an old/incorrect version of the code
2. Missing critical components (RL Policy, Semantic Mapper, or Subgoal Controller)
3. Have misconfigured WebShopWrapper initialization

**Impact**:
- Exp#27 results will be invalid for TNNLS publication
- Cannot demonstrate multi-seed robustness

### Issue #2: Exp#28 Failed to Start ❌

**Error**:
```
python: can't open file '/root/experiments/experiment_28_full_system_seed456.py': [Errno 2] No such file or directory
```

**Root Cause**:
The `cd /hy-tmp/hierarchical_rl_sb3` command in the background SSH session didn't persist. The second `nohup` command executed from `/root/` instead of `/hy-tmp/hierarchical_rl_sb3/`.

**Impact**:
- Exp#28 never started
- Only have 1 seed (Seed 42 from Exp#15) instead of required 3 seeds

---

## Deployment History

### Attempt #1: Parallel Start (10:14)
```bash
nohup python -u experiments/experiment_27_full_system_seed123.py > exp27_seed123.log 2>&1 &
nohup python -u experiments/experiment_28_full_system_seed456.py > exp28_seed456.log 2>&1 &
```

**Result**:
- Exp#27: Started (PID 20017) but showing 0% success
- Exp#28: Path error, never started

### Attempt #2: Manual Exp#28 Start (10:17)
```bash
cd /hy-tmp/hierarchical_rl_sb3 && nohup python -u experiments/experiment_28_full_system_seed456.py ...
```

**Result**:
- Failed due to cd not persisting in background shell

---

## Diagnosis Actions Needed

### For Exp#27 (Currently Running with 0% Success)

**Priority: P0 - CRITICAL**

1. **Verify Code Version**:
   ```bash
   ssh server "head -20 /hy-tmp/hierarchical_rl_sb3/experiments/experiment_27_full_system_seed123.py"
   ```
   - Check if it's the FIXED version (without `seed` parameter to WebShopWrapper)
   - Verify it imports all Full System components

2. **Check Component Initialization**:
   ```bash
   ssh server "grep -A 5 'Initialize ALL components' /hy-tmp/hierarchical_rl_sb3/experiments/experiment_27_full_system_seed123.py"
   ```
   - Confirm LLMPlanner, RLPolicy, SemanticMapper, SubgoalController are initialized

3. **Analyze Log for Errors**:
   ```bash
   ssh server "grep -i 'error\|exception\|traceback' /hy-tmp/hierarchical_rl_sb3/exp27_seed123.log"
   ```

4. **Decision Point**:
   - If code is correct but 0% success: Let it continue, may improve over time
   - If code is wrong: STOP immediately, redeploy fixed version

### For Exp#28 (Never Started)

**Priority: P0 - CRITICAL**

1. **Verify File Exists**:
   ```bash
   ssh server "ls -lh /hy-tmp/hierarchical_rl_sb3/experiments/experiment_28_full_system_seed456.py"
   ```

2. **Start with Absolute Path**:
   ```bash
   cd /hy-tmp/hierarchical_rl_sb3 && \
   nohup python -u /hy-tmp/hierarchical_rl_sb3/experiments/experiment_28_full_system_seed456.py > exp28_seed456.log 2>&1 &
   ```

---

## Recommended Next Steps

### Immediate (Next 10 minutes)

1. **Diagnose Exp#27**:
   - Read first 50 lines of experiment file to verify code
   - Check for import errors or component initialization issues
   - If wrong code: STOP process, redeploy correct version

2. **Fix & Start Exp#28**:
   - Use absolute path to avoid cd persistence issues
   - Verify startup with 30-second wait and log check

### Short-term (Next 1 hour)

3. **Monitor Both Experiments**:
   - Exp#27: Should show >0% RL usage and some successes by Episode 20
   - Exp#28: Should start successfully and show similar pattern

4. **Contingency Planning**:
   - If both fail: Need root cause analysis of Full System code
   - If Exp#27 succeeds later: May indicate RL learning warmup period
   - If only Exp#28 succeeds: Use Exp#28 + Exp#15 for 2-seed validation

### Medium-term (Next 4 hours)

5. **Multi-Seed Validation Plan**:
   - **Best case**: Exp#27 + Exp#28 both succeed → Have 3 seeds (42, 123, 456)
   - **Good case**: 1 succeeds → Rerun failed one + have 2 seeds minimum
   - **Bad case**: Both fail → Debug Full System code, restart both

---

## Context: Why Multi-Seed Matters for TNNLS

**IEEE TNNLS Publication Requirements**:
- **Statistical Robustness**: Must demonstrate results are not seed-dependent
- **Minimum**: 3 different random seeds with statistical analysis (mean ± std)
- **Ideal**: 5+ seeds with confidence intervals

**Current Status**:
- **Completed**: Exp#15 (Seed 42): 88% success ✅
- **In Progress**: Exp#27 (Seed 123): 0% so far (concerning) ⚠️
- **Failed to Start**: Exp#28 (Seed 456): Not running ❌

**Publication Impact**:
- 1 seed only: NOT publishable in TNNLS
- 2 seeds: Marginal (reviewers may request more)
- 3 seeds: Minimum acceptable
- 5 seeds: Strong, preferred

---

## Technical Details

### Expected Exp#27/28 Behavior (Full System)

**Component Usage Pattern**:
```python
# RL confidence > 0.6 → Use RL action
if rl_confidence > 0.6:
    action = rl_action
    rl_usage_count += 1
else:
    # Use Semantic Mapper
    action, conf = semantic_mapper.map_subgoal_to_action(...)
```

**Expected Metrics** (based on Exp#15):
- Success Rate: 85-90%
- RL Usage: 40-60% (increases over episodes as RL learns)
- Average Steps: 25-35 per episode

**Current Exp#27 Anomaly**:
- Success Rate: 0%
- RL Usage: 0% (should be >0% even early on)
- This suggests RL Policy is never meeting confidence threshold OR not being called

### File Integrity Check

**Exp#27 File Should Contain** (lines 74-82):
```python
# Initialize ALL components (Full System)
llm_planner = LLMPlanner(config)
rl_policy = EmbeddingBasedRLPolicy(config)
semantic_mapper = SemanticMapper(config)
example_manager = FewShotExampleManager(config)
feedback_analyzer = RLFeedbackAnalyzer(window_size=10)
prompt_optimizer = AdaptivePromptOptimizer(initial_strategy="conservative")
action_formatter = RealWebShopActionFormatter(env)
subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)
```

**Critical Difference from Pure LLM Baselines**:
- Exp#21 (Pure LLM): Only LLMPlanner, no RL/Semantic components → 8% success
- Exp#27 (Full System): ALL 9 components → Should be 85-90% success

If Exp#27 has 0% and 0 RL usage, it may be accidentally using Pure LLM code.

---

## Timeline

| Time | Event | Status |
|------|-------|--------|
| 10:14 | Exp#27 started (PID 20017) | ✅ Running |
| 10:14 | Exp#28 attempted to start | ❌ Path error |
| 10:16 | Exp#27 Episode 4: 0/4 = 0.0% | ⚠️ Anomalous |
| 10:17 | Exp#28 manual restart attempt | ❌ Failed (cd issue) |
| 10:20 | Exp#27 Episode 16: 0/16 = 0.0% | 🚨 Critical concern |
| 10:20 | **THIS REPORT CREATED** | 📝 |

**Next Checkpoint**: 10:30 (10 more minutes to see if Exp#27 shows any success)

---

## Files Involved

**Local (Mac)**:
- `/Users/harry./Desktop/AgenticRL2LLM/rp1_hierarchical_rl_llm_planning/experiments/experiment_27_full_system_seed123.py` (FIXED)
- `/Users/harry./Desktop/AgenticRL2LLM/rp1_hierarchical_rl_llm_planning/experiments/experiment_28_full_system_seed456.py` (FIXED)
- `/Users/harry./Desktop/AgenticRL2LLM/rp1_hierarchical_rl_llm_planning/exp27_28_FIXED.tar.gz`

**Server (i-2.gpushare.com:59825)**:
- `/hy-tmp/hierarchical_rl_sb3/experiments/experiment_27_full_system_seed123.py` (May be old version)
- `/hy-tmp/hierarchical_rl_sb3/experiments/experiment_28_full_system_seed456.py` (May be old version)
- `/hy-tmp/hierarchical_rl_sb3/exp27_seed123.log` (40KB, showing 0% success)
- `/hy-tmp/hierarchical_rl_sb3/exp28_seed456.log` (Error: file not found)

---

**Report Generated**: 2026-01-01 10:20
**Status**: CRITICAL - Both experiments have issues
**Action Required**: Immediate diagnosis and corrective action

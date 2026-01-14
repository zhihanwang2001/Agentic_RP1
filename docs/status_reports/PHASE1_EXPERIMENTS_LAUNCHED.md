# Phase 1 Ablation Study Experiments Launched

**Launch Time:** 2025-12-27 11:41
**Status:** ✅ All 3 experiments running simultaneously
**Expected Completion:** ~13:00-13:30 (1.5-2 hours)

---

## Running Experiments

| Exp# | Config | PID | Episodes | Purpose | Status |
|------|--------|-----|----------|---------|--------|
| **#13** | Config B - Pure LLM | 4351 | 50 | Validate RL Policy contribution | ✅ Running |
| **#14** | Config C - No Few-shot | 4352 | 50 | Few-shot at early RL training stage | ✅ Running |
| **#16** | Config D - High Threshold (0.8) | 4354 | 50 | Threshold sensitivity analysis | ✅ Running |

**Total Episodes Running:** 150 (50 per experiment)

---

## Experiment Details

### Experiment #13: Config B - Pure LLM Baseline

**Purpose:** Quantify RL Policy's contribution by removing it entirely

**Configuration:**
- ✅ LLM Planning (Subgoal generation)
- ✅ Semantic Mapping (Subgoal-to-action)
- ❌ **NO RL Policy** (pure fallback to semantic mapping)
- ❌ NO RL learning

**Expected Results:**
- Lower success rate than Config A (Full System)
- Demonstrates that RL policy adds significant value
- Will quantify the performance gap: Config A (with RL) vs Config B (without RL)

**Key Metrics to Compare:**
- Success Rate: Expect < 48% (Config A baseline)
- RL Usage: 0% (no RL policy)
- Steps: Possibly longer (less efficient)

**Files:**
- Script: `experiments/experiment_13_config_b_pure_llm.py`
- Log: `logs/exp13_20251227_114*.log`
- Results: `experiments/results/exp13_config_b_pure_llm_*.json`

---

### Experiment #14: Config C - No Few-shot from Scratch

**Purpose:** Test Few-shot learning's value at the beginning of RL training

**Configuration:**
- ✅ LLM Planning
- ✅ RL Policy (learning from scratch)
- ✅ Subgoal Rewards
- ✅ Semantic Mapping
- ❌ **NO Few-shot Examples** (from episode 1)

**Difference from Exp#12 A2:**
- Exp#12 A2: Tested few-shot absence in episodes 51-100 (late stage, RL already learned)
- **Exp#14**: Tests few-shot absence in episodes 1-50 (early stage, RL is learning)

**Expected Results:**
- Possibly lower initial success rate (episodes 1-20)
- RL might learn more slowly without few-shot guidance
- Will show if few-shot helps "bootstrap" RL learning

**Key Question:** Does few-shot learning matter more at the beginning or doesn't matter much?

**Files:**
- Script: `experiments/experiment_14_config_c_no_fewshot.py`
- Log: `logs/exp14_20251227_114*.log`
- Results: `experiments/results/exp14_config_c_no_fewshot_*.json`

---

### Experiment #16: Config D - High RL Confidence Threshold

**Purpose:** Test sensitivity to RL confidence threshold parameter

**Configuration:**
- ✅ Full System (all components)
- 🔄 **Threshold = 0.8** (vs baseline 0.6)

**Mechanism:**
- Baseline (0.6): RL used when confidence > 0.6
- **Config D (0.8)**: RL used only when confidence > 0.8 (stricter)

**Expected Results:**
- Lower RL usage (stricter threshold → RL selected less often)
- Possibly lower performance (LLM used more, which is less reliable)
- Will demonstrate that threshold=0.6 is a good balance

**Hypothesis:**
- Threshold too low (e.g., 0.4): RL used too early when not confident → bad decisions
- **Threshold 0.6 (baseline)**: Good balance
- Threshold too high (0.8): RL rarely used → miss opportunities for better decisions

**Files:**
- Script: `experiments/experiment_16_config_d_high_threshold.py`
- Log: `logs/exp16_20251227_114*.log`
- Results: `experiments/results/exp16_config_d_high_threshold_*.json`

---

## Monitoring Progress

### Check if experiments are still running:
```bash
ssh -p 59825 root@i-2.gpushare.com
# Password: bpCaah3auwMUeWcfmpW9UMUREzD2yYFc

cd /hy-tmp/hierarchical_rl_sb3
ps aux | grep -E 'experiment_(13|14|16)' | grep -v grep
```

### Watch real-time progress:
```bash
# Exp#13 progress
tail -f logs/exp13_*.log

# Exp#14 progress
tail -f logs/exp14_*.log

# Exp#16 progress
tail -f logs/exp16_*.log
```

### Quick status check (count completed episodes):
```bash
cd /hy-tmp/hierarchical_rl_sb3

# Exp#13 progress
grep -c "Result:" logs/exp13_*.log

# Exp#14 progress
grep -c "Result:" logs/exp14_*.log

# Exp#16 progress
grep -c "Result:" logs/exp16_*.log
```

### Check success rates so far:
```bash
# Exp#13
grep "Result:" logs/exp13_*.log | grep -c "SUCCESS"

# Exp#14
grep "Result:" logs/exp14_*.log | grep -c "SUCCESS"

# Exp#16
grep "Result:" logs/exp16_*.log | grep -c "SUCCESS"
```

---

## Timeline

| Time | Event |
|------|-------|
| 11:41 | All 3 experiments launched |
| ~12:00 | Check initial progress (first 10-15 episodes) |
| ~12:30 | Midpoint check (20-25 episodes completed) |
| ~13:00-13:30 | Expected completion (all 150 episodes) |

**Average time per episode:** ~1 minute
**Total time:** ~50-70 minutes per experiment (in parallel)

---

## What Happens After Completion?

### 1. Download Results (Automatic)
All experiments automatically save results to:
```
experiments/results/exp13_config_b_pure_llm_YYYYMMDD_HHMMSS.json
experiments/results/exp14_config_c_no_fewshot_YYYYMMDD_HHMMSS.json
experiments/results/exp16_config_d_high_threshold_YYYYMMDD_HHMMSS.json
```

### 2. Analysis Tasks
Once all complete:
- Compare Config B (no RL) vs Config A (full system) → RL contribution
- Compare Config C (no few-shot) vs Config A → Few-shot value at early stage
- Compare Config D (threshold 0.8) vs Config A → Threshold sensitivity

### 3. Generate Final Ablation Study Table

| Config | Description | Success Rate | Avg Reward | RL Usage | Status |
|--------|-------------|-------------|-----------|----------|--------|
| **A** | Full System (Episodes 1-50) | 48% | 1.400 | 0.6% | ✅ Done (Exp#11) |
| **A** | Full System (Episodes 51-100) | 88% | 1.244 | 68.9% | ✅ Done (Exp#15) |
| **A1** | With Few-shot (50 eps) | 86% | 1.161 | 79.8% | ✅ Done (Exp#12) |
| **A2** | Without Few-shot (late, 50 eps) | 92% | 1.195 | 64.3% | ✅ Done (Exp#12) |
| **B** | Pure LLM (No RL) | ? | ? | 0% | ⏳ Running (Exp#13) |
| **C** | No Few-shot (early, 50 eps) | ? | ? | ? | ⏳ Running (Exp#14) |
| **D** | High Threshold (0.8) | ? | ? | ? | ⏳ Running (Exp#16) |

---

## Expected Insights

### From Exp#13 (Config B - No RL):
- **If B << A:** RL policy provides huge benefit
- **If B ≈ A:** RL policy not adding much value (unexpected!)
- **Most likely:** B will be 20-30% success rate, proving RL's value

### From Exp#14 (Config C - No Few-shot early):
- **If C << A:** Few-shot crucial for bootstrapping RL learning
- **If C ≈ A:** Few-shot doesn't matter much at early stage
- **Combined with Exp#12 A2 (no few-shot late):** Full picture of few-shot's role

### From Exp#16 (Config D - High threshold):
- **If D << A:** 0.6 threshold is optimal, 0.8 too strict
- **If D ≈ A:** System robust to threshold choice
- **Validates:** Hyperparameter choice in Config A

---

## Next Steps After Completion

1. **Wait ~1.5 hours** for all experiments to finish
2. **Download results** from server
3. **Analyze data** and generate comparison plots:
   - Success rate comparison
   - RL usage patterns
   - Learning curves
4. **Generate paper-ready figures**:
   - Ablation study table
   - Bar charts comparing configs
   - Learning curve plots
5. **Write results section** of paper

---

## Troubleshooting

### If an experiment hangs or fails:

```bash
# Check process status
ps aux | grep experiment_13
ps aux | grep experiment_14
ps aux | grep experiment_16

# Check last few lines of log for errors
tail -50 logs/exp13_*.log
tail -50 logs/exp14_*.log
tail -50 logs/exp16_*.log

# If needed, restart a failed experiment
cd /hy-tmp/hierarchical_rl_sb3
nohup python3 experiments/experiment_13_config_b_pure_llm.py > logs/exp13_restart_$(date +%Y%m%d_%H%M%S).log 2>&1 &
```

### If you need to stop an experiment:
```bash
# Stop Exp#13
kill 4351

# Stop Exp#14
kill 4352

# Stop Exp#16
kill 4354

# Or stop all
kill 4351 4352 4354
```

---

## Summary

✅ **What's Running:** 3 ablation study experiments (150 episodes total)
⏱️ **When Done:** ~13:00-13:30 today
📊 **Purpose:** Complete the ablation study for paper
🎯 **Goal:** Quantify contribution of each system component

**Status:** All experiments successfully launched and running in parallel!

---

**Document Created:** 2025-12-27 11:45
**Last Updated:** 2025-12-27 11:45
**Next Check:** 2025-12-27 12:30 (progress update)

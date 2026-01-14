# Experiment Status Update (2025-12-31 18:50)

## Currently Running on Server

Based on latest process check, the following experiments are confirmed running:

### 1. **Exp#25 V4 PURE_LLM** (PID 8057)
- **File**: `experiment_25_no_subgoal_controller_PURE_LLM.py`
- **Purpose**: Hierarchical LLM Baseline (NO RL)
- **Started**: 2025-12-31 11:19
- **Runtime**: ~7.5 hours
- **Last known progress**: Episode 37/100
- **Status**: ✅ Running normally

### 2. **Exp#25 Ablation** (PID 8828)
- **File**: `experiment_25_no_subgoal_controller.py`
- **Purpose**: Full System w/o Subgoal Controller (WITH RL)
- **Started**: 2025-12-31 12:10
- **Runtime**: ~6.7 hours
- **Status**: ✅ Running (just started earlier today)

### 3. **Exp#26 Ablation** (PID 9012)
- **File**: `experiment_26_no_semantic_mapping.py`
- **Purpose**: Full System w/o Semantic Mapping (WITH RL)
- **Started**: 2025-12-31 12:11
- **Runtime**: ~6.6 hours
- **Status**: ⚠️ Running BUT has known bug (100% random fallback)
- **Action Required**: Kill and fix

## Experiment Suite Progress

| Exp | Purpose | Architecture | Expected | Status | Episodes | Progress |
|-----|---------|--------------|----------|--------|----------|----------|
| Exp#21 | Simple LLM | Pure LLM | 8% | ✅ Complete | 100/100 | 100% |
| Exp#10-A | Few-shot | Full + Examples | 35% | ✅ Complete | 20/20 | 100% |
| Exp#24 | Hierarchical LLM | Strategic+Tactical | ~12% | ❌ Not Running | 0/100 | 0% |
| Exp#25 V4 | Hierarchical LLM | Strategic+Tactical | ~12% | 🔄 Running | 37/100 | 37% |
| Exp#15 | Full System | All Components | 88% | ✅ Complete | 50/50 | 100% |
| Exp#25 Abl | w/o Controller | Full-Subgoal | ~65% | 🔄 Running | ?/100 | ? |
| Exp#26 Abl | w/o Semantic | Full-Semantic | ~70% | ⚠️ Buggy | ?/100 | ? |

## Issues Identified

### Exp#24 Not Running
- Process not found on server
- Need to check what happened (crashed or completed?)
- Fallback: Use Exp#25 V4 PURE_LLM (37/100 complete)

### Exp#26 Has Critical Bug
- Known issue: 100% random fallback, 0% RL usage
- Environment stuck on search page
- Random fallback returns 'search' without query → infinite loop
- **Must kill PID 9012 and deploy fixed version**

## Next Actions

### Immediate (Now):
1. **Check Exp#24 FIXED status** - Was it deployed? Did it crash?
2. **Kill Exp#26 (PID 9012)** - Has critical bug
3. **Monitor Exp#25 Ablation** - Check logs to verify it's working correctly

### Short-term (Today):
4. **Fix and redeploy Exp#26** with Action Formatter
5. **Verify Exp#24 FIXED deployment** or use Exp#25 V4 as fallback

### Medium-term (Tomorrow):
6. **Let Exp#25 V4 complete** (~12 hours remaining)
7. **Complete all ablation studies**

---

**Update Time**: 2025-12-31 18:50
**Next Check**: 2025-12-31 20:00 (90 minutes)

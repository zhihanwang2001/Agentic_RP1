# Git Commit History and Task Tracking

## Purpose
This document tracks all git commits, next steps, and pending issues due to context length limitations. Each section should be updated before and after each commit.

---

## 🚨 CRITICAL DISCOVERY (2026-01-01)

**Route A vs Route B Experiment Results**:
- ✅ **Route A (Bypass Semantic Mapper)**: 87.3% success rate (Exp#29-31)
- ❌ **Route B (Use Semantic Mapper)**: 39.7% success rate (Exp#32-34)
- **Gap**: -47.6% (Semantic Mapper HURTS performance!)

**Key Findings**:
1. **Loop Detection** is the PRIMARY innovation (+35-40% from 48% → 87%)
2. **Semantic Mapper** should be REMOVED (negative contribution)
3. **LLM Direct Actions** work better than intermediate mapping

**Documents**:
- `ROUTE_A_B_EXECUTIVE_SUMMARY.md` (简明总结)
- `FINAL_ROUTE_A_B_ANALYSIS_20260101.md` (完整分析)
- `ROUTE_A_B_ROOT_CAUSE_ANALYSIS.md` (技术细节)

**Results**: `experiments/results/route_a_b_comparison_20260101/` (6个实验, 600 episodes)

---

## 🎯 README.md REWRITE COMPLETE (2026-01-01)

**Status**: ✅ COMPLETE

**What Changed**:
- **Archived old README**: Saved to `README_ARCHIVE_20260101.md` (Chinese theoretical background)
- **New README focus**: Loop Detection as PRIMARY innovation (not Semantic Mapper)
- **Results updated**: 87.3% success rate (Route A), 39.7% (Route B)
- **Negative result documented**: Semantic Mapper hurts performance (-47.6%)
- **Architecture revised**: 9-component system with Loop Detection highlighted

**New Content**:
- Title: "Breaking the Loop: Robust Decision Making with Loop Detection"
- Key Innovation: Loop Detection & Escape mechanism (+35-40%)
- Performance Summary: Route A vs Route B comparison table
- Component Attribution: Baseline 48% → +Loop Detection → 87%
- Lessons Learned: Simplicity > Complexity
- Future Directions: Extended seed validation, domain transfer

**Files Modified**:
- `README.md`: Complete rewrite (539 lines)
- `README_ARCHIVE_20260101.md`: Backup of original

**Documentation Links**:
- Route A vs B Executive Summary
- Final Analysis (FINAL_ROUTE_A_B_ANALYSIS_20260101.md)
- Root Cause Analysis (ROUTE_A_B_ROOT_CAUSE_ANALYSIS.md)
- Session Summary (SESSION_SUMMARY_20260101_ROUTE_A_B.md)

**Ready for**: Git commit + IEEE TNNLS paper revision

---

## Commit History

### Commit #1: WebShop Environment Setup & Bug Fixes (2025-12-24)

**Status**: ✅ Ready to Commit

**What was committed**:
- Complete WebShop environment setup with dependency resolution
- Bug #14 Fix: LLMPlanner API parameter mismatch in experiment_10_ablation_study.py
- Bug #15 Fix: Java 21 upgrade documentation (server-side completed)
- Bug #16 Fix: spaCy language model installation via Mac → server transfer
- Comprehensive documentation in docs/WEBSHOP_SETUP_GUIDE.md
- Experiment tracking in EXPERIMENT_PLAN.md
- Core model implementations: semantic_mapper.py, embedding_rl_policy.py, llm_planner.py
- 10 experiment scripts (experiment_01 through experiment_10)
- Configuration files and environment wrappers

**Files Modified** (4):
- config/config.yaml
- env/webshop_simple.py
- models/llm_planner.py
- models/rl_executor.py

**Files Added** (32):
- 7 model files (models/*.py)
- 10 experiment scripts (experiments/experiment_*.py)
- 4 analysis documents (experiments/analysis/*.md)
- 5 environment files (env/*.py, env/webshop/*.json)
- 3 documentation files (docs/*.md, EXPERIMENT_PLAN.md)
- 3 setup scripts (setup_*.sh, requirements.txt)

**Dependency Chain Resolved**:
1. Python packages: gym==0.26.2, selenium, beautifulsoup4, pyserini, spacy, etc. (23+ packages)
2. System: Java 21 (upgraded from Java 17)
3. NLP model: spaCy en_core_web_sm-3.7.1
4. Verification: WebShop import successful ✅

**Testing Completed**:
- ✅ Java 21 installation verified (openjdk version "21.0.9")
- ✅ spaCy model installation verified
- ✅ WebShop import test passed: "WebShop导入成功!"
- ✅ Bug #17 Fix: Missing Lucene search index (2025-12-24 17:15)
- ✅ Full environment functionality test passed (reset/step with real observations)

---

## Next Steps (Priority Order)

### Immediate (Must Do Before Next Commit)
1. ~~**Test WebShop Environment on Server**~~ ✅ COMPLETED (2025-12-24 17:15)
   - All 4 tests passed: import, init, reset, step
   - Observations are REAL text (213+ chars), NOT random numpy arrays
   - Location: Server i-2.gpushare.com at /hy-tmp/hierarchical_rl_sb3

2. ~~**Verify Real vs Mock Environment**~~ ✅ COMPLETED (2025-12-24 17:15)
   - WebShop loads successfully with Lucene search index
   - Observations: "WebShop [SEP] Instruction: [SEP] hello, i'm looking for a pair of cargo pants..."
   - Confirmed NOT using mock mode (would show random 768-dim vectors)

3. **Update TODO.md Status**
   - Mark completed tasks from Section 1 (环境搭建) and Section 2.3 (子目标映射)

4. **Document Bug #17 in gitlist.md** ✅ COMPLETED
   - Added to WEBSHOP_SETUP_GUIDE.md with full fix process
   - Updated gitlist.md with verification results

### High Priority (Next Session)
1. **Re-run Experiment #9 with Real WebShop**
   - Previous result (60% success) was from mock environment (INVALID)
   - Script: experiments/experiment_09_final_all_bugs_fixed.py
   - Expected: Different results than random baseline

2. **Re-run Experiment #10 with Real WebShop**
   - Ablation study must use real environment for valid comparisons
   - Script: experiments/experiment_10_ablation_study.py
   - Expected: Clear performance differences between configurations

3. **Generate Experiment Visualizations**
   - Learning curves for Exp#9
   - Ablation study comparison charts for Exp#10
   - Save to experiments/results/figures/

### Medium Priority
1. Execute Experiment #11 (100-episode long-term training)
2. Execute Experiment #12 (Strategy comparison)
3. Execute Experiment #13 (Few-shot learning effect)
4. Update README.md with validated experimental results

---

## Pending Issues & Technical Debt

### Critical Issues
1. ~~**Mock Environment Results are Invalid**~~ ✅ RESOLVED (2025-12-24 17:15)
   - Issue: Exp#9 and Exp#10 used mock environment (webshop_wrapper.py lines 109-125)
   - Evidence: `np.random.random(768)` for observations, random rewards
   - Impact: 60% success rate from Exp#9 was meaningless
   - Root Cause: Bug #17 - Missing Lucene search index caused WebShop to fail initialization
   - Resolution: Built Lucene index (100 products), symlinked to `indexes/` directory
   - **Status**: WebShop now fully functional with REAL observations
   - **Next**: Must re-run Exp#9 and Exp#10 with real WebShop environment

2. **Server Configuration**
   - Correct server: ssh -p 59825 root@i-2.gpushare.com
   - Password: bpCaah3auwMUeWcfmpW9UMUREzD2yYFc
   - Working directory: /hy-tmp/hierarchical_rl_sb3
   - ⚠️ DO NOT use sclab server (internal.sclab.cn)

### Known Limitations
1. **Network Connectivity**
   - Server has issues downloading from GitHub/spaCy CDN
   - Workaround: Download on Mac → scp transfer → server install
   - Affected: Large model files, pip packages from GitHub

2. **Java Version Dependency**
   - pyserini REQUIRES Java 21 (not 17 or 11)
   - Must set: `export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64`
   - Warning message (safe to ignore): "Using incubator modules: jdk.incubator.vector"

3. **gym vs gymnasium**
   - WebShop uses deprecated gym (2022), not modern gymnasium
   - Cannot upgrade due to API incompatibilities
   - Causes NumPy 2.0 warnings (safe to ignore)

### Technical Debt
- [ ] Embedding cache persistence (avoid redundant API calls)
- [ ] WebShop reward shaping optimization (rewards may be too sparse)
- [ ] Multi-GPU support for parallel experiments
- [ ] Automatic hyperparameter tuning

---

## Pre-Commit Testing Checklist

Before each git commit, verify:

### Environment Tests
- [ ] WebShop import succeeds: `from web_agent_site.envs import WebAgentTextEnv`
- [ ] Java version correct: `java -version` shows 21.x.x
- [ ] spaCy model available: `python3 -c "import spacy; nlp = spacy.load('en_core_web_sm'); print('OK')"`
- [ ] PYTHONPATH set: `export PYTHONPATH=/hy-tmp/hierarchical_rl_sb3/env/webshop:$PYTHONPATH`
- [ ] JAVA_HOME set: `export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64`

### Code Tests
- [ ] No syntax errors: `python3 -m py_compile <modified_file.py>`
- [ ] Configuration loads: Test config.yaml parsing
- [ ] LLM API connection: Test with simple prompt
- [ ] Embedding API connection: Test with simple text

### Documentation Tests
- [ ] gitlist.md updated with new commit info
- [ ] EXPERIMENT_PLAN.md reflects current progress
- [ ] TODO.md tasks marked completed/pending accurately
- [ ] All file paths referenced in docs are correct

### Experiment Validation (if running experiments)
- [ ] Log files saved to correct location
- [ ] Results JSON contains all expected fields
- [ ] Success rate is NOT exactly 5% or random (indicates mock mode)
- [ ] Episode count matches expected number

---

## Known Working Commands (Reference)

### Server Connection
```bash
ssh -p 59825 root@i-2.gpushare.com
# Password: bpCaah3auwMUeWcfmpW9UMUREzD2yYFc
cd /hy-tmp/hierarchical_rl_sb3
```

### Environment Setup
```bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export PYTHONPATH=/hy-tmp/hierarchical_rl_sb3/env/webshop:$PYTHONPATH
```

### WebShop Verification
```bash
python3 -c 'from web_agent_site.envs import WebAgentTextEnv; print("✅ WebShop导入成功!")'
```

### File Transfer (Mac → Server)
```bash
scp -P 59825 /local/path/file.whl root@i-2.gpushare.com:/hy-tmp/
```

---

## Context for Next Session

**What we just completed** (2025-12-24):
- Fixed all 4 critical bugs preventing WebShop from working (Bug #14-17)
- Bug #17: Built Lucene search index (100 products) and symlinked to `indexes/`
- ✅ VERIFIED: WebShop environment fully functional with REAL observations
- ✅ VERIFIED: All 4 tests passed (import, init, reset, step)
- ✅ VERIFIED: Observations are real text (213+ chars), NOT random numpy arrays
- Created comprehensive documentation in WEBSHOP_SETUP_GUIDE.md and gitlist.md

**What's ready for next steps**:
- ✅ WebShop environment verified and ready for real experiments
- ✅ All dependencies installed: Python packages → Java 21 → spaCy model → Lucene index
- ✅ Environment produces REAL observations: "WebShop [SEP] Instruction: [SEP] hello, i'm looking for a pair of cargo pants..."

**Critical context**:
- ALL previous Exp#9 and Exp#10 results are INVALID (used mock environment due to Bug #17)
- MUST re-run both experiments with real WebShop to get valid data for paper
- Mock mode was triggered by missing Lucene index (now fixed)
- User wants git workflow with pre-commit testing due to context limits

**Last tested timestamp**: 2025-12-24 17:15 (WebShop environment fully verified)

---

**Last Updated**: 2025-12-24 (Initial creation)
**Next Update**: After Commit #1 and environment verification testing

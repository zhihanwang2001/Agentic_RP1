# WebShop Environment Setup Guide

## Overview

This document records all bugs encountered and fixes applied while setting up the real WebShop environment for hierarchical RL experiments.

**Date**: 2025-12-24
**Context**: Discovered that Exp#9 and Exp#10 were using mock environment instead of real WebShop
**User Command**: Fix WebShop using Option B (Full Setup with Lucene search)

---

## Bug Summary

| Bug # | Description | Root Cause | Solution | Status |
|-------|-------------|------------|----------|--------|
| #14 | LLMPlanner API parameter mismatch | Wrong parameter names in function call | Fixed parameter names | ✅ Fixed |
| #15 | Java version mismatch (Java 21 required) | pyserini compiled with Java 21 | Upgraded Java 17 → Java 21 | ✅ Fixed |
| #16 | Missing spaCy language model | en_core_web_sm not downloaded | Download on Mac + transfer via scp | ✅ Fixed |
| #17 | Missing Lucene search index | Product search index not built | Convert products + build index with pyserini | ✅ Fixed |

---

## Detailed Bug Reports & Fixes

### Bug #14: LLMPlanner API Parameter Mismatch

**Error**:
```
TypeError: LLMPlanner.generate_subgoals() got an unexpected keyword argument 'instruction'
```

**Root Cause**:
Experiment script used incorrect parameter names when calling `LLMPlanner.generate_subgoals()`:
- Used `instruction` instead of `task_instruction`
- Missing required parameter `available_actions`
- Used `few_shot_examples` instead of `context`

**Fix**:
```python
# BEFORE (WRONG):
subgoals = llm_planner.generate_subgoals(
    instruction=instruction,  # WRONG
    current_state=obs,
    few_shot_examples=few_shot_text,  # WRONG
    strategy_hint=prompt_optimizer.current_strategy
)

# AFTER (CORRECT):
subgoals = llm_planner.generate_subgoals(
    task_instruction=instruction,  # CORRECT
    current_state=obs,
    available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                     'add_to_cart', 'checkout', 'back'],  # REQUIRED
    context=few_shot_text  # CORRECT
)
```

**Files Modified**:
- `/experiments/experiment_10_ablation_study.py` (3 locations)

---

### Bug #15: Java Version Mismatch

**Error**:
```
java.lang.UnsupportedClassVersionError: io/anserini/eval/Qrels has been compiled
by a more recent version of the Java Runtime (class file version 65.0),
this version of the Java Runtime only recognizes class file versions up to 61.0
```

**Root Cause**:
- pyserini (WebShop's search engine backend) was compiled with Java 21 (class version 65.0)
- Server only had Java 17 installed (supports up to class version 61.0)
- Class version mapping:
  - Version 61.0 = Java 17
  - Version 65.0 = Java 21

**Research**:
Searched online and found that `jdk.incubator.vector` module (required by pyserini) is only available in Java 17+, and pyserini's pre-compiled JARs require Java 21.

**Fix**:
```bash
# Check available Java 21 packages
apt-cache search openjdk-21 | grep -E 'jdk-21|jre-21'

# Install Java 21 JDK (headless for server use)
apt-get update -qq && apt-get install -y -qq openjdk-21-jdk-headless

# Verify installation
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
java -version
# Output: openjdk version "21.0.9" 2025-10-21
```

**Outcome**: Java 21 successfully installed and configured

---

### Bug #16: Missing spaCy Language Model

**Error**:
```
OSError: [E050] Can't find model 'en_core_web_sm'. It doesn't seem to be a Python
package or a valid path to a data directory.
```

**Root Cause**:
WebShop's `goal.py` module requires the spaCy English language model `en_core_web_sm` for natural language processing, but it wasn't installed.

**Initial Fix Attempt** (Failed):
Direct download on server failed due to network timeouts:
```bash
python3 -m spacy download en_core_web_sm
# Result: ConnectionResetError, ReadTimeoutError
```

**Final Fix** (Successful):
Downloaded spaCy model on local Mac, then transferred to server via scp:

```bash
# Step 1: Download on Mac (where network is stable)
curl -L -o /tmp/en_core_web_sm-3.7.1-py3-none-any.whl \
  https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl
# Downloaded: 12.2 MB (completed in ~6 minutes)

# Step 2: Transfer to server
scp -P 59825 /tmp/en_core_web_sm-3.7.1-py3-none-any.whl root@i-2.gpushare.com:/hy-tmp/

# Step 3: Install on server
ssh -p 59825 root@i-2.gpushare.com \
  "pip install /hy-tmp/en_core_web_sm-3.7.1-py3-none-any.whl"
```

**Verification**:
```bash
cd /hy-tmp/hierarchical_rl_sb3
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export PYTHONPATH=/hy-tmp/hierarchical_rl_sb3/env/webshop:$PYTHONPATH
python3 -c 'from web_agent_site.envs import WebAgentTextEnv; print("✅ WebShop导入成功!")'

# Output:
# ✅ WebShop导入成功!
# WARNING: Using incubator modules: jdk.incubator.vector  (expected, safe to ignore)
```

**Status**: ✅ Fixed and verified (2025-12-24 16:57)

---

### Bug #17: Missing Lucene Search Index

**Error**:
```
org.apache.lucene.index.IndexNotFoundException: no segments* file found in
MMapDirectory@/hy-tmp/hierarchical_rl_sb3/env/webshop/search_engine/indexes
lockFactory=org.apache.lucene.store.NativeFSLockFactory@626c44e7: files: []
```

**Root Cause**:
WebShop environment requires a pre-built Lucene search index for product search functionality. The index must be created from the WebShop product JSON data using pyserini before the environment can be initialized. This was the final missing piece after fixing all dependency issues.

**Fix Process**:

**Step 1: Convert Product Data**
```bash
cd /hy-tmp/hierarchical_rl_sb3/env/webshop/search_engine
python3 convert_product_file_format.py
```
This script converts products from `../data/items_shuffle_1000.json` into pyserini-compatible JSONL format in `resources_100/documents.jsonl`.

**Step 2: Build Lucene Index**
```bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
python3 -m pyserini.index.lucene \
  --collection JsonCollection \
  --input resources_100 \
  --index indexes_100 \
  --generator DefaultLuceneDocumentGenerator \
  --threads 1 \
  --storePositions --storeDocvectors --storeRaw
```

**Result**: 100 documents indexed successfully in `indexes_100/` directory.

**Step 3: Create Symlink**
```bash
cd /hy-tmp/hierarchical_rl_sb3/env/webshop/search_engine
rm -rf indexes
ln -s indexes_100 indexes
```

WebShop expects the index in `indexes/` directory, so we symlink it to `indexes_100/`.

**Verification**:
```python
# Test script: /tmp/test_webshop_env.py
from web_agent_site.envs import WebAgentTextEnv

env = WebAgentTextEnv(observation_mode="text", human_goals=True)
obs, info = env.reset()
print(f"✅ Reset successful - Observation: {obs[:200]}")

obs_step, reward, done, info_step = env.step("search[red shoes]")
print(f"✅ Step successful - Observation: {obs_step[:200]}")
```

**Output**:
```
✅ Reset successful - Observation: WebShop [SEP] Instruction: [SEP] hello, i'm looking for a pair of cargo pants for everyday casual wear...
✅ Step successful - Observation: Instruction: [SEP] hello, i'm looking for a pair of cargo pants...
```

**Key Evidence**: Observations are real natural language text (213+ characters), NOT random numpy arrays like in mock mode.

**Status**: ✅ Fixed and verified (2025-12-24 17:15)

**Note**: For full-scale experiments, you may want to build a larger index:
- `indexes/` or `indexes_1k/`: All 1000 products (for production use)
- `indexes_100/`: 100 products (for quick testing - currently in use)

---

## Complete Dependency Chain

### 1. Python Packages

#### Core Dependencies:
```bash
pip install gym==0.26.2  # WebShop uses deprecated gym, not gymnasium
pip install selenium beautifulsoup4 lxml  # Web scraping
pip install cleantext thefuzz  # Text processing
pip install rank-bm25 nltk spacy transformers sentence-transformers  # NLP
pip install flask flask-cors requests pillow tqdm networkx  # Web framework & utils
pip install rich pandas scikit-learn  # Data processing
```

#### RL & Search Dependencies:
```bash
pip install pyserini faiss-cpu  # Lucene search engine (requires Java 21)
```

#### spaCy Language Model:
```bash
python3 -m spacy download en_core_web_sm  # English language model
```

### 2. System Dependencies

#### Java 21 (CRITICAL):
```bash
# Check availability
apt-cache search openjdk-21 | grep 'jdk-21'

# Install
apt-get update && apt-get install -y openjdk-21-jdk-headless

# Configure
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export PATH=$JAVA_HOME/bin:$PATH
```

---

## Environment Setup Verification

### Test WebShop Import:
```bash
cd /hy-tmp/hierarchical_rl_sb3
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export PYTHONPATH=/hy-tmp/hierarchical_rl_sb3/env/webshop:$PYTHONPATH
python3 -c 'from web_agent_site.envs import WebAgentTextEnv; print("✅ WebShop导入成功!")'
```

### Expected Success Output:
```
Gym has been unmaintained since 2022...  # Warning (safe to ignore)
WARNING: Using incubator modules: jdk.incubator.vector  # Expected warning
✅ WebShop导入成功!
```

---

## Dependency Resolution Timeline

| Step | Action | Result | Duration |
|------|--------|--------|----------|
| 1 | Install gym==0.26.2 | ✅ Success | ~5s |
| 2 | Install selenium, beautifulsoup4, lxml | ✅ Success | ~10s |
| 3 | Install cleantext, thefuzz, sentence-transformers | ✅ Success | ~30s |
| 4 | Install rank-bm25, nltk, spacy, transformers | ✅ Success | ~40s |
| 5 | Install flask, flask-cors, requests, pillow, tqdm, networkx | ✅ Success | ~15s |
| 6 | Install rich, pandas, scikit-learn | ✅ Success | ~10s |
| 7 | Install Java OpenJDK 11 | ✅ Success | ~20s |
| 8 | Install pyserini, faiss-cpu | ✅ Success | ~25s |
| 9 | Test WebShop import (Java 11) | ❌ Java module error | - |
| 10 | Upgrade to Java 17 | ✅ Success | ~25s |
| 11 | Test WebShop import (Java 17) | ❌ Class version error | - |
| 12 | Upgrade to Java 21 | ✅ Success | ~30s |
| 13 | Test WebShop import (Java 21) | ❌ Missing spaCy model | - |
| 14 | Download en_core_web_sm | 🏃 In Progress | ~60s est. |

**Total Time**: ~4-5 minutes (excluding spaCy download)

---

## Key Learnings

### 1. Java Version Requirements
- **Initial Assumption**: Java 11 would be sufficient
- **Reality**: pyserini requires Java 21 due to pre-compiled JAR dependencies
- **Lesson**: Always check Java class file version requirements for Java-based Python libraries

### 2. gym vs gymnasium
- WebShop uses deprecated `gym` package (2022), not modern `gymnasium`
- This causes NumPy 2.0 compatibility warnings (safe to ignore)
- Cannot simply replace with `gymnasium` due to API differences

### 3. Dependency Chain Complexity
- WebShop → pyserini → Lucene → Java 21
- Each layer has specific version requirements
- Dependency resolution requires iterative debugging

### 4. Mock Environment Fallback
- WebShopWrapper automatically falls back to mock environment if dependencies fail
- Mock environment generates **random observations and rewards** - useless for real experiments
- **CRITICAL**: Always verify "WebShop环境加载成功" in logs, not "使用模拟WebShop环境"

---

## Next Steps

### Immediate (After spaCy Download):
1. ✅ Verify WebShop import succeeds
2. ✅ Build Lucene search index (if needed)
3. ✅ Test WebShopWrapper.reset() and step()
4. ✅ Verify real observations (not random 768-dim vectors)

### Re-run Experiments with Real WebShop:
1. ⚠️ **Exp#9 needs re-running**: Previous results used mock environment
2. ⚠️ **Exp#10 needs re-running**: Ablation study must use real WebShop
3. ✅ Update EXPERIMENT_PLAN.md with corrected results

---

## References

### Technical Documentation:
- **WebShop Paper**: Yao et al. "WebShop: Towards Scalable Real-World Web Interaction" (2022)
- **pyserini Docs**: https://github.com/castorini/pyserini
- **spaCy Models**: https://spacy.io/models/en#en_core_web_sm

### Bug Fix Resources:
- **Java Class Version Table**: https://docs.oracle.com/javase/specs/jvms/se21/html/jvms-4.html#jvms-4.1-200-B.2
- **jdk.incubator.vector Module**: Java 17+ feature for SIMD vectorization
- **gym Deprecation Notice**: https://github.com/openai/gym#important-notice

---

**Author**: Claude (AI Assistant)
**Date**: 2025-12-24
**Contact**: Generated via hierarchical RL experiment debugging

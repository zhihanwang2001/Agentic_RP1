# Exp#20 vs Exp#18 Structural Comparison

## Executive Summary

**Finding**: Exp#18 works, Exp#20 hangs. Both use `EmbeddingBasedRLPolicy` with identical initialization code. The key difference is in **initialization frequency** and **experiment structure**, but this alone shouldn't cause hanging.

**Most Likely Root Cause**: Server's config.yaml still has the OLD API key and was never updated with the new key provided by user.

---

## Component Initialization Comparison

### Exp#18 (WORKING - 200 episodes completed)

**File**: `experiments/experiment_18_long_term_learning.py`

**Initialization Pattern**: **SINGLE initialization for all 200 episodes**

```python
# Lines 168-176: Initialize ONCE
def run_long_term_experiment(self, num_episodes: int = 200, start_episode: int = 1):
    # Initialize all components (same as Phase 1 Config A)
    llm_planner = LLMPlanner(self.config)
    rl_policy = EmbeddingBasedRLPolicy(self.config)  # ✅ Works fine
    semantic_mapper = SemanticMapper(self.config)
    example_manager = FewShotExampleManager(self.config)
    feedback_analyzer = RLFeedbackAnalyzer(window_size=10)
    prompt_optimizer = AdaptivePromptOptimizer(initial_strategy="conservative")
    action_formatter = RealWebShopActionFormatter(self.env)
    subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)

    # Then loop through all 200 episodes using the same RL policy
    for episode in range(start_episode, start_episode + num_episodes):
        # ... run episode ...
```

**Characteristics**:
- Components initialized ONCE at start
- Same `rl_policy` instance used for all 200 episodes
- RL policy accumulates learning across all episodes
- Includes `AdaptivePromptOptimizer` (not used in Exp#20)

---

### Exp#20 (HANGING - freezes during initialization)

**File**: `experiments/experiment_20_fewshot_stages.py`

**Initialization Pattern**: **REPEATED initialization for each group (3 times total)**

```python
# Lines 396-404: Called 3 times
def run_all_groups(self):
    self.run_group_experiment('group_1', 50)  # 1st initialization
    self.run_group_experiment('group_2', 50)  # 2nd initialization
    self.run_group_experiment('group_3', 50)  # 3rd initialization

# Lines 188-195: Initialize PER GROUP
def run_group_experiment(self, group_name: str, num_episodes: int = 50):
    # Initialize components (each group gets its own RL policy)
    llm_planner = LLMPlanner(self.config)
    rl_policy = EmbeddingBasedRLPolicy(self.config)  # ❌ Hangs here on 1st call
    semantic_mapper = SemanticMapper(self.config)
    example_manager = FewShotExampleManager(self.config)
    feedback_analyzer = RLFeedbackAnalyzer(window_size=10)
    # NO prompt_optimizer
    action_formatter = RealWebShopActionFormatter(self.env)
    subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)

    # Loop through 50 episodes for this group
    for episode in range(1, num_episodes + 1):
        # ... run episode ...
```

**Characteristics**:
- Components initialized 3 TIMES (once per group)
- Each group gets a FRESH `rl_policy` instance
- RL policy does NOT carry learning across groups
- No `AdaptivePromptOptimizer` component
- **Hangs during 1st RL policy initialization** (never gets to 2nd or 3rd)

---

## Identical Code Sections

Both experiments use **IDENTICAL** embedding policy initialization:

```python
rl_policy = EmbeddingBasedRLPolicy(self.config)
```

And `EmbeddingBasedRLPolicy.__init__()` (lines 27-93 in embedding_rl_policy.py) does:

```python
def __init__(self, config: Dict[str, Any]):
    # ... config parsing ...

    # Lines 64-75: Create OpenAI client
    if self.api_key:
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=30.0,  # ✅ Added timeout
            max_retries=2   # ✅ Added retries
        )
        self.embeddings_available = True
        print(f"✓ Embedding-based RL Policy initialized...")  # Should print if successful
```

---

## Where Exp#20 Hangs

**Evidence from logs**:
- Log file freezes at 1.2K size
- Last output: `"0 skipped"` (from WebShop initialization)
- Process consumes 8-16% CPU (not crashed, actively waiting)
- **The print statement at line 72 NEVER appears**

**This means**: The hang occurs INSIDE `OpenAI()` client initialization (line 65-70), BEFORE the print statement at line 72.

---

## Why This Is Puzzling

The `OpenAI()` constructor **should not hang** because:
1. It doesn't make any network requests during initialization
2. It only stores configuration parameters
3. Network calls happen later during `embeddings.create()`

**However**, the `timeout=30.0` parameter only applies to FUTURE API calls, not to client initialization itself.

---

## Critical Difference: Server vs Local

**LOCAL**:
- config.yaml was updated with new API key: `sk-5d85a2d3d11141f8a7aada3ca03b3a04`
- embedding_rl_policy.py was updated with timeout/retry logic

**SERVER** (most likely):
- config.yaml still has OLD API key: `sk-6bfb0a180e794208a403f17f99d035da` (or different old key)
- embedding_rl_policy.py was NOT updated with timeout fix

**This explains why**:
- Exp#18 and Exp#19 worked earlier (when API was functioning normally)
- Exp#20 hangs now (if API key is rate-limited or expired)
- The timeout fix didn't help (because file wasn't uploaded to server)

---

## Root Cause Analysis

### Hypothesis 1: Old API Key on Server (MOST LIKELY ⭐)
- Server still has old API key that is now rate-limited/expired
- `OpenAI()` client somehow attempts validation during init
- Validation hangs waiting for API response

### Hypothesis 2: Missing Timeout Fix on Server
- Server's embedding_rl_policy.py doesn't have timeout parameter
- Default OpenAI timeout is very long or infinite
- Any network issue causes indefinite hang

### Hypothesis 3: Concurrent Initialization Issue
- Exp#20's repeated initialization triggers some rate limit
- First initialization succeeds partially, second one blocks
- But this doesn't explain why it hangs on FIRST initialization

---

## Action Plan

### Step 1: Update Server Files (CRITICAL)
```bash
# Upload updated config.yaml with new API key
scp config/config.yaml root@server:/hy-tmp/hierarchical_rl_sb3/config/

# Upload updated embedding_rl_policy.py with timeout fix
scp models/embedding_rl_policy.py root@server:/hy-tmp/hierarchical_rl_sb3/models/
```

### Step 2: Verify Files Updated
```bash
# Check config.yaml has new API key
ssh root@server "cd /hy-tmp/hierarchical_rl_sb3 && grep 'sk-5d85a2d3d11141f8a7aada3ca03b3a04' config/config.yaml"

# Check embedding_rl_policy.py has timeout parameter
ssh root@server "cd /hy-tmp/hierarchical_rl_sb3 && grep 'timeout=30.0' models/embedding_rl_policy.py"
```

### Step 3: Retry Exp#20
```bash
# Launch Exp#20 with updated files
ssh root@server "cd /hy-tmp/hierarchical_rl_sb3 && python3 experiments/experiment_20_fewshot_stages.py"
```

### Step 4: If Still Hangs - Debug Test
Create minimal test script:
```python
# test_embedding_init.py
import yaml
from models.embedding_rl_policy import EmbeddingBasedRLPolicy

config = yaml.safe_load(open('config/config.yaml'))
print("Config loaded")

print("Initializing RL policy...")
policy = EmbeddingBasedRLPolicy(config)
print("✓ RL policy initialized successfully!")

print("Testing embedding API...")
emb = policy.get_embedding("test text")
print(f"✓ Embedding successful, dimension: {len(emb)}")
```

---

## Comparison Summary

| Aspect | Exp#18 (Works) | Exp#20 (Hangs) |
|--------|----------------|----------------|
| Initialization | 1 time for 200 eps | 3 times (once per group) |
| RL Policy Reuse | ✅ Same instance | ❌ Fresh per group |
| AdaptivePromptOptimizer | ✅ Included | ❌ Not used |
| Embedding Code | Identical | Identical |
| Hang Location | - | Line 190 (RL policy init) |
| Server Files Updated | N/A | ❌ Likely not updated |

---

## Conclusion

**The hang is NOT caused by Exp#20's structure** (repeated initialization is valid).

**The hang is caused by**:
1. Server still using OLD API key (not updated after user provided new key)
2. Server's embedding_rl_policy.py doesn't have timeout fix
3. Old API key + missing timeout = indefinite hang

**Solution**: Upload updated config.yaml and embedding_rl_policy.py to server, then retry Exp#20.

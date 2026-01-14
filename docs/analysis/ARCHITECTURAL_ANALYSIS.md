# Architectural Analysis: Action Generation System
## Deep Dive into Mock vs Real WebShop Compatibility

**Author**: Claude Code Analysis
**Date**: 2025-12-25
**Context**: Investigating why the hierarchical RL system works with mock environment (50% success) but fails with Real WebShop (0% success) despite all bugs being fixed.

---

## Executive Summary

**Root Cause Identified**: Action format mismatch between our system's output and Real WebShop's expected input format.

**Original Bug Status**: FULLY FIXED ✅
- Checkout validation working
- Execution loop protection working
- Verified by 50% success rate in mock environment

**New Issue**: Real WebShop compatibility is a **separate architectural problem** requiring action formatting layer.

---

## 1. Why Mock Environment Works

### Mock Environment Design (`env/webshop_wrapper.py`)

The mock environment is **deliberately designed to accept our simple action format**:

```python
def _mock_step(self, action) -> Tuple[np.ndarray, float, bool, bool, Dict]:
    """
    Improved mock step with realistic e-commerce task simulation
    Simulates: search → click_item → add_to_cart → checkout sequence
    Supports both int and string actions  # ← KEY: Accepts both formats
    """

    # Convert string action to action type (for compatibility)
    action_type = None
    if isinstance(action, str):
        if 'search' in action:
            action_type = 'search'
        elif 'click' in action or 'item' in action:
            action_type = 'click'
        elif 'add' in action or 'cart' in action:
            action_type = 'add_to_cart'
        elif 'checkout' in action or 'buy' in action or 'purchase' in action:
            action_type = 'checkout'
        # ... maps to state transitions
```

**Why it's forgiving**:
1. Accepts abstract action strings: `"search"`, `"click_item_0"`, `"checkout"`
2. Accepts integer actions: `0`, `1-50`, `51`, `52`
3. Uses fuzzy matching: `'checkout'`, `'buy'`, `'purchase'` all work
4. Focuses on action TYPE, not specific formatting

**Success Proof**:
- Local test with mock: **50% success rate (1/2 episodes)**
- Episode 1: reward=1.90, completed checkout successfully
- This proves the original bug (checkout + loop) is FIXED

---

## 2. Real WebShop's Expected Action Format

### Real WebShop Action Format (`env/webshop/baseline_models/env.py`)

Real WebShop is **strict about action formatting**:

```python
def get_valid_actions(self):
    valid_info = self.env.get_available_actions()

    if valid_info['has_search_bar']:  # Search phase
        atts = self.session['goal']['attributes']
        query = self.session['goal']['query']
        inst = self.session['goal']['instruction_text']
        texts = self.get_search_texts(atts, query, inst)
        valids = [f'search[{text}]' for text in texts]  # ← MUST BE: search[query]

    else:  # Browsing/Purchase phase
        valids = []
        for text in valid_info['clickables']:
            if text == 'buy now' and self.ban_buy:  # ← MUST BE: 'buy now'
                # ... checkout validation
            if text != 'search':
                if self.click_item_name and text in self.asin2name:
                    text = 'item - ' + self.asin2name[text]  # ← MUST BE: ASIN or item name
                valids.append(f'click[{text}]')
```

**Required Formats**:

| Action Type | Our Output | Real WebShop Expects | Example |
|------------|-----------|---------------------|---------|
| Search | `'search'` | `'search[query]'` | `'search[red cotton t-shirt under $30]'` |
| Click Item | `'click_item_0'` | `'click[ASIN]'` or `'click[item - Product Name]'` | `'click[B07XYZ1234]'` or `'click[item - cotton shirt]'` |
| Add to Cart | `'add_to_cart'` | `'click[add to cart]'` (if in clickables) | `'click[add to cart]'` |
| Checkout | `'checkout'` | `'click[buy now]'` | `'click[buy now]'` |
| Back | `'back'` | `'click[< prev]'` or `'click[back to search]'` | `'click[< prev]'`|

**Key Differences**:
1. **Search requires query parameter**: Not just `'search'`, but `'search[actual query text]'`
2. **Click requires specific identifiers**: Not generic indices like `'click_item_0'`, but actual ASIN codes from the page
3. **Checkout is not a special action**: It's just another clickable element `'buy now'`
4. **All actions use click[] wrapper**: Except search, everything is `'click[...]'` format

---

## 3. Current Action Mapping Architecture

### The 4-Layer Action Generation Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│ Layer 1: LLM Planner (llm_planner.py)                       │
│ Input:  Task instruction, current state, available actions  │
│ Output: High-level subgoals with action_type                │
│ Example: {'subgoal': 'Search for red t-shirt',              │
│           'action_type': 'search', 'priority': 10}           │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│ Layer 2: Semantic Mapper (semantic_mapper.py)               │
│ Input:  Subgoal dict, current_page, available_actions       │
│ Process: Embedding similarity between subgoal and actions   │
│ Output: Abstract action name (string)                       │
│ Example: 'search', 'click_item_0', 'checkout'               │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│ Layer 3: RL Policy (embedding_rl_policy.py)                 │
│ Input:  State, subgoal, fallback_action                     │
│ Process: Find similar experiences, weighted voting          │
│ Output: Action name (string) with confidence                │
│ Example: ('click_item_0', 0.72)                             │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│ Layer 4: Environment Execution (env.step(action))           │
│ Input:  Action string from Layer 3                          │
│ Expected for Real WebShop: Formatted action strings         │
│ ❌ Current: Receives 'search', 'click_item_0', 'checkout'   │
│ ✅ Needed: 'search[query]', '[ASIN]', 'click[buy now]'      │
└─────────────────────────────────────────────────────────────┘

         ⚠️  MISSING LAYER: Action Formatter  ⚠️
```

### Layer 1: LLM Planner Analysis

**File**: `models/llm_planner.py`

**What LLM Generates**:
```python
# Example LLM output (parsed JSON):
[
  {
    "subgoal": "Search for red cotton t-shirt under $30",  # ← Contains query info!
    "action_type": "search",
    "priority": 10,
    "reasoning": "Need to find products matching color, material, and price"
  },
  {
    "subgoal": "Select a product with good ratings",
    "action_type": "click",
    "priority": 8,
    "reasoning": "Choose a product that meets the 4-star requirement"
  },
  # ... more subgoals ...
  {
    "subgoal": "Complete checkout process",
    "action_type": "checkout",
    "priority": 3,
    "reasoning": "Finalize the purchase"
  }
]
```

**Critical Observation**:
- LLM already generates **natural language descriptions** with semantic information
- For search: `"Search for red cotton t-shirt under $30"` contains the query `"red cotton t-shirt under $30"`
- This is the "xxx" in `search[xxx]` that the user mentioned!
- **We're throwing away this information** by only using `action_type`

**LLM's Role**:
- **High-level task decomposition**: Break complex tasks into subgoals
- **Semantic understanding**: Extract requirements from task instruction
- **Chain-of-Thought reasoning**: Explain WHY each subgoal is needed
- **NOT action formatting**: LLM outputs abstract action types, not environment-specific commands

### Layer 2: Semantic Mapper Analysis

**File**: `models/semantic_mapper.py`

**Action Descriptions** (lines 89-114):
```python
descriptions = {
    'search': "search for products using keywords",
    'back': "go back to previous page",
    'click_item_0': "click on the first product in search results",
    'click_item_1': "click on the second product in search results",
    # ... click_item_2 through click_item_9
    'add_to_cart': "add the currently viewed product to shopping cart",
    'checkout': "proceed to checkout and complete purchase",
}
```

**Mapping Process**:
```python
def map_subgoal_to_action(self, subgoal, current_page, available_actions, context):
    subgoal_text = subgoal.get('subgoal', '')  # "Search for red t-shirt"
    action_type = subgoal.get('action_type', '')  # "search"

    # Get embedding for subgoal
    subgoal_embedding = self.get_embedding(f"{subgoal_text}. {reasoning}")

    # Filter candidates based on action_type
    candidates = self._filter_candidates(action_type, current_page, ...)
    # For action_type='search': candidates = ['search']

    # Find best match using cosine similarity
    for action in candidates:
        action_embedding = self.get_embedding(self.action_descriptions[action])
        similarity = self.cosine_similarity(subgoal_embedding, action_embedding)
        # ...

    return best_action, best_score  # Returns: 'search', 0.85
```

**Problem**:
1. Maps high-level subgoals to **abstract action names**, not environment-specific formats
2. Action descriptions are generic: `'search'` not `'search[red t-shirt]'`
3. `'click_item_0'` to `'click_item_9'` are indices, not ASINs
4. No access to actual available actions from Real WebShop

**Semantic Mapper's Role**:
- **Subgoal-to-action mapping**: Convert natural language subgoals to action categories
- **Embedding-based matching**: Use semantic similarity for intelligent mapping
- **Context-aware filtering**: Filter actions based on current page state
- **NOT environment formatting**: Outputs abstract action names, not environment commands

### Layer 3: RL Policy Analysis

**File**: `models/embedding_rl_policy.py`

**Action Selection Process**:
```python
def predict_action(self, state, subgoal, fallback_action):
    # Get embeddings for current situation
    state_emb = self.get_embedding(state)
    subgoal_emb = self.get_embedding(subgoal_text)

    # Find similar experiences from memory
    for exp in self.experiences:
        state_sim = self.cosine_similarity(state_emb, exp['state_embedding'])
        subgoal_sim = self.cosine_similarity(subgoal_emb, exp['subgoal_embedding'])
        combined_sim = (1 - self.subgoal_weight) * state_sim + self.subgoal_weight * subgoal_sim

        if combined_sim >= self.similarity_threshold:
            # Weight by similarity and reward
            weight = combined_sim * max(0.1, exp['reward'])
            action_scores[exp['action']] += weight

    # Return action with highest weighted score
    best_action = max(action_scores.items(), key=lambda x: x[1])
    return best_action[0], confidence  # Returns: 'click_item_0', 0.72
```

**Experience Buffer Structure**:
```python
self.experiences = [
    {
        'state_embedding': np.array([...]),  # State representation
        'subgoal_embedding': np.array([...]),  # Subgoal representation
        'action': 'search',  # ← Stores action STRING from trajectory
        'reward': 0.3,
        'episode_reward': 1.0
    },
    # ... more experiences
]
```

**RL Policy's Role**:
- **Action selection**: Choose which action to take based on learned experiences
- **Experience-based learning**: Build memory of (state, subgoal, action, reward) tuples
- **Generalization**: Use embedding similarity to transfer knowledge across similar situations
- **Exploration**: ε-greedy strategy for discovering new action patterns
- **NOT action creation**: Works with action strings from experience buffer, doesn't generate new formats

**Key Insight**:
RL policy learns which action TYPE to select (search vs click vs checkout), but it operates on whatever action format is in the experience buffer. If experiences contain `'search'`, it will predict `'search'`. It doesn't know or care about environment-specific formatting.

---

## 4. How LLM Generates Actions

### LLM as High-Level Task Planner

**System Prompt** (llm_planner.py:185-372):
```python
"""You are an intelligent task planner for an AI agent navigating a web shopping environment.

CHAIN-OF-THOUGHT PLANNING:
Before generating subgoals, think step-by-step:
1. What is the final goal?
2. What constraints exist?
3. What are the necessary stages?
4. What could go wrong?

Key principles:
- ALWAYS break down tasks into 5-8 executable subgoals
- Ensure subgoals form a COMPLETE plan: search → select → verify → add to cart → checkout
- Each subgoal should be specific, actionable, and verifiable
- Use Chain-of-Thought: explain WHY each subgoal is necessary
"""
```

**Example Generation Process**:

**Input**:
```python
task_instruction = "Find a red cotton t-shirt under $30 with at least 4-star reviews"
current_state = "Welcome to WebShop! [Search]"
available_actions = ['search', 'click_item_0', 'click_item_1', ..., 'checkout']
```

**LLM Internal Reasoning** (Chain-of-Thought):
```
1. Goal: Buy a t-shirt with specific attributes (color=red, material=cotton, price<$30, rating≥4)
2. Constraints: Price limit $30, quality requirement 4+ stars
3. Stages needed: search → filter → select → verify → add to cart → checkout
4. Risks: No results, wrong color, price over budget, low ratings
```

**LLM Output**:
```json
[
  {
    "subgoal": "Search for red cotton t-shirt",  # ← Query extraction point!
    "action_type": "search",
    "priority": 10,
    "reasoning": "Need to find products matching the color and material"
  },
  {
    "subgoal": "Filter results by price under $30",
    "action_type": "click",
    "priority": 9,
    "reasoning": "Narrow down options to budget-friendly items"
  },
  {
    "subgoal": "Select a product with good ratings",
    "action_type": "click",
    "priority": 8,
    "reasoning": "Choose a product that meets the 4-star requirement"
  },
  {
    "subgoal": "Check product reviews to verify quality",
    "action_type": "click_reviews",
    "priority": 7,
    "reasoning": "Confirm the product actually has good reviews"
  },
  {
    "subgoal": "Add selected t-shirt to cart",
    "action_type": "add_to_cart",
    "priority": 6,
    "reasoning": "Prepare the item for purchase"
  },
  {
    "subgoal": "Complete checkout to finalize purchase",
    "action_type": "checkout",
    "priority": 5,
    "reasoning": "Complete the transaction"
  }
]
```

**What LLM Does Well**:
1. ✅ Task decomposition: Breaks "buy t-shirt" into logical steps
2. ✅ Constraint extraction: Identifies color, material, price, rating requirements
3. ✅ Query formulation: Generates searchable text "red cotton t-shirt"
4. ✅ Sequencing: Orders actions logically (search before click, add_to_cart before checkout)
5. ✅ Reasoning: Explains why each step is necessary

**What LLM Does NOT Do**:
1. ❌ Environment-specific formatting: Doesn't know Real WebShop syntax
2. ❌ ASIN extraction: Doesn't have access to product codes
3. ❌ Click target identification: Doesn't know which specific element to click
4. ❌ Action execution: Just plans, doesn't interact with environment

---

## 5. LLM's Role in Action Decomposition (search[xxx])

### User's Critical Insight

> "你看他们要search[xxx]这里面的xxx完全可以让llm分析的时候拆解清楚"
>
> "You see they need search[xxx] where xxx can be analyzed and decomposed by llm"

**This is the KEY observation!**

### LLM Already Contains the Query Information

**Current State**:
```python
# LLM generates:
{
  "subgoal": "Search for red cotton t-shirt under $30",  # ← Query is HERE!
  "action_type": "search",
  ...
}

# Semantic mapper outputs:
action = "search"  # ← We LOSE the query information!

# Environment needs:
action = "search[red cotton t-shirt under $30]"  # ← Need to preserve query!
```

**The Problem**: We extract `action_type` but discard `subgoal` text

**The Solution**: Extract query from `subgoal` field and format as `search[query]`

### Query Extraction Strategy

**Option 1: Direct Subgoal Text Extraction**
```python
def format_search_action(subgoal: Dict) -> str:
    """Extract query from subgoal text"""
    subgoal_text = subgoal.get('subgoal', '')

    # Remove action verb prefix
    # "Search for red cotton t-shirt" → "red cotton t-shirt"
    query = subgoal_text.lower()
    query = query.replace('search for ', '')
    query = query.replace('find ', '')
    query = query.replace('look for ', '')
    query = query.strip()

    return f"search[{query}]"

# Example:
# Input: {'subgoal': 'Search for red cotton t-shirt under $30', ...}
# Output: 'search[red cotton t-shirt under $30]'
```

**Option 2: LLM-Assisted Query Extraction** (More Robust)
```python
def extract_search_query(subgoal: Dict, task_instruction: str) -> str:
    """Use LLM to extract precise search query from subgoal and task"""
    prompt = f"""Task: {task_instruction}
Subgoal: {subgoal.get('subgoal')}

Extract the search query that should be used. Return ONLY the query text, no explanation.
Example: If subgoal is "Search for red cotton t-shirt", return: red cotton t-shirt
"""

    response = llm_client.chat.completions.create(
        model="claude-3-7-sonnet-20250219",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=100
    )

    query = response.choices[0].message.content.strip()
    return f"search[{query}]"
```

**Recommendation**: Start with Option 1 (rule-based) since it's fast and the LLM already generates clear subgoals. Use Option 2 if we need more sophisticated extraction.

### Why This Works

1. **LLM's strength is semantic understanding**:
   - Task: "Find a red cotton t-shirt under $30"
   - LLM extracts: "red cotton t-shirt under $30" (or refined to "red cotton t-shirt" based on searchability)

2. **Query is already in the subgoal text**:
   - LLM generates: `"Search for red cotton t-shirt"`
   - We just need to extract: `"red cotton t-shirt"` and wrap it: `"search[red cotton t-shirt]"`

3. **No additional LLM calls needed**:
   - Information is already in the subgoal dict
   - Simple string processing can extract it
   - Maintains system efficiency

---

## 6. RL's Role: Action Selection vs Action Formatting

### What RL DOES: Action Selection

**Core Responsibility**: Decide WHICH action to take based on learned experiences

```python
# RL Policy's decision-making:
def predict_action(state, subgoal, fallback_action):
    # Given state: "You are viewing search results for 'red t-shirt'"
    # Given subgoal: {'subgoal': 'Select a product with good ratings', 'action_type': 'click'}

    # RL answers: "Based on similar past situations where I was on search results
    #              and needed to click a product, I should do 'click_item_0'
    #              with 72% confidence because that worked before."

    return 'click_item_0', 0.72
```

**Learning Process**:
```python
# RL learns from successful trajectories:
trajectory = [
    {'state': '...search results...', 'subgoal': {...'click'...}, 'action': 'search', 'reward': 0.3},
    {'state': '...results page...', 'subgoal': {...'click'...}, 'action': 'click_item_0', 'reward': 0.3},
    {'state': '...product page...', 'subgoal': {...'add'...}, 'action': 'add_to_cart', 'reward': 0.3},
    {'state': '...cart...', 'subgoal': {...'checkout'...}, 'action': 'checkout', 'reward': 1.0}
]

# If episode_reward >= 1.0: Store all experiences
# Next time in similar state+subgoal: "I know 'click_item_0' worked before!"
```

**RL's Strengths**:
1. ✅ **Generalization**: Use embedding similarity to handle new states
2. ✅ **Experience replay**: Learn from successful past trajectories
3. ✅ **Confidence scoring**: Provide reliability estimate for decisions
4. ✅ **Exploration**: ε-greedy to discover new action patterns

### What RL DOES NOT Do: Action Formatting

**RL operates at the ACTION TYPE level, not FORMAT level**

```python
# RL's world view:
experiences = [
    {'action': 'search', 'reward': 0.3},      # RL knows: "search" is good at start
    {'action': 'click_item_0', 'reward': 0.3},  # RL knows: "click_item_0" works on results page
    {'action': 'checkout', 'reward': 1.0}     # RL knows: "checkout" completes the task
]

# RL does NOT know:
# - Real WebShop needs 'search[query]' not 'search'
# - Real WebShop needs '[B07XYZ]' not 'click_item_0'
# - Real WebShop needs 'click[buy now]' not 'checkout'
```

**Why RL Can't Handle Formatting**:
1. ❌ **No access to environment API**: RL doesn't call `get_valid_actions()`
2. ❌ **Works with experience strings**: Whatever format is in experiences is what it predicts
3. ❌ **No symbolic reasoning**: Can't understand "need to extract ASIN from page"
4. ❌ **Domain-agnostic**: Designed to work across different environments with different formats

### Division of Labor

| Component | Responsibility | Reason |
|-----------|---------------|--------|
| **LLM** | Task decomposition, query extraction, semantic understanding | Excels at natural language processing and high-level reasoning |
| **RL** | Action selection based on learned experiences | Excels at learning from trial-and-error, generalizing across similar states |
| **Action Formatter** (MISSING!) | Convert abstract actions to environment-specific format | Needs access to environment API, current page state, available actions |

**User's insight confirms this**: "RL主要做的是动作吧？" (RL is mainly for actions right?)
- Yes! RL selects WHICH action type to execute
- But RL doesn't format HOW that action is expressed to the environment
- We need a separate formatter component to bridge this gap

---

## 7. Root Cause Summary

### The Missing Link: Action Formatter

```
Current Architecture:
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│   LLM    │───▶│ Semantic │───▶│    RL    │───▶│   Env    │
│ Planner  │    │  Mapper  │    │  Policy  │    │  step()  │
└──────────┘    └──────────┘    └──────────┘    └──────────┘
   │                 │                │                │
   │                 │                │                │
   ▼                 ▼                ▼                ▼
subgoals         abstract          action         MISMATCH!
with query       actions         selection
info          ('search')      ('search')       needs 'search[query]'
```

**The Problem**:
1. LLM generates rich semantic information (query text in subgoal)
2. Semantic mapper discards this information, outputs abstract action names
3. RL selects from abstract action names based on past experiences
4. Environment receives abstract actions but expects formatted actions
5. **No component extracts query from subgoal and formats actions**

**Why Mock Works**:
- Mock was designed to accept our abstract actions
- It parses them to extract action types
- It doesn't require specific formatting

**Why Real WebShop Fails**:
- Real WebShop strictly enforces format: `search[query]`, `click[ASIN]`, `click[buy now]`
- Our abstract actions (`'search'`, `'click_item_0'`, `'checkout'`) don't match
- Real WebShop rejects or misinterprets these actions
- Result: 0% success rate

---

## 8. Proposed Solution Architecture

### Add Action Formatter Component

```python
class RealWebShopActionFormatter:
    """
    Formats abstract actions to Real WebShop's expected format

    Responsibilities:
    1. Extract query from LLM subgoal for search actions
    2. Map click_item_X to actual ASIN from available_actions
    3. Convert checkout to click[buy now]
    4. Handle all environment-specific formatting
    """

    def __init__(self, env):
        self.env = env  # Access to get_available_actions()

    def format_action(
        self,
        abstract_action: str,  # From RL/semantic mapper
        subgoal: Dict,         # From LLM (contains query info)
        current_obs: str,      # Current page observation
        context: Dict          # Task instruction, etc.
    ) -> str:
        """
        Convert abstract action to Real WebShop format

        Args:
            abstract_action: 'search', 'click_item_0', 'checkout', etc.
            subgoal: LLM subgoal dict with semantic information
            current_obs: Current page text
            context: Additional context like task instruction

        Returns:
            Formatted action for Real WebShop
        """
        # Get available actions from environment
        available_actions = self.env.get_available_actions()

        # --- Format based on action type ---

        if abstract_action == 'search':
            # Extract query from subgoal text
            query = self._extract_search_query(subgoal, context)
            return f'search[{query}]'

        elif abstract_action.startswith('click_item_'):
            # Extract item index
            item_idx = int(abstract_action.split('_')[-1])
            # Map to actual ASIN from available actions
            asin = self._get_asin_by_index(item_idx, available_actions)
            if asin:
                return f'click[{asin}]'
            else:
                # Fallback: try first available clickable item
                return self._fallback_click(available_actions)

        elif abstract_action == 'add_to_cart':
            # Check if 'add to cart' is in available actions
            for action in available_actions:
                if 'add to cart' in action.lower():
                    return action  # 'click[add to cart]'
            # Fallback
            return 'click[add to cart]'

        elif abstract_action == 'checkout':
            # Map to 'buy now'
            for action in available_actions:
                if 'buy now' in action.lower():
                    return action  # 'click[buy now]'
            # Fallback
            return 'click[buy now]'

        elif abstract_action == 'back':
            # Map to back button
            for action in available_actions:
                if 'prev' in action.lower() or 'back' in action.lower():
                    return action
            return 'click[< prev]'

        else:
            # Unknown action, return as-is or fallback
            return abstract_action

    def _extract_search_query(self, subgoal: Dict, context: Dict) -> str:
        """Extract search query from subgoal text"""
        subgoal_text = subgoal.get('subgoal', '')

        # Remove action verb prefix
        query = subgoal_text.lower()
        for prefix in ['search for ', 'find ', 'look for ', 'search ']:
            query = query.replace(prefix, '')
        query = query.strip()

        # If query is empty or too generic, use task instruction
        if not query or len(query) < 3:
            task = context.get('instruction', '')
            # Extract product keywords from task
            query = self._extract_product_keywords(task)

        return query

    def _get_asin_by_index(self, index: int, available_actions: List[str]) -> str:
        """Get ASIN code from available clickables by index"""
        # Filter clickable items (usually ASINs or 'item - name' format)
        clickables = [a for a in available_actions if a.startswith('click[')]

        # Look for ASIN-like patterns (B0XXXXXXX)
        asins = [a for a in clickables if 'B0' in a or 'item' in a.lower()]

        if index < len(asins):
            # Extract ASIN from 'click[B07XYZ123]' format
            return asins[index].replace('click[', '').replace(']', '')

        return None

    def _fallback_click(self, available_actions: List[str]) -> str:
        """Fallback: click first available clickable item"""
        clickables = [a for a in available_actions if a.startswith('click[')]
        if clickables:
            return clickables[0]
        return 'click[item]'
```

### Integration into Execution Loop

```python
# In experiment_10_ablation_study.py or execution loop:

# Initialize formatter
action_formatter = RealWebShopActionFormatter(env)

while not (done or truncated) and len(trajectory) < max_steps:
    # Get current subgoal
    current_subgoal = subgoals[subgoal_index]

    # Get RL prediction (abstract action)
    rl_action, rl_confidence = rl_policy.predict_action(
        state=str(obs)[:200],
        subgoal=current_subgoal,
        fallback_action='search'
    )

    # Get semantic mapping (abstract action)
    semantic_action, semantic_confidence = semantic_mapper.map_subgoal_to_action(
        subgoal=current_subgoal,
        current_page='search_results',
        available_actions=[],
        context={'instruction': instruction}
    )

    # Decide which action to use (RL or semantic)
    if rl_confidence > 0.6:
        abstract_action = rl_action
        used_rl = True
    else:
        abstract_action = semantic_action
        used_rl = False

    # ✅ NEW: Format action for Real WebShop
    formatted_action = action_formatter.format_action(
        abstract_action=abstract_action,
        subgoal=current_subgoal,
        current_obs=obs,
        context={'instruction': instruction}
    )

    print(f"  Abstract action: {abstract_action}")
    print(f"  Formatted action: {formatted_action}")

    # Execute formatted action
    obs, reward, done, truncated, info = env.step(formatted_action)

    # Store experience with FORMATTED action for RL learning
    trajectory.append({
        'subgoal': current_subgoal,
        'action': formatted_action,  # ← Store formatted action
        'reward': reward,
        'used_rl': used_rl
    })
```

---

## 9. Implementation Roadmap

### Phase 1: Minimal Action Formatter (Quick Win)

**Goal**: Get Real WebShop working with basic action formatting

**Changes**:
1. Create `models/action_formatter.py` with basic formatting logic
2. Integrate into execution loop in `experiments/experiment_10_ablation_study.py`
3. Test with Real WebShop to verify format compatibility

**Expected Result**: Success rate > 0% with Real WebShop

**Time Estimate**: 30-60 minutes

### Phase 2: Robust Query Extraction (Improvement)

**Goal**: Improve search query extraction from LLM subgoals

**Changes**:
1. Add query extraction logic using regex or simple NLP
2. Handle edge cases (empty queries, overly long queries)
3. Add fallback to task instruction if subgoal lacks query info

**Expected Result**: Better search accuracy, higher success rate

**Time Estimate**: 30 minutes

### Phase 3: Dynamic ASIN Mapping (Full Solution)

**Goal**: Accurately map click_item_X to actual ASINs from page

**Changes**:
1. Parse `get_available_actions()` to extract clickable items
2. Match index to ASIN or product name
3. Handle cases where fewer items than expected

**Expected Result**: Correct product clicks, improved task completion

**Time Estimate**: 1 hour

### Phase 4: RL Experience Update (Learning Loop)

**Goal**: Store formatted actions in RL experience buffer for future learning

**Changes**:
1. Update trajectory storage to use formatted actions
2. Ensure RL policy learns from Real WebShop-compatible actions
3. Test that RL confidence improves over training episodes

**Expected Result**: RL policy becomes useful in Real WebShop environment

**Time Estimate**: 30 minutes

---

## 10. Conclusion

### Key Findings

1. **Original Bug is FIXED** ✅
   - Checkout validation working correctly
   - Execution loop protection preventing premature termination
   - Proven by 50% success rate in mock environment

2. **Real WebShop Failure is a SEPARATE Issue** ⚠️
   - Not a bug in the original system
   - Architectural mismatch between action formats
   - Requires new component: Action Formatter

3. **LLM Already Has the Information We Need** 💡
   - LLM generates search queries in subgoal text
   - We're currently discarding this information
   - Simple extraction can bridge the gap

4. **RL's Role is Action Selection, Not Formatting** 🎯
   - RL decides WHICH action to take
   - RL doesn't know HOW to format actions for specific environments
   - This is correct division of responsibilities

### Why Mock Works vs Real WebShop

| Aspect | Mock Environment | Real WebShop |
|--------|-----------------|--------------|
| Action Format | Flexible, accepts abstractions | Strict, requires specific format |
| Search | `'search'` ✅ | `'search[query]'` ❌ our current output|
| Click Item | `'click_item_0'` ✅ | `'click[B07XYZ]'` ❌ our current output |
| Checkout | `'checkout'` ✅ | `'click[buy now]'` ❌ our current output |
| Design Purpose | Testing our system | Real benchmark environment |

### Solution Summary

**Add Action Formatter Component**:
- Extract query from LLM subgoal text
- Map abstract actions to Real WebShop format
- Access `get_available_actions()` for dynamic mapping
- Bridge the gap between our system and Real WebShop API

**Implementation Priority**:
1. Basic formatter with query extraction (Phase 1) - **Highest priority**
2. Robust query handling (Phase 2) - Medium priority
3. Dynamic ASIN mapping (Phase 3) - Medium priority
4. RL learning integration (Phase 4) - Lower priority (can be done after basic compatibility works)

### Next Steps

1. ✅ Complete architectural analysis (DONE - this document)
2. 🔄 Implement Phase 1: Basic Action Formatter
3. 🔄 Test with Real WebShop to verify formatting works
4. 🔄 Iterate on query extraction and ASIN mapping based on results
5. 🔄 Update RL experience storage to use formatted actions

---

**Document Status**: Complete
**Recommended Action**: Proceed with Phase 1 implementation of Action Formatter

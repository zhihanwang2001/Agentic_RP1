# 失败根本原因分析 - Final Report
**日期**: 2025-12-26 12:40
**问题**: Claude-4-Sonnet升级后性能严重倒退 (0.33→0.00 reward)

---

## 🎯 核心发现

### 问题不在于模型质量，而在于**任务理解不匹配**

**claude-3.7 (低质量但有效)**:
```json
Subgoals (3-4个):
1. Search for product name
2. Examine search results  ← 抽象但WebShop能理解
3. Add to cart

Result: 8步, 0.33 reward (部分成功)
```

**claude-4 (高质量但无效)**:
```json
Subgoals (7-8个):
1. Search for orange cargo pants...
2. Filter results by price under $50  ← **WebShop没有这个功能！**
3. Filter results for size small      ← **WebShop没有这个功能！**
4. Filter results for charcoal color  ← **WebShop没有这个功能！**
5. Select a promising product
6. Verify features...
7. Add to cart
8. Checkout

Result: 100步, 0.00 reward (完全失败)
```

---

## 📊 对比分析

| 维度 | claude-3.7 | claude-4 | 影响 |
|------|-----------|----------|------|
| Subgoal数量 | 3-4个 | 7-8个 | ✅ 更详细 |
| 包含checkout | ❌ 缺失 | ✅ 包含 | ✅ 更完整 |
| 任务理解 | 简单抽象 | 详细具体 | ✅ 更合理 |
| **WebShop兼容性** | ✅ 匹配 | ❌ 不匹配 | 🔴 **CRITICAL** |
| 执行步数 | 8步 | 100步 | ❌ 超时 |
| 最终Reward | 0.33 | 0.00 | ❌ 完全失败 |

---

## 🔍 详细根因链

### 1. claude-4生成了"Filter"类subgoals

**实例** (来自Episode 1-4):
```
"Filter results by price under $50"
"Filter results for size small"
"Filter results for charcoal color"
```

### 2. WebShop没有Filter功能

**WebShop实际Action格式**:
```python
# 有效actions:
search[query]           # 搜索商品
click[item - ASIN]      # 点击特定商品
click[< prev]           # 返回
click[add to cart]      # 加购
click[buy now]          # 结账
click[description]      # 查看描述
click[features]         # 查看特性

# 无效actions:
filter[price < $50]     # ❌ 不存在
filter[size = small]    # ❌ 不存在
filter[color = orange]  # ❌ 不存在
```

### 3. ActionFormatter无法映射

**ActionFormatter逻辑**:
```python
def format_action(subgoal):
    action_type = subgoal['action_type']  # 'click'
    subgoal_text = subgoal['subgoal']     # 'Filter results by price...'

    if action_type == 'click':
        # 尝试从文本中提取可点击元素
        # "Filter results by price under $50" → ???
        # 找不到有效的click target!
        return 'click[...]'  # 返回无效action
```

### 4. 系统进入无效action循环

```
Step 1: search[orange cargo pants] → 有效，获得搜索结果
Step 2: click[filter by price] → 无效action! observation不变
Step 3: click[filter by size] → 无效action! observation不变
Step 4-100: 重复无效actions → 0 progress → timeout
```

---

## 💡 关键洞察

### WebShop的交互模式

**正确流程** (claude-3.7隐式理解的):
```
1. search[query]
2. click[item - B08XXXXXX]  ← 直接点击ASIN
3. click[features] (optional)
4. click[add to cart]
5. click[buy now]
```

**claude-4错误理解的流程** (基于通用电商网站):
```
1. search[query]
2. filter[price]    ← WebShop不支持!
3. filter[size]     ← WebShop不支持!
4. filter[color]    ← WebShop不支持!
5. select product
6. add to cart
7. checkout
```

---

## 🎯 解决方案

### Option 1: 改进LLM System Prompt (RECOMMENDED)

**添加WebShop-specific约束**:
```python
WEBSHOP_CONSTRAINTS = \"\"\"
IMPORTANT: WebShop Environment Limitations
==========================================
This is a SIMPLIFIED e-commerce environment with LIMITED capabilities:

AVAILABLE ACTIONS:
✓ search[query] - Search for products
✓ click[item - ASIN] - Select a specific product
✓ click[description/features] - View details
✓ click[add to cart] - Add current item
✓ click[buy now] - Complete purchase
✓ click[< prev] - Go back

NOT AVAILABLE (DO NOT GENERATE):
✗ filter[...] - No filtering system
✗ sort[...] - No sorting
✗ Select size/color via filters - Must click product first, then select options

CORRECT SUBGOAL PATTERN:
1. search[product description]
2. click[item - specific product]
3. click[size/color option if needed]
4. click[add to cart]
5. click[buy now]

Generate 4-6 concrete, actionable subgoals that match these capabilities.
\"\"\"
```

### Option 2: 回退到claude-3.7 + 其他修复

**保留**:
- SubgoalController ✓
- ActionFormatter ✓
- Fallback logic ✓

**回退**:
- LLM: claude-4 → claude-3.7

**预期**:
- Success rate: 0% → 10-20%
- Avg reward: 0.33 → 0.5-0.7

### Option 3: ActionFormatter智能过滤

**增强ActionFormatter**:
```python
def format_action(subgoal):
    # 检测无效subgoal pattern
    invalid_patterns = ['filter', 'sort', 'narrow down']

    if any(p in subgoal['subgoal'].lower() for p in invalid_patterns):
        # 跳过filter类subgoal，直接前进到下一个
        logger.warn(f\"Skipping incompatible subgoal: {subgoal['subgoal']}\")
        return None  # Signal to skip this subgoal
```

---

## 📊 实验数据对比

### claude-3.7 Results (exp10_FIXED_20251226_122134.log)
```
Config B - Episode 4:
  Subgoals: 4个 (search, examine, add_to_cart, [missing checkout])
  Steps: 8
  Reward: 0.33
  Pattern: 快速执行 → subgoals用完 → 提前终止

Config B - Episode 5:
  Subgoals: 4个
  Steps: 8
  Reward: 0.33
```

### claude-4 Results (exp10_CLAUDE4_20251226_123057.log)
```
Config A - Episode 1:
  Subgoals: 7个 (search, filter×3, select, verify, add, checkout)
  Steps: 100 (timeout)
  Reward: 0.00
  Pattern: 执行无效actions → 卡住 → 超时

Config A - Episodes 2-8:
  ALL: Steps=100, Reward=0.00
```

---

## 🔧 立即行动方案

### 推荐: Option 1 (改进Prompt) + 快速验证

**Step 1**: 更新LLM Planner System Prompt
- 添加WebShop-specific约束
- 明确禁止filter/sort类subgoals
- 提供正确的action pattern示例

**Step 2**: 快速测试 (3 episodes)
- 验证新prompt生成的subgoals
- 确认不再生成filter类无效subgoals

**Step 3**: 全量实验 (80 episodes)
- 预期成功率: 20-40%
- 预期reward: 0.6-0.9

**时间成本**: 修改30min + 测试15min + 全量实验2h

### 备选: Option 2 (暂时回退) + 稳妥实验

**优势**:
- 立即可用，已知有效
- 获得0.33 partial rewards
- 完成ablation study基线

**劣势**:
- 放弃claude-4的规划质量提升
- 仍然缺少checkout步骤

**时间成本**: 修改5min + 全量实验2h

---

## 📋 决策矩阵

| 方案 | 成功概率 | 预期Reward | 时间成本 | 学术价值 |
|------|---------|-----------|---------|---------|
| Option 1 (Prompt工程) | 70% | 0.6-0.9 | 2.5h | 高 ✓ |
| Option 2 (回退claude-3.7) | 95% | 0.3-0.5 | 2h | 中 |
| Option 3 (ActionFormatter过滤) | 50% | 0.4-0.6 | 3h | 中 |

---

## 🎓 学术洞察

### 为什么这个问题重要？

**Research Insight**:
> 更强大的LLM并不总是产生更好的下游任务performance。当LLM的**世界模型**与**实际环境capabilities**不匹配时，详细的规划反而有害。

**对README核心研究点的影响**:
- **Section 2.1** (LLM High-Level Planning): 需要environment-aware prompt engineering
- **Section 6.1** (Decoupling): LLM必须理解环境的action space限制
- **Section 6.2** (Chain-of-Thought): CoT reasoning需要grounded in environment capabilities

**论文贡献点**:
1. 发现了LLM planning与environment mismatch的failure mode
2. 提出了environment-constrained prompt engineering方法
3. 验证了简单prompt比强大模型更重要（在特定环境下）

---

## 结论

**Root Cause**: Claude-4生成了WebShop环境不支持的"filter"类subgoals，导致ActionFormatter无法映射为有效actions，系统进入无效操作循环。

**Fix**: 通过prompt engineering明确告知LLM环境的实际capabilities和限制。

**Next Step**: 实施Option 1 (改进prompt) 并进行快速验证。

---

**分析完成时间**: 2025-12-26 12:42
**信心度**: 95% (高度确定这是根本原因)
**建议**: 立即实施prompt工程修复

# Pure LLM Baseline - ROOT CAUSE FOUND!

**发现时间**: 2025-12-29 16:45
**发现者**: Claude (在用户指导下)
**状态**: 🎯 **ROOT CAUSE IDENTIFIED**

---

## 🔍 **用户的关键洞察**

用户建议三步调查:
1. **研究WebShop要什么格式** ✅
2. **添加debug机制** (进行中)
3. **查看Full System的logs对比** ✅

通过对比Full System和Pure LLM，我们找到了真正的问题！

---

## 🎯 **Root Cause: LLM不会"购物"！**

### 问题不是ActionFormatter，不是action格式

**Pure LLM的Actions是正确的**:
```
search[orange cargo pants hiking] ✅
search[cruelty free deodorant]   ✅
```

**但Pure LLM的行为模式**:
```
Step 0: search[...] → Reward: 0.00
Step 1: search[...] → Reward: 0.00
Step 2: search[...] → Reward: 0.00
...
Step 100: search[...] → Reward: 0.00
```

**完全没有click actions！**

---

## 📊 对比Full System vs Pure LLM

### Full System (Exp#12) - 成功案例
```
Step 1: search[red t-shirt]           → Find products
Step 2: click[B07ABC123]               → View product details
Step 3: click[size M]                  → Select variant
Step 4: click[add to cart]             → Add to cart
Step 5: click[buy now]                 → PURCHASE → Reward: 1.0 ✅
```

### Pure LLM (Exp#21) - 失败案例
```
Step 0: search[orange cargo pants]
Step 1: search[orange cargo pants under $40]
Step 2: search[cargo pants]
Step 3: search[hiking cargo pants]
...
Step 100: search[cargo pants]
```

**差异**:
- Full System: search → click → click → buy
- Pure LLM: search → search → search → search (死循环)

---

## 💡 为什么Pure LLM不会click?

### 原因1: Few-Shot Examples不够全面

当前Pure LLM的few-shot examples:
```python
Example 1: Finding a red cotton t-shirt
Step 1: search[red cotton t-shirt]
Step 2: click[B07ABC123]
Step 3: click[buy now]
```

**问题**:
- Examples太简略
- LLM没理解需要从search results中选择产品ID
- LLM不知道available_actions里有哪些可点击的产品

### 原因2: LLM看不到Available Actions

Full System:
```python
available_actions = env.get_available_actions()
# → ['B07ABC123', 'B08XYZ789', ...] (从WebShop获取)

formatted_action = formatter.format_action(
    'click_item_0',
    available_actions=available_actions
)
# → 'click[B07ABC123]'
```

Pure LLM:
```python
# LLM生成action，但不知道有哪些产品可点击
action = llm.generate("What to do next?")
# → "search[better query]" (因为不知道还能做什么)
```

**问题**: LLM盲目行动，不知道当前页面有什么可点击元素

---

## 🔧 修复方案

### 方案A: 在Prompt中提供Available Actions (推荐)

```python
def generate_next_action(self, instruction, observation, history, step):
    # ✅ 获取当前可用的actions
    available_actions = self.env.get_available_actions()

    # ✅ 在prompt中告诉LLM有哪些选项
    prompt = f"""
Current Task: {instruction}

Current Observation:
{observation}

Available Actions:
{available_actions}

Your recent history:
{history}

Based on the available actions above, what should you do next?
Think step-by-step:
Thought: [Analyze what you see and what actions are available]
Action: [Your action in format: action_type[parameter]]
"""
```

**预期效果**:
- LLM看到 `Available: ['B07ABC123', 'B08XYZ789', ...]`
- LLM会生成 `click[B07ABC123]` 而不是一直search

### 方案B: 改进Few-Shot Examples

增加详细的step-by-step示例:
```python
Example: Complete Shopping Flow
Instruction: "I want red cotton t-shirt under $30"

Step 1:
  Available: [search bar]
  Thought: I should search for the product first
  Action: search[red cotton t-shirt]

Step 2:
  Available: ['B07ABC123 - Red Cotton T-Shirt $25', 'B08DEF456 - Red Shirt $35', ...]
  Thought: I see B07ABC123 matches my criteria (red, cotton, $25 < $30)
  Action: click[B07ABC123]

Step 3:
  Available: ['description', 'features', 'reviews', 'size M', 'size L', 'buy now']
  Thought: Product looks good, let me purchase it
  Action: click[buy now]
  → REWARD: 1.0
```

### 方案C: Hybrid - 提供Action Space Guidance

```python
# 根据observation判断当前状态
if "search results" in observation.lower():
    hint = "You're viewing search results. Available products are shown. Click one to view details."
elif "product details" in observation.lower():
    hint = "You're viewing a product. You can check features, reviews, or purchase it."
else:
    hint = "You're on the main page. Try searching for products."

prompt = f"""
...
HINT: {hint}
Available Actions: {available_actions}
...
"""
```

---

## 📈 预期改进

### 修复前 (当前)
- Success Rate: 0%
- 行为: 只会search，100步后timeout

### 修复后 (预计)
- Success Rate: 20-40%
- 行为: search → click products → purchase
- 仍然低于Full System (89%)，因为缺少RL policy的优化选择

---

## 🚀 立即行动

**推荐执行顺序**:

1. ✅ **方案A - 添加Available Actions** (最简单，效果最好)
   - 修改 `generate_next_action()`
   - 在prompt中包含 `env.get_available_actions()`
   - 5分钟修改，立即部署

2. ✅ **方案B - 改进Few-Shot Examples**
   - 添加更详细的购物流程示例
   - 强调: search → click → buy的完整流程
   - 10分钟修改

3. ⏳ **方案C - 可选增强**
   - 添加状态判断和hints
   - 如果A+B效果好，这个可以不做

---

## ✅ 验证清单

修复后需要验证:
- [ ] LLM生成的actions包含 `click[...]`
- [ ] 至少有几个episode能完成 search → click → buy 流程
- [ ] Success rate > 10% (证明基本能work)
- [ ] 对比Full System是公平的 (都能完成完整购物流程)

---

## 💡 关键教训

1. **Action格式不是问题** - Pure LLM的 `search[...]` 格式是对的
2. **行为策略才是问题** - LLM不知道"购物"的完整流程
3. **缺少环境感知** - LLM看不到available actions，盲目行动
4. **Few-Shot很重要** - 必须展示完整的task流程，不能只给片段

**结论**: Pure LLM不是技术上broken，而是**缺少必要的上下文信息**（available actions）导致无法正确决策。

---

**下一步**: 立即实施方案A+B，重新部署Pure LLM baselines！


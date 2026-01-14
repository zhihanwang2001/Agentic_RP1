# Pure LLM Baseline Bug Analysis

**发现时间**: 2025-12-29 15:35
**发现者**: User
**严重程度**: 🔴 CRITICAL

---

## Bug描述

Pure LLM baselines (Exp#21和Exp#23) 0%成功率的根本原因：
**ActionFormatter破坏了LLM直接生成的actions**

---

## 证据

### 观察到的行为
```
Step 3: click[orange → click[orange → Reward: 0.00
Step 4: click[price under $50 → click[price under $50 → Reward: 0.00
```

这些不是valid WebShop actions！

### 正确的WebShop actions应该是
```
search[orange cargo pants]
click[B07ABC123]  (ASIN code from available_actions)
click[< prev]
click[buy now]
```

---

## 根本原因

### Pure LLM的代码流程

1. **LLM生成action** (已经是完整格式):
```python
action = "search[orange cargo pants]"
```

2. **传给ActionFormatter**:
```python
formatted_action = self.action_formatter.format_action(
    abstract_action=action,  # ← "search[orange cargo pants]"
    subgoal={'subgoal': 'Direct LLM action', 'action_type': action},
    ...
)
```

3. **ActionFormatter的逻辑**:
```python
if abstract_action == 'search':  # ← 匹配失败！
    return self._format_search(subgoal, context)
elif abstract_action.startswith('click_item_'):  # ← 也匹配失败
    ...
```

4. **结果**:
- ActionFormatter期待的是 `'search'`, `'click_item_0'`等抽象action
- 但Pure LLM传入的是 `'search[orange]'`, `'click[item]'`等完整action
- Formatter无法识别，直接返回原始输入 or fallback

---

## 对比Full System

### Full System (Exp#12)的流程

1. **RL Policy生成abstract action**:
```python
action = "search"  # 抽象action
```

2. **传给ActionFormatter with subgoal**:
```python
formatted_action = action_formatter.format_action(
    action="search",  # 抽象的
    subgoal={'subgoal': 'Search for red t-shirt', ...},
    ...
)
```

3. **ActionFormatter提取query from subgoal**:
```python
def _format_search(self, subgoal, context):
    query = extract_query_from_subgoal(subgoal['subgoal'])
    return f"search[{query}]"  # → "search[red t-shirt]"
```

4. **结果**: 正确的WebShop action ✅

---

## 为什么不公平

### Pure LLM的困境
1. LLM生成 `search[orange cargo pants]` → 符合WebShop格式 ✅
2. 但Formatter再处理后变成 `search[orange]` → 破坏了 ❌
3. WebShop无法识别 `click[orange]` 这种action
4. 所有reward都是0

### Full System的优势
1. RL生成抽象action `search`
2. Formatter + Subgoal正确拼接成 `search[red t-shirt]`
3. WebShop识别并执行 ✅
4. 获得正确reward

**结论**: Pure LLM被Formatter拖累了！

---

## 修复方案

### 方案A: Pure LLM不使用Formatter (推荐)

```python
# 修改Pure LLM的run loop
while not done:
    action = self.generate_next_action(...)  # LLM直接生成

    # ✅ 直接使用LLM生成的action，不经过formatter
    obs, reward, done, truncated, info = self.env.step(action)
```

**优点**:
- 公平对比
- LLM完全控制action格式
- 不依赖额外组件

**缺点**:
- LLM必须生成正确的WebShop格式

### 方案B: 修改Formatter识别完整action

```python
def format_action(self, abstract_action, ...):
    # 检查是否已经是完整格式
    if '[' in abstract_action and ']' in abstract_action:
        return abstract_action  # 直接返回

    # 否则按原逻辑处理
    if abstract_action == 'search':
        ...
```

**优点**:
- 向后兼容
- 两种模式都支持

**缺点**:
- Formatter逻辑复杂化

---

## 建议

**立即执行方案A**：

1. Kill当前运行的Exp#21和Exp#23
2. 修改代码：Pure LLM直接使用LLM生成的action
3. 重新运行

**预期结果**:
- Pure LLM成功率应该提升到20-40%
- 证明LLM可以生成valid actions
- 对比更公平

---

## 受影响的文件

- `experiments/experiment_21_pure_llm_fixed.py` (需修改)
- `experiments/experiment_23_pure_llm_with_memory.py` (需修改)

---

## 修复后的代码

```python
# experiment_21_pure_llm_fixed.py (line 295-303)

# 旧代码 (WRONG):
formatted_action = self.action_formatter.format_action(
    abstract_action=action,
    subgoal={'subgoal': 'Direct LLM action', 'action_type': action},
    current_obs=str(obs),
    context={'instruction': instruction}
)
obs, reward, done, truncated, info = self.env.step(formatted_action)

# 新代码 (CORRECT):
# Pure LLM直接使用LLM生成的action，不经过formatter
obs, reward, done, truncated, info = self.env.step(action)
```

---

## 验证清单

修复后需要验证：

- [ ] LLM生成的action格式正确 (search[...], click[...])
- [ ] WebShop能正确识别action
- [ ] Reward > 0 至少出现几次
- [ ] 成功率 > 10%
- [ ] 对比Full System是公平的

---

**紧急程度**: 🔴 **立即修复**

如果不修复，Pure LLM baseline完全不可用，论文无法投稿！

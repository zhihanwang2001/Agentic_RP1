# 系统架构详解：WebShop + LLM + RL完整流程

**日期**: 2025-12-27
**目的**: 在Phase 2实验设计前，完整理解系统工作原理

---

## 1. 当前使用的RL算法

### **算法类型：Embedding-based RL Policy（自定义算法）**

**不是**传统的RL算法（PPO/SAC/DQN等），而是一个创新的**语义相似度驱动的RL策略**。

#### 核心机制：

```python
class EmbeddingBasedRLPolicy:
    """
    基于Embedding的RL策略

    核心创新：
    1. 使用语义embedding表示状态和子目标
    2. 通过相似度匹配查找历史经验
    3. 加权投票选择最佳动作
    """
```

#### 工作原理（3步骤）：

**Step 1: 经验存储**
```python
# 每次执行后存储：
experience = {
    'state_embedding': embedding(current_state),      # 当前状态的embedding
    'subgoal_embedding': embedding(current_subgoal),  # 子目标的embedding
    'action': action_taken,                           # 执行的动作
    'reward': reward_received                         # 获得的奖励
}
self.experiences.append(experience)
```

**Step 2: 相似度检索**
```python
# 新状态到来时，查找相似的历史经验
def select_action(state, subgoal):
    state_emb = get_embedding(state)
    subgoal_emb = get_embedding(subgoal)

    # 计算与所有历史经验的相似度
    for exp in self.experiences:
        state_sim = cosine_similarity(state_emb, exp['state_emb'])
        subgoal_sim = cosine_similarity(subgoal_emb, exp['subgoal_emb'])

        # 加权组合（默认subgoal_weight=0.6）
        total_sim = state_sim * 0.4 + subgoal_sim * 0.6

        if total_sim > threshold:  # 默认0.65
            # 找到相似经验，使用其动作
            return exp['action']
```

**Step 3: ε-greedy探索**
```python
# 以ε概率（默认0.1）随机探索
if random() < epsilon:
    return random_action()  # 探索
else:
    return best_action_from_similarity()  # 利用
```

#### 关键参数：

| 参数 | 默认值 | 含义 |
|------|--------|------|
| `similarity_threshold` | 0.65 | 相似度阈值（超过才使用历史经验） |
| `epsilon` | 0.1 | 探索率（10%随机动作） |
| `subgoal_weight` | 0.6 | 子目标在相似度计算中的权重 |
| `embedding_model` | text-embedding-v4 | 阿里云DashScope embedding |
| `embedding_dimension` | 1024 | Embedding维度 |

#### 与传统RL算法对比：

| 特性 | 传统RL (PPO/SAC) | Embedding-based RL |
|------|------------------|-------------------|
| **状态表示** | 固定维度向量 | 语义embedding |
| **学习方式** | 梯度下降优化网络 | 经验匹配 + 相似度 |
| **泛化能力** | 需要大量训练 | 零样本泛化（相似任务） |
| **数据效率** | 低（需要大量样本） | 高（每个经验都有价值） |
| **冷启动** | 困难 | 容易（语义相似度） |

---

## 2. WebShop完整工作流程

### WebShop环境介绍

**WebShop**: 模拟的电商购物环境（类似Amazon）

**任务示例**:
> "I'm looking for a red cotton t-shirt in size M under $30"

**环境特点**:
- 文本环境（所有交互都是文本）
- 真实商品数据
- 多步骤任务（搜索→浏览→选择→购买）

### 动作空间

WebShop支持以下动作类型：

```python
# 1. Search动作
"search[red cotton t-shirt]"

# 2. Click动作（点击商品）
"click[B0ABCD1234]"  # ASIN是商品ID

# 3. 选项动作（选择颜色/尺寸等）
"click[size M]"
"click[color red]"

# 4. 导航动作
"click[< prev]"  # 上一页
"click[next >]"  # 下一页
"click[back to search]"  # 返回搜索

# 5. 购买动作
"click[buy now]"
```

### 观察空间

环境返回的观察（文本）包含：

```
[Current Page]
WebShop [Search] [Cart]

Instruction: Find a red cotton t-shirt in size M under $30

[Search Results]
1. B0ABCD1234 - Red Cotton T-Shirt - $24.99
   Rating: 4.5/5.0 | Size: S, M, L, XL

2. B0EFGH5678 - Blue Cotton Shirt - $19.99
   ...

[Actions]
- search[query]
- click[item]
- click[< prev]
- click[next >]
```

---

## 3. LLM + RL协同流程（完整）

### 架构组件

```
┌─────────────────────────────────────────────────────────┐
│                    Episode开始                           │
└───────────────────┬─────────────────────────────────────┘
                    │
                    ▼
    ┌───────────────────────────────────┐
    │  1. LLM Planner                   │
    │  - 输入：任务指令 + 初始状态       │
    │  - 输出：子目标序列                │
    │  Example:                          │
    │    Subgoal 1: Search for item     │
    │    Subgoal 2: Select correct item │
    │    Subgoal 3: Choose options      │
    │    Subgoal 4: Purchase            │
    └───────────────┬───────────────────┘
                    │
                    ▼
    ┌───────────────────────────────────┐
    │  2. Subgoal Controller            │
    │  - 管理当前执行哪个子目标          │
    │  - 检测子目标完成                  │
    │  - 推进到下一个子目标              │
    └───────────────┬───────────────────┘
                    │
                    ▼
    ┌───────────────────────────────────┐
    │  3. RL Policy选择 (Confidence)    │
    │                                    │
    │  如果 confidence > threshold:     │
    │    使用RL Policy执行              │
    │  否则:                             │
    │    Fallback到Semantic Mapper      │
    └───────────────┬───────────────────┘
                    │
        ┌───────────┴──────────┐
        ▼                      ▼
┌──────────────┐      ┌───────────────┐
│ RL Policy    │      │ Semantic      │
│ (Embedding)  │      │ Mapper        │
│              │      │ (LLM翻译)     │
│ 查找相似经验  │      │ 子目标→动作   │
│ 返回最佳动作  │      │               │
└──────┬───────┘      └───────┬───────┘
       │                      │
       └──────────┬───────────┘
                  ▼
        ┌─────────────────┐
        │  4. Execute      │
        │  Action in Env   │
        └─────────┬────────┘
                  │
                  ▼
    ┌─────────────────────────────────┐
    │  5. Receive Feedback            │
    │  - observation (新状态文本)      │
    │  - reward (奖励)                 │
    │  - done (任务是否结束)           │
    └─────────────┬───────────────────┘
                  │
                  ▼
    ┌─────────────────────────────────┐
    │  6. Update                      │
    │  - RL Policy存储新经验           │
    │  - Subgoal Controller检查完成    │
    │  - 计算subgoal reward           │
    └─────────────┬───────────────────┘
                  │
                  ▼
            是否完成任务？
              ／      ＼
            否          是
            ↓           ↓
        返回Step 2    Episode结束
```

---

## 4. 详细执行流程示例

### 任务: "Find a red cotton t-shirt in size M under $30"

#### **Step 1: LLM生成子目标**

```python
# LLM Planner输出
subgoals = [
    {
        'subgoal': 'Search for red cotton t-shirt',
        'action_type': 'search',
        'priority': 1,
        'reasoning': 'First need to find relevant products'
    },
    {
        'subgoal': 'Select product under $30',
        'action_type': 'click',
        'priority': 2,
        'reasoning': 'Choose affordable option'
    },
    {
        'subgoal': 'Select size M and color red',
        'action_type': 'click',
        'priority': 3,
        'reasoning': 'Match exact requirements'
    },
    {
        'subgoal': 'Purchase the item',
        'action_type': 'buy',
        'priority': 4,
        'reasoning': 'Complete the purchase'
    }
]
```

#### **Step 2: 执行Subgoal 1 - Search**

```python
# Subgoal Controller
current_subgoal = subgoals[0]  # "Search for red cotton t-shirt"

# RL Policy决策
state = "WebShop [Search] [Cart]"
action, confidence = rl_policy.select_action(state, current_subgoal)

# 假设confidence = 0.45 (< 0.6 threshold)
# → Fallback到Semantic Mapper

# Semantic Mapper (用LLM翻译)
action = semantic_mapper.map(current_subgoal, state)
# 输出: "search[red cotton t-shirt]"

# 执行
obs, reward, done = env.step(action)
# obs = "Search results: [1] B0ABC... Red Cotton T-Shirt $24.99 ..."

# 存储经验
rl_policy.store_experience(state, current_subgoal, action, reward)

# Controller检查：是否完成这个子目标？
# 检测到搜索结果 → 完成
# 推进到Subgoal 2
```

#### **Step 3: 执行Subgoal 2 - Select Product**

```python
current_subgoal = subgoals[1]  # "Select product under $30"
state = "Search results: [1] B0ABC... $24.99, [2] B0DEF... $35.00"

# RL Policy决策
action, confidence = rl_policy.select_action(state, current_subgoal)

# 假设经过前面的学习，confidence = 0.72 (> 0.6)
# → 使用RL Policy!

# RL查找相似经验：
# 之前遇到过类似情况：选择价格低的商品
# 返回: "click[B0ABCD1234]"

env.step("click[B0ABCD1234]")
# obs = "Product page: Red Cotton T-Shirt $24.99, Size: [S] [M] [L]"

# Controller检查：页面变化了 → 完成
# 推进到Subgoal 3
```

#### **Step 4: 执行Subgoal 3 - Select Options**

```python
current_subgoal = subgoals[2]  # "Select size M and color red"
state = "Product page: Size [S] [M] [L], Color: [red] [blue]"

# RL Policy (假设confidence高)
action = "click[size M]"
env.step(action)

action = "click[color red]"
env.step(action)

# Controller检查：选项已选择 → 完成
# 推进到Subgoal 4
```

#### **Step 5: 执行Subgoal 4 - Purchase**

```python
current_subgoal = subgoals[3]  # "Purchase the item"
state = "Product page: [Buy Now] button available"

action = "click[buy now]"
obs, reward, done = env.step(action)

# reward = 1.0 (成功购买！)
# done = True

# Episode结束
```

---

## 5. 奖励机制

### 双层奖励设计

```python
total_reward = environment_reward + subgoal_reward

# Environment Reward (来自WebShop)
# - 购买正确商品: +1.0
# - 购买错误商品: +0.5
# - 超时/失败: 0.0

# Subgoal Reward (我们设计)
def calculate_subgoal_reward(action, current_subgoal, next_obs):
    """
    根据子目标完成情况给予奖励
    """
    if subgoal_completed(current_subgoal, next_obs):
        return +0.1  # 完成子目标奖励
    elif action_relevant_to_subgoal(action, current_subgoal):
        return +0.05  # 相关动作奖励
    else:
        return -0.01  # 无关动作惩罚
```

### 奖励示例

```
Episode流程:
┌─────────────────┬──────────────┬──────────────┬───────────┐
│ Action          │ Env Reward   │ Subgoal Rew  │ Total     │
├─────────────────┼──────────────┼──────────────┼───────────┤
│ search[...]     │ 0.0          │ +0.1 (完成)  │ +0.1      │
│ click[item]     │ 0.0          │ +0.1 (完成)  │ +0.1      │
│ click[size M]   │ 0.0          │ +0.05 (相关) │ +0.05     │
│ click[color]    │ 0.0          │ +0.1 (完成)  │ +0.1      │
│ click[buy now]  │ +1.0 (成功)  │ +0.1 (完成)  │ +1.1      │
└─────────────────┴──────────────┴──────────────┴───────────┘
总奖励: 1.45
```

---

## 6. 关键机制

### 6.1 Confidence Threshold机制

```python
# 这是实验中发现的关键超参数
rl_confidence = rl_policy.get_confidence(state, subgoal)

if rl_confidence > threshold:  # threshold = 0.6 或 0.8
    action = rl_policy.select_action(state, subgoal)
    source = "RL Policy"
else:
    action = semantic_mapper.map_to_action(state, subgoal)
    source = "Semantic Mapper (LLM)"
```

**Phase 1发现**:
- threshold=0.8时成功率72% vs threshold=0.6时48%
- 更高阈值促进RL更积极学习

### 6.2 Loop Detection机制

```python
# 防止陷入重复动作循环
last_action = None
repeat_count = 0
MAX_REPEATS = 5

for step in episode:
    action = select_action(...)

    if action == last_action:
        repeat_count += 1
        if repeat_count >= MAX_REPEATS:
            # 强制切换动作
            action = random_action()
    else:
        repeat_count = 0

    last_action = action
```

### 6.3 Subgoal Completion Detection

```python
def should_advance_subgoal(observation, action_type):
    """
    根据观察判断子目标是否完成
    """
    if action_type == 'search':
        # 看到搜索结果
        return 'back to search' in obs or has_asin_pattern(obs)

    elif action_type == 'click':
        # 页面发生变化
        return 'features' in obs or 'buy now' in obs

    elif action_type == 'buy':
        # 购买成功
        return reward > 0.5
```

---

## 7. Phase 1验证的关键问题

| 问题 | 答案 | 证据 |
|------|------|------|
| RL Policy重要吗？ | **极其重要** | 无RL: 0%成功率 vs 有RL: 48-88% |
| RL能学会吗？ | **能学会** | 从0.6%使用率 → 68.9%，从48% → 88% |
| Few-shot有用吗？ | **阶段性** | Early: 反而降低性能；Late: 有帮助 |
| Threshold重要吗？ | **很重要** | 0.8优于0.6 (72% vs 48%) |

---

## 8. Phase 2可以探索的方向

### 8.1 算法层面

**当前限制**:
- 不是标准RL算法（难以与baseline比较）
- 没有策略梯度优化
- 依赖embedding质量

**可能改进**:
1. **混合算法**
   ```python
   # PPO + Embedding-based
   action_ppo = ppo_policy.select(state)
   action_emb = embedding_policy.select(state, subgoal)

   # Weighted combination
   final_action = combine(action_ppo, action_emb, weights)
   ```

2. **Meta-learning**
   - 使用MAML快速适应新任务
   - 利用embedding做task clustering

3. **Hierarchical DQN**
   - 高层：LLM生成子目标
   - 低层：DQN执行动作
   - 与当前架构更接近

### 8.2 环境层面

**当前**: WebShop (电商任务)

**扩展**:
1. **ALFRED** (已有代码)
   - 具身AI任务
   - 更复杂的状态空间
   - 测试泛化能力

2. **多环境泛化**
   - WebShop + ALFRED + VirtualHome
   - 测试跨域迁移

### 8.3 规模层面

**当前**: 100 episodes

**扩展**:
- 500-1000 episodes长期学习
- 测试渐近性能
- 分析学习饱和点

---

## 9. 与论文的对应关系

### 理论声称 → 实验验证

| README.md理论 | Phase 1验证 | 证据 |
|--------------|------------|------|
| LLM高层规划 | ✅ 验证 | LLM生成子目标有效 |
| RL低层执行 | ✅ 验证 | 无RL: 0%成功率 |
| 层次化架构 | ✅ 验证 | 48% → 88%学习曲线 |
| 子目标映射 | ✅ 验证 | SemanticMapper工作 |
| 奖励机制 | ✅ 验证 | 双层奖励有效 |
| Few-shot Learning | ⚠️ 复杂 | **新发现**: 阶段依赖 |
| Confidence Threshold | ✅ 验证 | **新发现**: 关键超参数 |

---

## 10. 总结：系统优势与局限

### ✅ 优势

1. **语义泛化能力强**
   - 不需要大量训练就能处理相似任务
   - Embedding提供零样本迁移

2. **数据效率高**
   - 每个经验都有价值
   - 不需要数百万样本

3. **可解释性好**
   - 可以查看为什么选择某个动作（相似度）
   - LLM子目标是人类可读的

4. **实验证明有效**
   - Phase 1数据：88%成功率
   - 统计显著性p<0.001

### ❌ 局限

1. **不是标准算法**
   - 难以与SOTA比较
   - 学术界接受度可能有限

2. **依赖Embedding质量**
   - Embedding模型的bias会影响性能
   - API调用成本

3. **探索不充分**
   - ε-greedy很简单
   - 没有UCB/Thompson Sampling等高级方法

4. **缺乏理论保证**
   - 没有收敛性证明
   - 没有regret bound

---

**Phase 2建议**:
1. 先做可视化和论文撰写（强化Phase 1结论）
2. 再设计Phase 2实验（选择上述方向之一深入）
3. 考虑与标准RL算法对比（增加学术可信度）

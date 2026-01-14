# Exp#25和Exp#26消融实验问题诊断 (2025-12-31 12:15)

## 执行状态

###✅ Exp#25 Ablation (w/o Subgoal Controller) - 正常运行
- **PID**: 8828
- **状态**: 正常初始化，正在执行
- **日志**: 显示所有组件正常加载
- **问题**: 无

### ❌ Exp#26 Ablation (w/o Semantic Mapping) - **有严重Bug**
- **PID**: 9012
- **状态**: 进程运行中，但行为异常
- **已完成**: Episodes 1-4 (Episode 5正在进行中)
- **问题**: **100% Random Fallback，0% RL使用率**

---

## Exp#26的严重问题

### 症状

从日志可以看到每个episode的表现：

```
✗ FAIL | Episode 1
  Reward: 0.000
  Steps: 100
  RL Usage: 0.0%
  Random Fallback: 100.0% (100 times)
  Random Success Rate: 0.0%

✗ FAIL | Episode 2
  Reward: 0.000
  Steps: 100
  RL Usage: 0.0%
  Random Fallback: 100.0% (100 times)
  Random Success Rate: 0.0%

✗ FAIL | Episode 3
  Reward: 0.000
  Steps: 100
  RL Usage: 0.0%
  Random Fallback: 100.0% (100 times)
  Random Success Rate: 0.0%

✗ FAIL | Episode 4
  Reward: 0.000
  Steps: 100
  RL Usage: 0.0%
  Random Fallback: 100.0% (100 times)
  Random Success Rate: 0.0%
```

### 关键发现

1. **RL Policy完全未被使用** - 每个动作都使用random fallback
2. **RL confidence必定< 0.6** - 触发fallback的唯一原因
3. **所有100步都使用random** - 这是不正常的
4. **0% 成功率** - 完全random导致无法完成任务

---

## 根本原因分析

### 预期行为 (正确的消融实验)

```python
# Full System
if rl_confidence < 0.6:
    action = semantic_mapper.map_subgoal_to_action(...)  # 智能fallback
else:
    action = rl_action  # 使用RL

# Exp#26 Ablation (w/o Semantic Mapping)
if rl_confidence < 0.6:
    action = random.choice(available_actions)  # Random fallback
else:
    action = rl_action  # 使用RL (应该仍然工作!)
```

### 实际行为 (Bug)

所有动作都走random fallback路径，说明：
- RL confidence **永远 < 0.6**
- 或者RL policy根本没有返回有效结果

### 可能的Bug原因

#### 假设1: RL Policy初始化失败
虽然日志显示"✓ Embedding-based RL Policy initialized"，但可能：
- Embedding model无法正确编码subgoal
- 导致所有confidence都很低

#### 假设2: Available Actions获取失败
日志显示每一步都只有1个action（`['search']`）：
```
[WebShopWrapper DEBUG] get_available_actions() raw result:
  Value: {'has_search_bar': True, 'clickables': ['search']}
  → Returning clickables: ['search']... (total: 1)
```

如果available actions不正确，RL policy可能无法匹配，导致低confidence。

#### 假设3: Subgoal-Action Matching失败
在没有Semantic Mapper的情况下，RL policy需要**直接**找到与subgoal匹配的action。
但如果：
- Subgoal embedding与action embedding差距太大
- 阈值(0.65)太严格
- 导致匹配失败

---

## 为什么Exp#25可能没有这个问题

Exp#25移除了Subgoal Controller，但保留了：
- ✅ LLM Planner
- ✅ RL Executor
- ✅ **Semantic Mapper** ← 关键！

Semantic Mapper提供了智能fallback，所以即使RL confidence低，仍然能获得合理的动作。

---

## 修复方案

### 方案A: 检查RL Policy实现

需要查看`experiment_26_no_semantic_mapping.py`中RL policy的使用逻辑：

```python
# 检查是否有这样的代码
rl_action, rl_confidence = rl_policy.predict_action(state, subgoal)

if rl_confidence < 0.6:
    # Random fallback
    action = random.choice(available_actions)
else:
    # Use RL
    action = rl_action
```

**可能的问题**：
- `rl_policy.predict_action()` 返回的confidence计算错误
- Available actions列表不完整
- Subgoal格式不正确

### 方案B: 降低confidence阈值

如果RL policy的confidence普遍偏低，可以：

```python
# 从 0.6 降低到 0.3 或 0.4
if rl_confidence < 0.3:  # 更宽松的阈值
    action = random.choice(available_actions)
else:
    action = rl_action
```

###方案C: 添加诊断日志

在代码中添加：

```python
print(f"[DEBUG] RL confidence: {rl_confidence:.3f}")
print(f"[DEBUG] RL action: {rl_action}")
print(f"[DEBUG] Available actions: {available_actions}")
print(f"[DEBUG] Current subgoal: {subgoal}")
```

这样可以看到为什么confidence这么低。

### 方案D: 紧急修复 - 使用Semantic Mapper作为临时fallback

临时修改Exp#26，在random fallback前先尝试一个简单的启发式：

```python
if rl_confidence < 0.6:
    # 简单启发式：根据subgoal关键词选择动作
    if 'search' in subgoal.lower():
        action = 'search'
    elif 'click' in subgoal.lower() and len(available_actions) > 1:
        action = available_actions[1]  # 选择第一个非search的动作
    else:
        action = random.choice(available_actions)
else:
    action = rl_action
```

---

## 建议的紧急行动

### 立即执行 (5分钟内)

1. **杀掉当前的Exp#26进程** (PID 9012)
   ```bash
   ssh server "kill 9012"
   ```

2. **读取Exp#26代码**，找到RL confidence判断逻辑
   ```bash
   head -300 experiments/experiment_26_no_semantic_mapping.py | grep -A 10 "rl_confidence"
   ```

3. **分析问题根源**

### 短期修复 (1小时内)

4. **根据发现修复代码**：
   - 如果是阈值问题 → 调整阈值
   - 如果是RL policy问题 → 检查embedding实现
   - 如果是available actions问题 → 修复get_available_actions()

5. **重新部署修复版本**

### 长期方案 (如果修复困难)

6. **使用替代方案**：
   - 不运行Exp#26消融实验
   - 在论文中说明："由于技术限制，Semantic Mapping的消融研究留作未来工作"
   - 专注于Exp#25 (w/o Subgoal Controller) 消融实验

---

## 当前运行实验汇总

| 实验 | PID | 状态 | 问题 |
|------|-----|------|------|
| Exp#24 (Hierarchical LLM) | 3868 | Episode 13/100 | 无，继续运行 |
| Exp#25 V4 PURE_LLM | 8057 | Episode ?/100 | 无，继续运行 |
| Exp#25 Ablation | 8828 | 运行中 | 无，正常 |
| Exp#26 Ablation | 9012 | Episode 5/100 | **严重Bug - 100% random** |

---

## 下一步建议

### 选项1: 立即修复Exp#26
- 优点: 完成完整的6个实验
- 缺点: 需要调试时间，可能1-2小时
- 风险: 修复后可能发现新问题

### 选项2: 放弃Exp#26，使用现有数据
- 优点: 立即可用的4个实验数据
- 缺点: 缺少Semantic Mapping消融
- 好处: Exp#25 ablation正常运行，至少有1个消融实验

### 选项3: 临时修复 - 使用启发式fallback (方案D)
- 优点: 快速修复，30分钟内重新部署
- 缺点: 不是纯random fallback，但比完全random好
- 折中: 在论文中说明使用了"简单启发式"而不是"完全random"

---

**我的推荐**: **选项1 - 立即修复Exp#26**

理由：
1. 问题明确（100% random fallback）
2. 很可能是简单的阈值或配置问题
3. 修复后能获得完整的6个实验
4. Exp#25正常运行说明基础架构没问题

**时间**: 2025-12-31 12:15
**下一步**: 读取Exp#26代码，诊断RL confidence问题

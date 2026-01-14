# Experiment #12 & #15 灾难性失败 - 根本原因分析

**日期**: 2025-12-27 10:08
**严重性**: 🔴 CRITICAL
**影响**: 90个episodes全部失败 (0% success rate)

---

## 执行摘要

两个新实验（Exp#12和Exp#15）使用Claude Sonnet 4.5后，性能出现灾难性下降：

| 指标 | Exp#11 Config A | Exp#12/15 | 下降幅度 |
|------|----------------|-----------|---------|
| Success Rate | **48%** (24/50) | **0%** (0/90) | **-100%** |
| Avg Reward | **1.400** | **0.600** | **-57%** |
| Avg Steps | 48.1 | 100.0 | **+108% (全部timeout)** |
| RL Usage | 32.7% | 0.0% | **-100%** |

**关键发现**: 所有90个episodes都达到100步上限并失败，RL完全未使用。

---

## 详细数据分析

### Experiment #12: Few-shot Validation (40 episodes)

#### Config A1 (With Few-shot) - 20 episodes

```json
{
  "success_rate": "0% (0/20)",
  "avg_reward": 0.600,
  "avg_steps": 100.0,
  "rl_usage": 0.0%,
  "avg_subgoals": 7.3,
  "total_loop_detected": 320,  // 平均16次/episode

  "pattern": "所有20个episodes完全相同：
    - Reward: 0.6 (固定值)
    - Steps: 100 (timeout)
    - RL Usage: 0.0%
    - Loop Detected: 16 per episode"
}
```

#### Config A2 (Without Few-shot) - 20 episodes

```json
{
  "success_rate": "0% (0/20)",
  "avg_reward": 0.600,
  "avg_steps": 100.0,
  "rl_usage": 0.0%,
  "avg_subgoals": 7.3,
  "total_loop_detected": 320,  // 平均16次/episode

  "pattern": "与Config A1完全一致的失败模式"
}
```

**重要发现**: Few-shot vs No few-shot **没有任何差异**，说明问题不在LLM规划层面。

---

### Experiment #15: Extended Config A (50 episodes)

```json
{
  "success_rate": "0% (0/50)",
  "avg_reward": 0.600,
  "avg_steps": 100.0,
  "total_loop_detected": 未知,

  "pattern": "与Exp#12完全相同的失败模式"
}
```

---

## 根本原因分析

### 证据1: Loop Detection日志

从Exp#12 Episode 1的日志：

```
--- config_a1_with_fewshot - Episode 1/20 ---

⚠️ LOOP DETECTED: 'click' repeated 5 times
  ↩️  Escape action: back

⚠️ LOOP DETECTED: 'click' repeated 5 times
  ↩️  Escape action: back

⚠️ LOOP DETECTED: 'add_to_cart' repeated 5 times
  ↩️  Escape action: back

⚠️ LOOP DETECTED: 'checkout' repeated 5 times
  ↩️  Escape action: back

⚠️ LOOP DETECTED: 'checkout' repeated 5 times
  ↩️  Escape action: back

[... 'checkout' loop重复了11次 ...]

⚠️ LOOP DETECTED: 'checkout' repeated 5 times
  ↩️  Escape action: back

  Result: FAIL | Reward: 0.60 | Steps: 100
```

**总计**: 16个loops在单个episode中被检测到。

---

### 证据2: 循环的循环 (Loop-in-Loop)

**问题**: Loop Detection机制本身陷入了一个元循环

**循环模式**:
```
Step 1-5: System tries 'checkout'
Step 6: Loop Detection → Execute 'back'
Step 7-11: System tries 'checkout' again (因为回到了之前的状态)
Step 12: Loop Detection → Execute 'back' again
Step 13-17: 'checkout' again...
...
(重复至100 steps timeout)
```

**根本问题**:
1. Loop Detection的逃逸策略**'back'无效** - 返回后系统重新进入相同状态
2. 当'back'也成为循环一部分时，**没有二级逃逸机制**

---

### 证据3: RL完全未使用 (0% usage)

**Exp#11 Config A**: RL usage从0% → 60.9%演化
**Exp#12/15**: RL usage始终0%

**可能原因**:
1. **代码bug**: ActionFormatter修复可能破坏了RL调用路径
2. **RL confidence问题**: RL Policy从未达到使用阈值
3. **循环导致**: 系统陷入循环，从未正常执行RL预测逻辑

---

### 证据4: 固定的0.600 Reward

**所有90个episodes**: Reward = 0.600 (无变化)

**分析**:
- 0.600可能是**初始reward + 少量探索reward**
- 系统从未完成有意义的任务进展
- Subgoal rewards可能从未触发

**对比Exp#11**:
- 成功episodes: 1.55 avg reward
- 失败episodes: 0.62 avg reward (略高于0.600)

---

## 可疑代码变更

### 变更1: ActionFormatter修复 (Bug #9-12)

**修复前** (Exp#11):
```python
# 可能使用了错误的方法名，但系统仍然工作
```

**修复后** (Exp#12/15):
```python
formatted_action = action_formatter.format_action(
    abstract_action=action,
    subgoal=current_subgoal,
    current_obs=str(obs),
    context={...}
)
```

**疑问**:
- 新的format_action调用是否改变了action的格式？
- 是否导致WebShop环境接收到无效actions？

---

### 变更2: Claude Sonnet 4.5升级

**Exp#11**: claude-3-7-sonnet-20250219
**Exp#12/15**: claude-sonnet-4-5-20250929

**疑问**:
- Sonnet 4.5的LLM规划质量是否下降？
- 但Config A1 vs A2无差异，说明不是LLM问题

---

### 变更3: 可能的其他隐藏变更

需要检查：
1. Exp#12/15的代码是否与Exp#11 Config A完全一致？
2. 是否有配置文件的变更？
3. 环境变量或依赖版本是否不同？

---

## 假设与验证计划

### 假设1: Loop Detection逃逸策略失效 ⭐ **最可能**

**证据**:
- 'checkout' loop重复了11次
- 每次都执行'back'，但系统立即再次尝试'checkout'

**验证方法**:
```python
# 检查Exp#11 vs Exp#12的Loop Detection实现是否不同
# 特别是逃逸策略的差异
```

**建议修复**:
```python
# 添加二级逃逸：如果'back'也形成循环
if len(action_history) >= 10:
    last_10 = action_history[-10:]
    if last_10.count('back') >= 3:  # 'back'也重复了
        # 元逃逸：强制random action
        action = random.choice(['search[random]', 'click[random]'])
```

---

### 假设2: ActionFormatter破坏了action格式 ⭐ **可能**

**证据**:
- 所有actions都导致相同的结果 (0.600 reward)
- RL完全未使用

**验证方法**:
```python
# 对比Exp#11 vs Exp#12中format_action的输出
# 检查WebShop是否接受新格式的actions
```

**建议修复**:
- 回滚ActionFormatter修复
- 或者确保新格式与WebShop环境兼容

---

### 假设3: RL Policy调用路径被破坏 🟡 **较小可能**

**证据**:
- RL usage从32.7% → 0%

**验证方法**:
```python
# 在Exp#12代码中添加debug日志：
print(f"RL confidence: {rl_confidence}")
print(f"Using RL: {rl_confidence > 0.6}")
```

---

### 假设4: Subgoal Rewards未触发 🟡 **待验证**

**证据**:
- 固定的0.600 reward
- Exp#11成功episodes中81.4%奖励来自subgoal rewards

**验证方法**:
```python
# 检查calculate_subgoal_reward()是否被调用
# 检查返回值是否非零
```

---

## 对比：Exp#11 vs Exp#12 Config A

| 维度 | Exp#11 Config A | Exp#12 Config A | 差异 |
|------|----------------|----------------|------|
| **代码** | 原始版本 | ActionFormatter修复后 | Bug #9-12修复 |
| **LLM Model** | claude-3-7-sonnet | claude-sonnet-4-5 | 模型升级 |
| **Success** | 48% (24/50) | 0% (0/40) | -100% |
| **Reward** | 1.400 | 0.600 | -57% |
| **Steps** | 48.1 | 100.0 | +108% |
| **RL Usage** | 32.7% | 0.0% | -100% |
| **Loops/Ep** | ~2-3 | 16 | +533% |

---

## 紧急行动计划

### Phase 1: 问题定位 (30分钟)

1. **对比代码差异**
   ```bash
   diff experiments/experiment_10_ablation_study.py experiments/experiment_12_fewshot_validation.py
   ```

2. **检查实际action输出**
   ```python
   # 在Exp#12日志中搜索：
   grep "Formatted action:" logs/exp12_*.log | head -20
   ```

3. **验证RL调用**
   ```python
   # 检查是否有RL confidence输出
   grep "RL confidence" logs/exp12_*.log
   ```

---

### Phase 2: 快速修复测试 (1小时)

**Test 1: 使用Exp#11的完整Config A代码**
- 目的: 排除代码变更的影响
- 预期: 如果成功，说明是代码问题；如果失败，说明是环境/模型问题

**Test 2: 使用claude-3-7-sonnet**
- 目的: 排除模型升级的影响
- 修改: config.yaml中LLM model回滚
- 预期: 如果成功，说明Sonnet 4.5有问题

**Test 3: 禁用Loop Detection**
- 目的: 验证假设1
- 修改: 注释掉Loop Detection代码
- 预期: 如果成功率改善，说明是Loop Detection逃逸问题

---

### Phase 3: 根本修复 (待定位后)

基于Phase 1-2的结果，实施相应的修复方案。

---

## 学术影响评估

### 对论文的影响

**原计划**:
- Exp#12: 量化Few-shot learning贡献
- Exp#15: 验证Config A性能稳定性

**当前状态**:
- ✅ 意外发现：Few-shot有无**完全无差异** (都是0%)
  - 这本身是一个有趣的负面结果
- ❌ 无法验证Config A的稳定性（因为全部失败）
- ❌ 无法生成论文Table 2数据

**建议**:
1. 修复bug后重新运行
2. 或者在论文中讨论这个失败案例作为"implementation challenges"

---

## 总结

### 关键发现

1. **Loop-in-Loop问题** - Loop Detection的逃逸策略本身形成了循环
2. **RL完全失效** - 从32.7% usage → 0% usage
3. **固定failure模式** - 所有90个episodes完全一致的失败
4. **Few-shot无差异** - 意外发现：有无few-shot完全相同（都失败）

### 最可能的根本原因

**Hypothesis 1 (Loop Detection逃逸失效)** - 70%概率
**Hypothesis 2 (ActionFormatter破坏action格式)** - 20%概率
**Hypothesis 3 (Claude Sonnet 4.5质量问题)** - 10%概率

### 下一步

1. ✅ **立即**: 执行Phase 1问题定位
2. ⏳ **1小时内**: 执行Phase 2快速测试
3. ⏳ **待定位**: 实施根本修复
4. ⏳ **修复后**: 重新运行Exp#12和Exp#15

---

**报告生成时间**: 2025-12-27 10:08
**状态**: 🔴 CRITICAL - 需要紧急修复
**负责人**: 待分配

**关键教训**: 即使所有测试通过，实际运行中仍可能出现严重问题。需要在修复bug后进行**端到端验证**，而不只是单元测试。

# Bug解决方案日志

本文档记录项目开发过程中遇到的所有bug及其解决方案，便于后续参考和避免重复错误。

---

## Bug #13: Loop Detection机制导致循环套循环 (Loop-in-Loop)

**日期**: 2025-12-27
**发现场景**: Experiment #12和#15运行完成后发现90个episodes全部失败
**错误类型**: Logic Error / Infinite Loop
**严重性**: 🔴 CRITICAL

### 问题描述

Exp#12和Exp#15使用了与Exp#11不同的Loop Detection机制，导致：
- 90个episodes全部timeout (100 steps)
- 成功率从48% → 0%
- Reward固定为0.600
- RL完全未使用 (0%)
- 每个episode检测到16个loops

### 根本原因

**Exp#11 (工作正常)**:
```python
last_action = None
repeat_count = 0

if action == last_action:
    repeat_count += 1
    if repeat_count >= 5:
        action = escape_action()
        repeat_count = 0  # ✅ 只重置计数器
else:
    repeat_count = 0

last_action = action  # ✅ 持续跟踪
```

**Exp#12/15 (失败)**:
```python
action_history = []

if len(action_history) >= 5:
    if all_same(last_5):
        action = escape_action()
        action_history = []  # ❌ 清空整个历史！

action_history.append(action)
```

**循环模式**:
```
1. checkout重复5次 → 检测到loop
2. 执行'back'逃逸 → 清空action_history
3. History清空后，下次检测不到
4. 系统又建议'checkout' → 又检测到loop
5. 又执行'back' → 又清空history
6. 无限循环至100步timeout
```

### 证据

**日志示例** (Exp#12 Episode 1):
```
⚠️ LOOP DETECTED: 'click' repeated 5 times → back
⚠️ LOOP DETECTED: 'click' repeated 5 times → back
⚠️ LOOP DETECTED: 'add_to_cart' repeated 5 times → back
⚠️ LOOP DETECTED: 'checkout' repeated 5 times → back (×11次)

Result: FAIL | Reward: 0.60 | Steps: 100
```

**统计数据**:
- Exp#12: 40 episodes, 0% success, 0.600 avg reward, 100.0 avg steps
- Exp#15: 50 episodes, 0% success, 0.600 avg reward, 100.0 avg steps
- Loops per episode: 16 (vs Exp#11的2-3)

### 解决方案

**方案1: 使用Exp#11的Loop Detection代码** (推荐)
```python
# 初始化
last_action = None
repeat_count = 0
MAX_REPEATS = 5

# Loop detection
if action == last_action:
    repeat_count += 1
    if repeat_count >= MAX_REPEATS:
        print(f"⚠️ LOOP DETECTED: '{action}' repeated {repeat_count} times")

        # 逃逸策略
        if action == 'checkout':
            action = 'back'
        elif action == 'click':
            action = 'search'
        elif action == 'add_to_cart':
            action = 'back'
        else:
            action = 'back' if len(trajectory) % 2 == 0 else 'search'

        repeat_count = 0
else:
    repeat_count = 0

last_action = action
```

**方案2: 修复action_history机制** (不推荐)
```python
# 不清空history，只重置最后几个元素
if len(action_history) >= 5:
    if all_same(last_5):
        action = escape_action()
        # ✅ 不清空，或只保留escape action
        action_history = action_history[-1:]  # 保留最后一个
```

### 修复步骤

1. **备份原文件**
   ```bash
   cp experiment_12_fewshot_validation.py experiment_12_BROKEN.py
   ```

2. **替换Loop Detection代码**
   - 删除action_history相关代码
   - 添加last_action + repeat_count机制
   - 参考Exp#11 line 213-292

3. **快速验证** (3 episodes)
   ```bash
   python3 quick_test_loop_fix.py
   ```

4. **完整运行** (40 episodes)
   ```bash
   nohup python3 experiment_12_FIXED.py > logs/exp12_fixed.log 2>&1 &
   ```

### 预期修复效果

**修复前**:
- Success: 0%
- Reward: 0.600 (固定)
- Steps: 100.0 (全部timeout)
- Loops: 16 per episode

**修复后** (预期):
- Success: ~40-48% (接近Exp#11)
- Reward: ~1.0-1.4 (变化范围)
- Steps: 40-60 (变化范围)
- Loops: 2-5 per episode (正常)

### 影响范围

**需要修复的文件**:
1. ✅ `experiments/experiment_12_fewshot_validation.py`
2. ✅ `experiments/experiment_15_extended_config_a.py`

**参考文件** (正确实现):
- `experiments/experiment_11_subgoal_rewards.py` (Config A, line 213-292)

### 预防措施

1. **代码复用**: 从已验证的代码复制loop detection逻辑
2. **快速测试**: 新实验先运行3 episodes快速验证
3. **日志监控**: 检查loops per episode是否异常（>10）
4. **统计异常**: 检查是否所有episodes都相同（timeout at 100, reward=0.6）

### 学术价值

**负面结果的价值**:
1. 展示了implementation细节的重要性
2. Few-shot有无**完全无差异** (都失败) - 意外的负面结果
3. 可作为"implementation challenges"章节讨论

**修复后的价值**:
- 修复后可以正确量化Few-shot learning的贡献
- 验证系统稳定性

### 时间估算

- **快速诊断**: 10分钟 (运行3 episodes测试)
- **代码修复**: 30分钟
- **验证测试**: 10分钟 (3 episodes)
- **完整运行**: 40分钟 (40 episodes)
- **总计**: ~1.5小时

### 状态

- ❌ **未修复** - 待实施
- 📋 **修复计划**: `LOOP_DETECTION_FIX_PLAN.md`
- 📊 **失败分析**: `experiments/results/EXP12_15_FAILURE_ROOT_CAUSE_ANALYSIS.md`

---

## Bug #9: ActionFormatter方法名错误

**日期**: 2025-12-27
**发现场景**: Experiment #12运行时
**错误类型**: AttributeError

### 错误信息

```python
AttributeError: 'RealWebShopActionFormatter' object has no attribute 'format_action_for_webshop'
```

### 完整错误堆栈

```python
File "/hy-tmp/hierarchical_rl_sb3/experiments/experiment_12_fewshot_validation.py", line 244, in run_config
    formatted_action = action_formatter.format_action_for_webshop(action)
                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'RealWebShopActionFormatter' object has no attribute 'format_action_for_webshop'
```

### 根本原因

在`models/action_formatter.py`中，类`RealWebShopActionFormatter`的主要格式化方法实际命名为`format_action`，而不是`format_action_for_webshop`。

**错误代码**:
```python
formatted_action = action_formatter.format_action_for_webshop(action)
```

**正确方法名**:
```python
# models/action_formatter.py (Line 43)
def format_action(
    self,
    abstract_action: str,
    subgoal: Optional[Dict[str, Any]] = None,
    context: Optional[Dict[str, Any]] = None
) -> str:
```

### 解决方案

**修复方法**: 将所有调用`format_action_for_webshop`的地方改为`format_action`

**Shell命令修复**:
```bash
sed -i 's/format_action_for_webshop/format_action/g' experiments/experiment_12_fewshot_validation.py
```

**正确调用方式**:
```python
# 简单调用（只有action）
formatted_action = action_formatter.format_action(action)

# 完整调用（带subgoal和context）
formatted_action = action_formatter.format_action(
    abstract_action=action,
    subgoal=current_subgoal,
    context={
        'instruction': instruction,
        'observation': obs,
        'trajectory': trajectory[-3:]
    }
)
```

### 影响范围

**需要检查的文件**:
1. ✅ `experiments/experiment_12_fewshot_validation.py` - 已修复
2. ✅ `experiments/experiment_11_subgoal_rewards.py` - 已验证使用正确方法名
3. ✅ `experiments/experiment_10_ablation_study.py` - 已验证使用正确方法名

### 预防措施

1. **代码审查**: 在创建新实验脚本时，复制现有的正确代码作为模板
2. **单元测试**: 为`RealWebShopActionFormatter`添加单元测试
3. **IDE支持**: 使用IDE的自动补全功能，避免手写方法名

### 验证结果

修复后Experiment #12成功启动：
```
root       18067  181  0.0 3858640 224116 ?      Rl   00:18   0:03 python3 experiments/experiment_12_fewshot_validation.py
```

---

## Bug #8: Config B/D缺失Subgoal Rewards

**日期**: 2025-12-26
**发现场景**: Experiment #11 Config B/D运行结果分析
**错误类型**: 逻辑错误/功能缺失

### 问题描述

Config B和Config D在实验中缺少subgoal reward计算，导致：
1. SubgoalController无法正确推进（依赖`reward > 0.01`条件）
2. 84%的episodes提前终止在8步
3. 成功率为0%

### 根本原因

Config B/D的代码中没有调用`calculate_subgoal_reward()`函数，只使用了环境奖励：

**错误代码**:
```python
# Config B/D (错误)
obs, env_reward, done, truncated, info = self.env.step(formatted_action)
total_reward += env_reward  # 只用环境奖励，没有subgoal reward

subgoal_controller.update(
    observation=str(obs),
    reward=env_reward,  # ❌ 错误：只传入环境奖励
    done=done,
    action=formatted_action
)
```

### 解决方案

添加subgoal reward计算，与Config A保持一致：

**修复代码**:
```python
# Config B/D (修复后)
obs_before = str(obs)  # 保存动作执行前的观察

obs, env_reward, done, truncated, info = self.env.step(formatted_action)

# 计算subgoal-level reward
subgoal_reward = calculate_subgoal_reward(
    subgoal=current_subgoal,
    obs_before=obs_before,
    obs_after=str(obs),
    env_reward=env_reward,
    action=action
)

# Total reward = environment reward + subgoal reward
step_total_reward = env_reward + subgoal_reward
total_reward += step_total_reward

# ✅ 修复：使用total reward更新Controller
subgoal_controller.update(
    observation=str(obs),
    reward=step_total_reward,  # 使用total reward
    done=done,
    action=formatted_action
)
```

### 修复效果

**Config B (Pure LLM)**:
- 修复前: 0.153 reward, 84% at 8 steps
- 修复后: 0.206 reward (+34.6%), 72% at 8 steps
- 改善: 奖励提升，步数分布改善

**Config D (No Semantic)**:
- 修复前: 0.062 reward
- 修复后: 0.133 reward (+115%)
- 改善: 奖励翻倍

### 学术价值

这个bug的修复验证了：
1. **Subgoal rewards的双重作用**:
   - 为RL Policy提供学习信号
   - 为SubgoalController提供推进信号
2. **Subgoal rewards的必要性**: 缺失会导致系统功能异常

---

## Bug #7: Loop Detection未实现

**日期**: 2025-12-25
**发现场景**: Config A运行时发现agent陷入重复动作死循环
**问题**: 系统无法自动检测和逃离死循环

### 解决方案

实现Loop Detection Meta-Reasoning机制：

```python
action_history = []
loop_detected_count = 0

# 在每个step检查
if len(action_history) >= 5:
    last_5 = action_history[-5:]
    if len(set(last_5)) == 1:  # 同一动作重复5次
        print(f"⚠️ LOOP DETECTED: '{last_5[0]}' repeated 5 times")
        loop_detected_count += 1

        # 逃逸策略
        if last_5[0] != 'back':
            action = 'back'  # 回退
        else:
            action = 'search[random product]'  # 元逃逸

        action_history = []  # 清空历史
```

### 效果

**性能提升**: 4.6x (0.062 → 0.286)
**学术贡献**: 新颖的元推理机制

---

## Bug #6: Real WebShop环境搭建问题

**日期**: 2025-12-25
**问题**: WebShop环境无法正常加载

### 解决方案列表

1. **Java版本**: 需要Java 21
2. **spaCy模型**: `python -m spacy download en_core_web_sm`
3. **Lucene索引**: 确保搜索索引正确构建
4. **路径配置**: 正确设置`WEBSHOP_PATH`

详见: `docs/WEBSHOP_SETUP_GUIDE.md`

---

## Bug #5: Semantic Mapper被绕过

**日期**: 2025-12-26
**发现场景**: Config A代码审查
**问题**: Semantic Mapper未真正参与决策

### 问题代码

```python
# Config A (错误)
llm_action = current_subgoal.get('action_type', 'search')  # 直接用LLM

# Semantic Mapper只用于日志
semantic_action, semantic_confidence = semantic_mapper.map_subgoal_to_action(...)

if rl_confidence > 0.6:
    action = rl_action
else:
    action = llm_action  # ❌ 没有用semantic_action！
```

### 待修复

这是Experiment #13的重点修复内容，预期可带来48% → 60%的性能提升。

---

## Bug #4: RL Confidence阈值过低

**日期**: 2025-12-26
**发现场景**: Config A分析
**问题**: RL confidence > 0.6就使用，但confidence≠准确度

### 当前问题

```python
if rl_confidence > 0.6:  # 阈值太低
    action = rl_action
```

Confidence只代表"投票集中度"，不代表"预测准确度"。

### 建议修复

```python
if rl_confidence > 0.75:  # 提高到0.75或0.8
    action = rl_action
```

---

## Bug #3: Few-shot Examples未量化贡献

**日期**: 2025-12-26
**问题**: Few-shot learning功能存在但未单独验证

### 解决方案

**Experiment #12**: 对比有无Few-shot的性能差异
**状态**: 🟢 正在运行中 (进程18067)

---

## Bug #2: RL Policy冷启动期长

**日期**: 2025-12-26
**问题**: 前10 episodes的RL使用率接近0%

### 待解决方案

**Experiment #14**: 使用24个成功episodes做BC预训练
**预期**: 减少探索期，快速达到合理性能

---

## Bug #1: Action Formatter兼容性

**日期**: 2025-12-25
**问题**: 不同实验使用不同的action格式
**解决**: 统一使用`RealWebShopActionFormatter`

---

## 总结

### Bug修复统计

| Bug ID | 严重性 | 状态 | 影响 |
|--------|--------|------|------|
| #9 | 🟡 Medium | ✅ 已修复 | 阻止Exp#12运行 |
| #8 | 🔴 High | ✅ 已修复 | Config B/D功能异常 |
| #7 | 🔴 High | ✅ 已修复 | 4.6x性能提升 |
| #6 | 🔴 High | ✅ 已修复 | 环境无法运行 |
| #5 | 🟡 Medium | ⏳ 待修复 | 潜在性能提升 |
| #4 | 🟡 Medium | ⏳ 待修复 | RL决策质量 |
| #3 | 🟢 Low | 🟢 验证中 | Few-shot贡献 |
| #2 | 🟢 Low | ⏳ 待解决 | 学习效率 |
| #1 | ✅ 已解决 | ✅ 已解决 | 代码一致性 |

### 关键经验教训

1. **方法名检查**: 使用IDE自动补全，避免手写方法名
2. **功能完整性**: Config之间保持功能一致性
3. **早期验证**: 每个Config运行前先做快速测试
4. **文档维护**: 及时记录bug和解决方案
5. **代码复用**: 从已验证的代码复制，避免重新编写

---

**最后更新**: 2025-12-27 00:20

# Experiment #11 Design: Subgoal-Level Reward Mechanism

**目标**: 实现README Section 3.1的"子目标局部奖励"，让RL policy真正学习并发挥作用

**当前问题**: RL confidence始终<0.6，从不被使用，系统实际上是Pure LLM

**预期结果**: RL confidence > 0.7，Config A显著超越Config B (>0.40 vs 0.21)

---

## 📋 核心设计思路

### 问题根源分析

**现状**:
```python
# Episode结束时才有奖励
reward = 0  # 中间所有步骤
reward = 1.0  # 只有最后checkout成功

# RL看到的信号
trajectory = [
    {'reward': 0},  # search
    {'reward': 0},  # click
    {'reward': 0},  # add_to_cart
    {'reward': 1.0}  # checkout
]
```

**问题**: RL无法知道哪个子目标对成功有贡献

**解决方案 - 子目标级奖励**:
```python
# 每个子目标完成时给予局部奖励
trajectory = [
    {'env_reward': 0, 'subgoal_reward': 0.1, 'total': 0.1},  # search成功
    {'env_reward': 0, 'subgoal_reward': 0.2, 'total': 0.2},  # click成功
    {'env_reward': 0, 'subgoal_reward': 0.3, 'total': 0.3},  # add_to_cart成功
    {'env_reward': 1.0, 'subgoal_reward': 0, 'total': 1.0}   # checkout (用环境奖励)
]
```

---

## 🔧 详细实现方案

### 修改1: 子目标奖励计算器

**位置**: 新增helper function

**实现逻辑**:
```python
def calculate_subgoal_reward(
    subgoal: Dict[str, Any],
    obs_before: str,
    obs_after: str,
    env_reward: float,
    action: str
) -> float:
    """
    计算子目标完成的局部奖励

    Args:
        subgoal: 当前子目标 (包含action_type)
        obs_before: 执行前的观察
        obs_after: 执行后的观察
        env_reward: 环境给的奖励
        action: 实际执行的动作

    Returns:
        子目标奖励 (0-0.5)
    """
    subgoal_type = subgoal.get('action_type', '').lower()
    obs_before_lower = obs_before.lower()
    obs_after_lower = obs_after.lower()

    # 1. Search subgoal: 检测是否出现搜索结果
    if subgoal_type == 'search':
        # 成功标志: 出现"results", "item", "B0"(ASIN码)
        if any(keyword in obs_after_lower for keyword in ['results', 'item -', 'b0']):
            return 0.1  # 搜索成功
        return 0.0

    # 2. Click subgoal: 检测页面是否变化
    elif 'click' in subgoal_type:
        # 成功标志: 观察发生显著变化
        if obs_before != obs_after and len(obs_after) > 10:
            # 额外检查: 如果跳转到产品详情页(更高奖励)
            if 'description' in obs_after_lower or 'features' in obs_after_lower:
                return 0.25  # 成功进入产品详情页
            return 0.15  # 普通页面跳转
        return 0.0

    # 3. Add to cart subgoal: 检测购物车状态
    elif subgoal_type == 'add_to_cart':
        # 成功标志: 出现cart相关信息，或环境给予奖励
        if 'cart' in obs_after_lower or 'added' in obs_after_lower:
            return 0.3  # 加购物车成功
        # 备用检测: 环境奖励 > 0 (说明任务有进展)
        if env_reward > 0:
            return 0.2  # 可能成功但没明显信号
        return 0.0

    # 4. Checkout subgoal: 直接使用环境奖励
    elif subgoal_type == 'checkout':
        # 环境会给0.5-1.0的奖励
        return env_reward

    # 5. Back/navigation: 小额奖励(避免惩罚探索)
    elif subgoal_type == 'back':
        # Back通常是策略调整，给予小奖励
        if obs_before != obs_after:
            return 0.05
        return 0.0

    # 默认: 没有子目标奖励
    return 0.0
```

**设计考虑**:
1. **奖励幅度**: 0.1-0.3 (子目标) vs 0.5-1.0 (最终任务)，保持层次化
2. **检测方法**: 基于观察变化（简单但有效）
3. **容错性**: 即使检测不准，也不会给负奖励

### 修改2: Trajectory记录增强

**位置**: `run_config_a_full_system()` 主循环

**修改前**:
```python
trajectory.append({
    'subgoal': current_subgoal,
    'action': action,
    'reward': reward,  # 只有环境奖励
    'used_rl': used_rl,
    'state': obs
})
```

**修改后**:
```python
# 保存执行前的观察
obs_before = obs

# 执行动作
obs_after, env_reward, done, truncated, info = self.env.step(formatted_action)

# 计算子目标奖励
subgoal_reward = calculate_subgoal_reward(
    subgoal=current_subgoal,
    obs_before=str(obs_before),
    obs_after=str(obs_after),
    env_reward=env_reward,
    action=action
)

# 总奖励 = 环境奖励 + 子目标奖励
total_reward = env_reward + subgoal_reward
total_reward += total_reward

# 记录到trajectory
trajectory.append({
    'subgoal': current_subgoal,
    'action': action,
    'env_reward': env_reward,  # 环境奖励
    'subgoal_reward': subgoal_reward,  # 子目标奖励
    'total_reward': total_reward,  # 总奖励
    'used_rl': used_rl,
    'rl_confidence': rl_confidence,
    'state': obs_after
})

# 更新obs
obs = obs_after
```

**关键点**:
- 保存`obs_before`用于检测变化
- 分别记录`env_reward`和`subgoal_reward`
- RL training使用`total_reward`

### 修改3: RL Learning增强

**位置**: `models/embedding_rl_policy.py` 的 `learn_from_trajectory()` 方法

**当前问题**: 可能只使用最终episode reward，没有利用子目标奖励

**修改方案**:
```python
def learn_from_trajectory(self, trajectory: List[Dict], episode_reward: float):
    """Learn from a completed trajectory with subgoal-level rewards"""

    if not trajectory:
        return

    # 使用每一步的total_reward进行学习
    for step in trajectory:
        state = step.get('state', '')
        action = step.get('action', '')
        subgoal = step.get('subgoal', {})

        # 关键: 使用total_reward (包含子目标奖励)
        step_reward = step.get('total_reward', 0)

        # 更新Q值或policy (简化版)
        state_key = self._get_state_key(state, subgoal)
        action_key = action

        if state_key not in self.q_values:
            self.q_values[state_key] = {}
        if action_key not in self.q_values[state_key]:
            self.q_values[state_key][action_key] = 0.0

        # Q-learning update with subgoal reward
        old_q = self.q_values[state_key][action_key]
        learning_rate = 0.1
        new_q = old_q + learning_rate * (step_reward - old_q)
        self.q_values[state_key][action_key] = new_q

    # 记录episode-level统计
    self.episode_rewards.append(episode_reward)
    self.episode_count += 1
```

**改进点**:
- 每一步都用`total_reward`更新Q值
- 不只依赖episode结束时的reward

### 修改4: 增加训练Episode数量

**原因**: 20 episodes不够RL学习

**修改**:
```python
# 原来
def main():
    experiment = AblationExperiment(str(config_path))
    experiment.run_all_configs(episodes_per_config=20)  # 原来

# 修改后
def main():
    experiment = AblationExperiment(str(config_path))
    experiment.run_all_configs(episodes_per_config=50)  # 改为50
```

**时间估算**:
- 20 episodes × 4 configs = 80 episodes ≈ 30-40分钟
- 50 episodes × 4 configs = 200 episodes ≈ 1.5-2小时

**折中方案**: Config A & B用50 episodes，Config C & D用20 episodes

---

## 📊 预期效果分析

### Metric Predictions

| Metric | Current (Exp10) | Expected (Exp11) | Improvement |
|--------|-----------------|------------------|-------------|
| **Config A Avg Reward** | 0.286 | **0.40-0.50** | 1.4-1.7x |
| **RL Confidence** | <0.6 (never used) | **>0.7** | Actually used! |
| **RL Usage Rate** | 0% | **30-50%** | RL contributes |
| **Config A vs Config B** | 0.286 vs 0.21 (1.36x) | **0.45 vs 0.21 (2.1x)** | Clear hierarchy benefit |

### Learning Curve Expectation

```
Episode 1-10:  RL confidence ~0.3-0.4 (still learning)
Episode 11-20: RL confidence ~0.5-0.6 (starting to help)
Episode 21-30: RL confidence ~0.6-0.7 (being used occasionally)
Episode 31-40: RL confidence ~0.7-0.8 (reliably used)
Episode 41-50: RL confidence ~0.8+ (mature policy)
```

### Success Criteria

**实验成功标志**:
1. ✅ RL confidence > 0.7 in后期episodes
2. ✅ Config A明显超越Config B (gap > 50%)
3. ✅ Subgoal rewards明显非零(平均0.1-0.3 per step)
4. ✅ RL usage rate > 30%

**实验失败标志**:
1. ❌ RL confidence仍然 < 0.6
2. ❌ Config A ≈ Config B (RL没贡献)
3. ❌ Subgoal rewards大部分为0 (检测失败)

---

## 🚨 潜在风险与应对

### Risk 1: 子目标奖励检测不准确

**风险**: 基于字符串匹配的obs检测可能不可靠

**缓解策略**:
- 使用多个关键词匹配(提高召回率)
- 即使检测不准，也不会给负奖励(不会伤害学习)
- 可以记录检测统计，后续优化

### Risk 2: 奖励幅度设置不当

**风险**: 子目标奖励太大→overshadow环境奖励；太小→无效

**当前设置**: 子目标0.1-0.3, 环境0.5-1.0 (合理比例1:2)

**应对**: 如果效果不好，可调整为0.05-0.15 (更保守)

### Risk 3: 50 episodes可能还不够

**风险**: RL需要更多数据才能学习

**应对**:
- 先跑50 episodes看效果
- 如果趋势好但未收敛，可继续跑到100 episodes
- 可以用Config B的成功轨迹预训练RL(后续优化)

### Risk 4: Q-learning可能不够

**当前**: 简单的Q值更新

**限制**: 可能需要更复杂的RL算法(PPO, A3C)

**应对**: 先验证subgoal rewards有效性，算法可后续优化

---

## 📝 实现Checklist

### Phase 1: Core Implementation
- [ ] 实现`calculate_subgoal_reward()`函数
- [ ] 修改Config A主循环，保存obs_before
- [ ] 修改trajectory记录，添加subgoal_reward字段
- [ ] 修改`rl_policy.learn_from_trajectory()`使用total_reward
- [ ] 修改episode数量为50 (Config A & B)

### Phase 2: Testing & Validation
- [ ] 本地测试子目标奖励计算（用已有log模拟）
- [ ] 检查trajectory结构正确
- [ ] 确认RL learning逻辑无误

### Phase 3: Deployment
- [ ] 上传修改到服务器
- [ ] 启动Experiment #11
- [ ] 监控前5-10 episodes，检查：
  - Subgoal rewards是否非零
  - RL confidence是否逐渐上升
  - 无bug/crash

### Phase 4: Analysis
- [ ] 等待实验完成(~1.5-2小时)
- [ ] 提取结果并分析
- [ ] 对比Exp10 vs Exp11
- [ ] 撰写实验报告

---

## 🎯 预期实验报告结构

### Experiment #11 Results Report

**1. Subgoal Reward Statistics**:
- 平均subgoal reward per step: 0.15
- Search成功率: 85%
- Click成功率: 70%
- Add_to_cart成功率: 60%

**2. RL Learning Curve**:
- Episode 1-10: RL confidence 0.35
- Episode 11-20: RL confidence 0.55
- Episode 21-30: RL confidence 0.68
- Episode 31-40: RL confidence 0.75
- Episode 41-50: RL confidence 0.82

**3. Config Comparison**:
| Config | Exp10 (20 eps) | Exp11 (50 eps) | Improvement |
|--------|----------------|----------------|-------------|
| A (Full) | 0.286 | **0.45** | 1.57x |
| B (LLM) | 0.21 | 0.22 | 1.05x (slight) |

**4. Validation**:
- ✅ RL confidence > 0.7 achieved
- ✅ Config A >> Config B (2x gap)
- ✅ Subgoal rewards contributing
- ✅ **Hierarchical RL validated!**

---

## 🚀 如果成功，下一步是什么？

### Academic Contributions Established:
1. **Subgoal-level reward design** (validated README Section 3.1)
2. **Loop detection meta-reasoning** (4.6x improvement)
3. **LLM-RL co-evolution** (Config A > Config B)

### Next Research Directions:
1. **Generalize to ALFRED**: 验证在embodied AI的效果
2. **Advanced RL algorithms**: 替换Q-learning为PPO
3. **Adaptive subgoal generation**: LLM根据RL反馈调整subgoals
4. **Transfer learning**: 用WebShop学到的policy迁移到其他环境

---

**设计完成**: ✅
**准备实现**: ⏳ 等待确认后开始编码
**预计开发时间**: 1-1.5小时
**预计实验时间**: 1.5-2小时
**总时间**: 约3-4小时完成完整验证

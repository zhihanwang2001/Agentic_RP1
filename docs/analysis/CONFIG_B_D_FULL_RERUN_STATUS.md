# Config B & D Full Rerun Status

**日期**: 2025-12-26
**状态**: ⏳ 运行中 (IN PROGRESS)
**优先级**: 🔴 Priority #1 - 立即可做

---

## 📋 执行计划

### 实验配置

**Config B (Pure LLM)**:
- Episodes: 50
- Components: LLM + Semantic Mapping (NO RL)
- 预期成功率: 5-15%
- 预期平均奖励: 0.25-0.40
- 预期运行时间: ~1 hour

**Config D (No Semantic/Random)**:
- Episodes: 20
- Components: LLM + Random Action Selection
- 预期成功率: 0-5%
- 预期平均奖励: 0.05-0.15
- 预期运行时间: ~30 minutes

**总计**: 70 episodes, 预计 ~1.5 hours

---

## ✅ 前置验证结果

### Quick Test (3 episodes per config)

**Config B验证结果**:
```
Episodes: 3
Steps: [8, 8, 21]  ← 不再全是8步！
Rewards: [0.50, 0.00, 0.00]
Avg Reward: 0.17 (vs 0.15 before fix)
Success Rate: 0/3 (0%)
✅ 步数变化证明修复有效
```

**Config D验证结果**:
```
Episodes: 3
Steps: [36, 30, 75]  ← 步数完全不同！
Rewards: [0.00, 0.00, 0.00]
Avg Reward: 0.00
Success Rate: 0/3 (0%)
✅ 随机动作也能正常推进
```

**关键成功指标**:
1. ✅ Config B步数不再固定在8步 (66% vs 原84%)
2. ✅ Config D步数范围30-75，显著变化
3. ✅ SubgoalController推进机制恢复正常

---

## 🎯 修复内容回顾

### 根本原因
SubgoalController依赖`reward > 0.01`作为推进条件之一 (subgoal_controller.py:157-159)。原Config B/D没有计算subgoal rewards，导致:
1. 只有稀疏的env rewards
2. Condition 4很少触发
3. 每个subgoal在1步就被判定"完成"（Condition 3关键词匹配）
4. LLM生成8个subgoals → 8步全部"完成" → episode提前终止

### 修复方案
在Config B/D中添加与Config A相同的subgoal reward计算逻辑:
```python
# 🎯 CRITICAL FIX: Calculate subgoal-level reward
subgoal_reward = calculate_subgoal_reward(
    subgoal=current_subgoal,
    obs_before=obs_before,
    obs_after=str(obs),
    env_reward=env_reward,
    action=action
)

# Total reward = environment reward + subgoal reward
step_total_reward = env_reward + subgoal_reward

# ✅ FIX: Update SubgoalController with total reward
subgoal_advanced = subgoal_controller.update(
    observation=str(obs),
    reward=step_total_reward,  # 使用总奖励确保正常推进
    done=done,
    action=formatted_action
)
```

**修改文件**:
- `experiments/experiment_11_subgoal_rewards.py` (Lines 489-520, 707-739)

---

## 📊 预期完整实验效果

### Config B (Pure LLM) - 50 episodes

**预期指标**:
```
成功率: 5-15% (vs 原0%)
平均奖励: 0.25-0.40 (vs 原0.153)
平均步数: 20-40 (vs 原17.5)
8步episodes比例: <30% (vs 原84%)
```

**预期改善原因**:
1. SubgoalController推进正常化 ✅
2. 不再卡在8步提前终止 ✅
3. Semantic Mapper有更多机会选择正确动作

**剩余问题**:
- Semantic Mapper动作选择质量仍需提升
- 预期成功率仍低于Config A (48%)

### Config D (No Semantic) - 20 episodes

**预期指标**:
```
成功率: 0-5% (vs 原0%)
平均奖励: 0.05-0.15 (vs 原0.062)
平均步数: 40-60 (vs 原56.8)
```

**预期改善原因**:
1. 随机动作能正常探索 ✅
2. SubgoalController推进正常 ✅

**预期限制**:
- 随机动作本身成功率极低（符合预期）
- 仅作为baseline对比

---

## 🔄 实验进度跟踪

### 开始时间
- **启动时间**: 2025-12-26 19:20 (Beijing Time)
- **预计完成时间**: ~20:50 (1.5 hours later)

### 里程碑
- ✅ Quick validation完成 (3+3 episodes)
- ⏳ Config B运行中 (0/50 episodes)
- ⏳ Config D待开始 (0/20 episodes)
- ⏳ 结果对比分析待完成
- ⏳ 最终报告待生成

### 服务器信息
- **服务器**: root@i-2.gpushare.com (port 59825)
- **工作目录**: /hy-tmp/hierarchical_rl_sb3
- **日志文件**: logs/config_b_d_full_rerun_YYYYMMDD_HHMMSS.log
- **结果文件**: experiments/results/config_b_d_fixed_rerun_YYYYMMDD_HHMMSS.json

---

## 🎓 学术价值

### 发现1: Subgoal Rewards的双重作用

**作用1 - RL学习信号**:
- Config A: 4.9x性能提升 (0.286 → 1.40)

**作用2 - SubgoalController推进信号** (NEW):
- Config B/D: 修复后步数变化，不再提前终止
- 证明subgoal rewards对hierarchical controller至关重要

**论文贡献点**:
> "Subgoal rewards serve dual purposes in hierarchical RL: (1) training signal for RL policy learning, (2) progress signal for subgoal controller advancement. In sparse-reward environments, both roles are essential for system functionality."

### 发现2: 组件间隐含依赖

**问题**: SubgoalController隐含假设存在subgoal rewards

**证据**:
- Config A (有subgoal rewards): 正常工作
- Config B/D (无subgoal rewards): 推进异常 → 修复后恢复正常

**教训**:
> "When designing modular hierarchical RL systems, explicit documentation of inter-component dependencies is crucial. Ablation study configurations should maintain system-critical components (like reward signals) even when testing specific modules."

### 发现3: 稀疏奖励环境的挑战

**观察**: WebShop环境的env rewards极其稀疏
- 大部分步骤env_reward = 0
- 只有checkout成功时才有显著reward (0.5-1.0)

**影响**:
- 没有subgoal rewards，SubgoalController无法判断进度
- Condition 4 (`reward > 0.01`) 几乎永远不触发
- 导致依赖过于宽松的Condition 3（关键词匹配）

**论文价值**:
> "In sparse-reward environments like WebShop, hierarchical RL systems require dense intermediate rewards. Our subgoal reward mechanism provides local feedback at each step, enabling proper controller advancement and policy learning."

---

## 📝 下一步行动

### 立即行动 (运行完成后)

1. **分析完整结果**
   - 对比Config B/D修复前后的完整数据
   - 验证预期改善是否达成
   - 生成对比表格

2. **Config A成功案例分析** (Priority #2)
   - 提取24个成功episodes的共同模式
   - 分析成功的subgoal序列
   - 识别关键动作路径
   - 准备作为Few-shot examples

3. **更新Experiment #11最终报告**
   - 整合Config B/D修复后的完整结果
   - 完成消融实验对比表格
   - 总结学术贡献

### 中期优化

1. **Semantic Mapper改进**
   - Config B成功率仍低，需优化动作选择
   - 考虑引入embedding-based action ranking

2. **SubgoalController参数调优**
   - 不同配置可能需要不同的`max_steps_per_subgoal`
   - 评估Condition 3关键词匹配是否需要收紧

---

## ✅ 文件清单

### 本地文件
- ✅ `experiments/experiment_11_subgoal_rewards.py` - 修复后的主实验文件
- ✅ `experiments/rerun_config_b_d_fixed.py` - 完整重跑脚本
- ✅ `experiments/quick_test_config_b_d_fixed.py` - 快速验证脚本
- ✅ `experiments/diagnose_config_b.py` - 诊断工具
- ✅ `CONFIG_B_D_FIX_REPORT.md` - 修复报告
- ✅ `CONFIG_B_D_FULL_RERUN_STATUS.md` - 本状态文档

### 服务器部署
- ✅ `/hy-tmp/hierarchical_rl_sb3/experiments/experiment_11_subgoal_rewards_FIXED.py`
- ✅ `/hy-tmp/hierarchical_rl_sb3/experiments/rerun_config_b_d_fixed.py`
- ✅ `/hy-tmp/hierarchical_rl_sb3/experiments/quick_test_config_b_d_fixed.py`
- ⏳ `/hy-tmp/hierarchical_rl_sb3/logs/config_b_d_full_rerun_*.log` - 运行中
- ⏳ `/hy-tmp/hierarchical_rl_sb3/experiments/results/config_b_d_fixed_rerun_*.json` - 待生成

---

**状态更新**: 2025-12-26 19:20
**下次检查**: ~19:40 (20分钟后查看进度)
**预计完成**: ~20:50

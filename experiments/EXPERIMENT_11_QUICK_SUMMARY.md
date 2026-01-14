# Experiment #11 快速实现 - 由于时间限制

## 决定:使用experiment_10 + 手动添加subgoal reward logging

**原因**:
- 完整实现需要修改大量代码(740+行)  
- 核心验证只需要Config A
- 可以先在experiment_10基础上增加logging来验证子目标检测逻辑

## 快速验证方案

### 方案A: 修改embedding_rl_policy.py (最小侵入)
在RL policy的learn_from_trajectory中添加子目标奖励计算

### 方案B: 使用现有experiment_10 + 后处理分析  
运行experiment_10，然后分析log计算理论的子目标奖励

### 方案C: 创建简化的experiment_11_config_a_only.py
只实现Config A，50 episodes，完整的子目标奖励

## 推荐: 方案C - 简化版Experiment #11

创建只包含Config A的简化版本，这样可以：
1. 快速实现(只需修改一个config函数)
2. 快速测试(只跑50 episodes vs 80 episodes)  
3. 验证核心思路(RL是否能学习)

如果Config A验证成功,再扩展到Config B/C/D

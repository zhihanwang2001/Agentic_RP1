# Phase 2 实验设计方案

**日期**: 2025-12-27
**目标**: 证明方法的泛化性、稳定性、可靠性（为AAMAS 2026投稿准备）

---

## 总体目标

Phase 1已经证明了方法的有效性（88%成功率，RL critical，学习曲线清晰）。Phase 2的目标是回答审稿人会问的关键问题：

1. **泛化性**: 方法是否只在WebShop work？
2. **学习极限**: 88%是上限吗？能达到多高？
3. **稳定性**: 结果是否可重复？多个seed的variance如何？
4. **Few-shot机制**: Few-shot paradox是真实现象吗？如何利用？

---

## 实验清单

| 实验ID | 名称 | Episodes | 目的 | 论文价值 | 优先级 |
|--------|------|----------|------|----------|--------|
| **Exp#17** | ALFRED泛化测试 | 100 | 证明跨环境泛化 | ★★★★★ | P0 (最高) |
| **Exp#18** | 长期学习(101-200) | 100 | 找到学习饱和点 | ★★★★☆ | P0 (最高) |
| **Exp#19** | Multi-seed验证 | 150 (3x50) | 证明稳定性 | ★★★★☆ | P1 (高) |
| **Exp#20** | Few-shot阶段研究 | 150 (3x50) | 理解few-shot机制 | ★★★☆☆ | P1 (高) |

**总计**: 500 episodes，预计服务器时间: 4-5天

---

## 实验A: ALFRED环境泛化测试 (Exp#17)

### 实验目的
证明方法不限于WebShop，在完全不同的环境（具身AI任务）也能work。

### 环境对比
| 特性 | WebShop | ALFRED |
|------|---------|--------|
| 任务类型 | 电商购物 | 具身AI（家务机器人） |
| 动作空间 | 文本指令 (search, click) | 物理动作 (goto, pickup, put) |
| 状态空间 | 网页文本 | 3D场景描述 |
| 任务示例 | "买红色T恤" | "把杯子放到微波炉里加热" |
| 难度 | 中等 | 更高（多步骤，物理约束） |

### 配置
```yaml
experiment_17_alfred_generalization:
  environment: ALFRED
  episodes: 100
  config:
    llm_planner: true
    rl_policy: true
    semantic_mapping: true
    few_shot_examples: 3
    confidence_threshold: 0.6
    subgoal_rewards: true
  seed: 42
```

### 预期结果
- **成功率**: 30-50%（比WebShop低，因为任务更难）
- **学习曲线**: 应该能看到学习进展（早期低，后期高）
- **RL usage**: 从低到高逐步增加

### 分析指标
1. **成功率曲线**: Episodes 1-50 vs 51-100
2. **与WebShop对比**: 学习速度、饱和点、RL usage
3. **Subgoal质量**: LLM生成的subgoal在ALFRED中是否合理
4. **失败原因分析**: 物理约束 vs 推理错误 vs RL执行失败

### 论文使用
- Results Section 4.3: Cross-Environment Generalization
- Discussion: WebShop vs ALFRED差异分析
- Figure: 对比两个环境的学习曲线

---

## 实验B: 长期学习测试 (Exp#18)

### 实验目的
回答"88%是上限吗"，展示完整学习曲线（Episodes 1-200）。

### 配置
```yaml
experiment_18_long_term_learning:
  environment: WebShop
  episodes: 100  # Episodes 101-200
  config:
    # 完全延续Phase 1的Config A
    llm_planner: true
    rl_policy: true
    semantic_mapping: true
    few_shot_examples: 3
    confidence_threshold: 0.6
    subgoal_rewards: true
    # RL policy加载Phase 1学到的经验
    load_rl_experiences: true
    rl_experience_path: "experiments/results/exp11_config_a_baseline_20251227_*.json"
  seed: 42
```

### 关键问题
1. **饱和点**: 学习曲线会继续上升吗？
   - 如果Episodes 101-200达到95%+：说明还能继续学
   - 如果保持88%左右：说明已经饱和
2. **RL usage**: 会达到100%吗？
3. **样本效率**: 从50个到200个episode，收益递减吗？

### 预期结果
- **成功率**: 88% → 92-95%（预计小幅提升）
- **RL usage**: 68.9% → 85-95%（更confident）
- **Avg steps**: 可能减少（更efficient）

### 分析指标
1. **完整学习曲线**: Episodes 1-200的连续曲线
2. **Marginal improvement**: 每增加50 episodes的收益
3. **Convergence分析**: 是否接近渐近性能

### 论文使用
- Results Section 4.4: Long-term Learning Analysis
- Figure: 完整200-episode学习曲线
- Discussion: Sample efficiency vs traditional RL

---

## 实验C: Multi-seed可重复性验证 (Exp#19)

### 实验目的
证明结果稳定可重复，报告mean ± std，增强可信度。

### 配置
```yaml
experiment_19_multi_seed:
  environment: WebShop
  episodes: 50 per seed
  seeds: [42, 123, 456]  # 3个不同seed
  config:
    # 完全相同的Config A
    llm_planner: true
    rl_policy: true
    semantic_mapping: true
    few_shot_examples: 3
    confidence_threshold: 0.6
    subgoal_rewards: true
```

### 分析指标
1. **Success rate variance**:
   - Seed 42: XX.X%
   - Seed 123: XX.X%
   - Seed 456: XX.X%
   - **Mean ± Std**: XX.X ± X.X%

2. **RL usage variance**:
   - Mean ± Std

3. **Reward variance**:
   - Mean ± Std

### 预期结果
- **Success rate**: 45-50% (mean ≈ 48%, std < 5%)
- **如果variance小**: 说明方法稳定
- **如果variance大**: 需要分析原因（seed sensitivity）

### 论文使用
- Results Section: 所有表格报告mean ± std
- Discussion: Robustness analysis
- 增强审稿人对结果可靠性的信心

---

## 实验D: Few-shot Learning阶段研究 (Exp#20)

### 实验目的
深入理解Phase 1的surprising发现（Few-shot paradox），提出最优使用策略。

### Phase 1发现回顾
- **Early stage (1-50)**: WITHOUT few-shot = 80% vs WITH few-shot = 48%
- **Paradox**: Few-shot在早期反而有害！

### 实验设计

#### Group 1: 始终无Few-shot (Baseline)
```yaml
group_1_no_fewshot:
  episodes: 50
  few_shot_examples: 0  # 全程无few-shot
  purpose: 重现Phase 1 Config C结果
```

#### Group 2: 后期引入Few-shot
```yaml
group_2_late_fewshot:
  episodes: 50
  few_shot_schedule:
    episodes_1_25: 0  # 前25个episode无few-shot
    episodes_26_50: 3  # 后25个episode加few-shot
  purpose: 测试"先学习后引导"策略
```

#### Group 3: 动态Few-shot
```yaml
group_3_dynamic_fewshot:
  episodes: 50
  few_shot_schedule:
    episodes_1_10: 0   # 前10个无
    episodes_11_30: 3  # 中间20个有
    episodes_31_50: 0  # 后20个无
  purpose: 测试"bootstrap then independent"策略
```

### 关键假设
**Hypothesis**: Few-shot在RL exploration阶段（早期）引入noise，但在exploitation阶段（中期）有帮助。

### 预期结果
- **Group 1**: ~80% (重现Phase 1)
- **Group 2**: 75-85%（如果后期有帮助）
- **Group 3**: 70-80%（如果bootstrap有效）

### 分析维度
1. **Success rate by stage**
2. **RL usage by stage**
3. **Subgoal quality**: 有无few-shot时LLM生成的subgoal差异
4. **最优策略**: 什么时候引入few-shot最好？

### 论文使用
- Results Section 4.5: Few-shot Learning Mechanism
- Discussion: 解释paradox的原因
- Algorithm: 提出dynamic few-shot策略
- **这是一个interesting contribution**

---

## 实验执行计划

### 并行策略
服务器可以同时运行多个实验，最大化效率。

### Phase 2.1: 核心实验（立即启动）
```
并行启动:
1. Exp#17 - ALFRED (100 ep)  ← 最重要
2. Exp#18 - Long-term (100 ep)  ← 直接延续

预计时间: 2-3天
```

### Phase 2.2: 稳定性验证（核心实验完成后）
```
并行启动:
3. Exp#19 - Multi-seed (150 ep = 3x50)

预计时间: 1.5天
```

### Phase 2.3: 深入分析（最后）
```
并行启动:
4. Exp#20 - Few-shot stages (150 ep = 3x50)

预计时间: 1.5天
```

### 总时间: 4-5天

---

## 代码文件清单

需要创建/修改的实验脚本：

1. **experiments/experiment_17_alfred_generalization.py**
   - 使用ALFRED环境
   - 100 episodes
   - 完整metrics记录

2. **experiments/experiment_18_long_term_learning.py**
   - 延续Phase 1经验
   - Episodes 101-200
   - 加载之前的RL policy

3. **experiments/experiment_19_multi_seed.py**
   - 3个不同seed
   - 每个seed 50 episodes
   - Variance分析

4. **experiments/experiment_20_fewshot_stages.py**
   - 3个不同group
   - Dynamic few-shot schedule
   - 详细记录每个阶段的表现

---

## 数据收集要求

每个实验必须记录：

### 基础Metrics（所有实验）
```python
{
    "episode_id": int,
    "success": bool,
    "reward": float,
    "steps": int,
    "rl_usage": float,  # 百分比
    "subgoals": List[str],  # LLM生成的子目标
    "actions": List[str],  # 执行的动作
    "action_sources": List[str],  # "RL" or "Semantic Mapper"
}
```

### 额外Metrics（特定实验）

**Exp#17 (ALFRED)**:
```python
{
    "task_type": str,  # "pick_and_place", "heat_object", etc.
    "failure_reason": str,  # "物理约束" vs "推理错误"
    "object_interactions": int,  # 交互的物体数量
}
```

**Exp#18 (Long-term)**:
```python
{
    "rl_confidence_avg": float,  # 平均confidence
    "repeated_actions": int,  # 重复动作次数
}
```

**Exp#19 (Multi-seed)**:
```python
{
    "seed": int,
    "random_state": dict,  # 记录随机状态
}
```

**Exp#20 (Few-shot)**:
```python
{
    "few_shot_active": bool,  # 当前episode是否使用few-shot
    "few_shot_count": int,  # 使用的few-shot数量
}
```

---

## 预期成果

完成Phase 2后，我们将拥有：

### 论文素材
1. ✅ **WebShop完整实验**（Phase 1 + 2）
   - Ablation study (Phase 1)
   - Long-term learning (Phase 2)
   - Multi-seed validation (Phase 2)

2. ✅ **ALFRED泛化实验**（Phase 2）
   - 证明跨环境泛化能力

3. ✅ **Few-shot机制研究**（Phase 1 + 2）
   - Paradox发现（Phase 1）
   - 深入分析（Phase 2）
   - 最优策略（Phase 2）

### 论文结构
```
4. Experiments
   4.1 Environments: WebShop, ALFRED
   4.2 Phase 1 - Component Analysis (Ablation)
   4.3 Phase 2 - Generalization & Robustness
       4.3.1 Cross-Environment (ALFRED)
       4.3.2 Long-term Learning
       4.3.3 Multi-seed Validation
       4.3.4 Few-shot Mechanism
```

### 图表（新增）
- Fig 7: WebShop vs ALFRED学习曲线对比
- Fig 8: 完整200-episode学习曲线
- Fig 9: Multi-seed variance (box plot)
- Fig 10: Few-shot strategy对比

### 统计分析
- 所有结果报告 mean ± std
- 跨环境对比的统计显著性测试
- Few-shot策略的统计验证

---

## 风险与缓解

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| ALFRED环境bug | 中 | 高 | 先做quick test (10 episodes) |
| 长期学习没有提升 | 低 | 中 | 正常现象，说明已饱和 |
| Multi-seed variance大 | 中 | 中 | 分析原因，讨论在Discussion |
| Few-shot结果不符合预期 | 中 | 低 | 任何结果都有价值 |

---

## 成功标准

Phase 2被认为成功，如果：

1. ✅ **ALFRED实验完成**，成功率 > 30%
2. ✅ **长期学习曲线完整**，Episodes 1-200
3. ✅ **Multi-seed std < 10%**（如果>10%也ok，分析即可）
4. ✅ **Few-shot实验完成**，3 groups数据完整

---

## 下一步行动

### 立即执行：
1. ✅ 检查ALFRED环境是否ready
2. ✅ 创建Exp#17和Exp#18的代码
3. ✅ 并行启动两个核心实验
4. ⚪ 监控实验进度

### 后续执行：
5. ⚪ 等待核心实验完成（2-3天）
6. ⚪ 启动Multi-seed实验
7. ⚪ 启动Few-shot实验
8. ⚪ 分析所有结果，生成Phase 2报告

---

**文档创建时间**: 2025-12-27
**预计完成时间**: 2026-01-02 (5天后)
**状态**: Ready to Execute
**批准**: 用户确认（时间和金钱充裕，放手去做）


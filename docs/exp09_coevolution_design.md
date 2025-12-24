# Experiment #9: LLM+RL 协同进化机制设计

## 对齐目标

实现 README 5.1 节要求的**高低层协同训练**：
> "联合训练：高层规划器和低层执行器共享训练过程，在同一个环境中共同优化。通过共享奖励信号，确保两者协同进化。"

## 核心问题诊断

### Exp#7-8 结果分析
- **Exp#7 (纯LLM)**: 90% success - LLM zero-shot强但无学习机制
- **Exp#8 v1 (LLM+频率RL)**: 70% success - RL使用率低(8.5%)，无法有效协同
- **Exp#8 v2 (LLM+嵌入RL)**: 55% success - RL使用率高(35%)但语义相似≠行为相似

### 根本原因
**单向流动，缺少协同进化**：
```
当前实现：LLM → subgoal → RL (单向)
应该实现：LLM ⇄ RL (双向协同进化)
```

## 协同进化机制设计

### 1. 整体架构

```
┌─────────────────────────────────────────────────────┐
│              协同进化训练循环 (Co-Evolution)           │
└─────────────────────────────────────────────────────┘

Episode n:
  ┌──────────────┐
  │  LLM Planner │ (使用当前最优prompt策略)
  └──────┬───────┘
         │ 生成 subgoals
         ▼
  ┌──────────────┐
  │ RL Executor  │ (使用当前策略网络)
  └──────┬───────┘
         │ 执行结果 + 奖励
         ▼
  ┌──────────────────────────────┐
  │  Co-Evolution Optimizer      │
  │  1. 分析失败原因              │
  │  2. 更新LLM prompt策略        │
  │  3. 更新few-shot示例库        │
  │  4. 训练RL策略网络            │
  └──────┬───────────────────────┘
         │
         ▼
Episode n+1: 使用优化后的LLM+RL
```

### 2. 核心组件设计

#### 2.1 LLM Prompt自适应优化器 (AdaptivePromptOptimizer)

**目标**：根据执行反馈动态调整LLM规划策略

**策略库**（Prompt Variants）：
```python
PLANNING_STRATEGIES = {
    "conservative": {
        "style": "生成保守、稳健的子目标序列",
        "example": "先搜索 → 仔细比较 → 确认购买",
        "适用场景": "失败率高时"
    },
    "aggressive": {
        "style": "生成高效、直接的子目标序列",
        "example": "直接点击 → 快速决策",
        "适用场景": "成功率高且步数过多时"
    },
    "exploratory": {
        "style": "生成探索性子目标，增加信息收集",
        "example": "查看多个选项 → 比较 → 决策",
        "适用场景": "RL反馈不确定性高时"
    },
    "rl_guided": {
        "style": "优先生成RL策略擅长的子目标",
        "example": "基于RL policy的高置信度动作",
        "适用场景": "RL训练充分时"
    }
}
```

**优化逻辑**：
1. **成功案例分析**：提取成功episode的子目标模式
2. **失败案例分析**：识别导致失败的子目标特征
3. **策略切换**：根据最近N个episode的表现自适应切换策略
4. **In-context learning**：将成功模式作为few-shot示例注入prompt

#### 2.2 Few-Shot示例管理器 (FewShotExampleManager)

**目标**：维护高质量示例库，动态选择最相关示例

**示例库结构**：
```python
class Example:
    instruction: str          # 任务指令
    subgoals: List[str]      # 生成的子目标序列
    trajectory: List[Dict]   # 完整执行轨迹
    success: bool            # 是否成功
    reward: float            # 总奖励
    episode_id: int          # 所属episode
    strategy: str            # 使用的策略
    timestamp: datetime      # 时间戳
```

**选择策略**：
```python
def select_examples(self, current_instruction: str, k=3) -> List[Example]:
    """
    选择最相关的k个示例用于in-context learning

    优先级：
    1. 成功案例 > 失败案例
    2. 语义相似度高的指令
    3. 最近的示例（时间衰减）
    4. 覆盖不同策略的多样性
    """
    # 1. 计算语义相似度 (使用embedding)
    similarities = compute_similarities(current_instruction, self.examples)

    # 2. 加权评分
    scores = []
    for example in self.examples:
        score = (
            0.5 * similarities[example.id] +     # 语义相似度
            0.3 * (1.0 if example.success else 0.3) +  # 成功奖励
            0.1 * time_decay(example.timestamp) +  # 时间衰减
            0.1 * diversity_bonus(example.strategy)  # 策略多样性
        )
        scores.append((score, example))

    # 3. 返回top-k
    return sorted(scores, reverse=True)[:k]
```

#### 2.3 RL反馈分析器 (RLFeedbackAnalyzer)

**目标**：分析RL执行结果，为LLM提供优化方向

**分析维度**：
```python
class RLFeedback:
    # 子目标级别分析
    subgoal_success_rate: Dict[str, float]  # 每个子目标类型的成功率
    subgoal_avg_steps: Dict[str, float]     # 每个子目标平均执行步数

    # 动作级别分析
    rl_confidence: Dict[str, float]         # RL策略对每个子目标的置信度
    fallback_rate: Dict[str, float]         # 每个子目标的fallback比率

    # 失败模式分析
    failure_patterns: List[Dict]            # 常见失败模式
    """
    Example:
    {
        'pattern': '搜索 → 点击 → [失败]',
        'frequency': 5,
        'possible_cause': 'RL对"点击"子目标判断不准确'
    }
    """
```

**优化建议生成**：
```python
def generate_optimization_suggestions(self, feedback: RLFeedback) -> Dict:
    """
    基于RL反馈生成LLM优化建议
    """
    suggestions = {}

    # 1. 识别RL擅长的子目标类型
    confident_subgoals = [
        sg for sg, conf in feedback.rl_confidence.items()
        if conf > 0.7
    ]
    suggestions['prioritize'] = confident_subgoals

    # 2. 识别RL不擅长的子目标类型（需要更详细规划）
    weak_subgoals = [
        sg for sg, success in feedback.subgoal_success_rate.items()
        if success < 0.5
    ]
    suggestions['decompose_further'] = weak_subgoals

    # 3. 识别高频失败模式，建议避免
    suggestions['avoid_patterns'] = feedback.failure_patterns[:3]

    return suggestions
```

#### 2.4 协同优化器 (CoEvolutionOptimizer)

**核心训练循环**：
```python
class CoEvolutionOptimizer:
    def __init__(self):
        self.prompt_optimizer = AdaptivePromptOptimizer()
        self.example_manager = FewShotExampleManager()
        self.rl_analyzer = RLFeedbackAnalyzer()
        self.rl_policy = EmbeddingBasedRLPolicy()

    def training_step(self, episode_result: Dict):
        """
        单个episode后的协同优化步骤
        """
        # 1. 存储episode数据
        example = self.example_manager.add_example(episode_result)

        # 2. RL策略学习
        if episode_result['success']:
            self.rl_policy.learn_from_trajectory(
                episode_result['trajectory'],
                episode_result['reward']
            )

        # 3. 分析RL执行反馈
        rl_feedback = self.rl_analyzer.analyze(episode_result)

        # 4. 根据反馈优化LLM prompt策略
        if episode_result['episode'] % 5 == 0:  # 每5个episode优化一次
            optimization_suggestions = self.rl_analyzer.generate_optimization_suggestions(
                rl_feedback
            )
            self.prompt_optimizer.update_strategy(
                recent_performance=self.get_recent_performance(),
                rl_suggestions=optimization_suggestions
            )

        # 5. 更新few-shot示例库
        self.example_manager.update_rankings(rl_feedback)

    def generate_plan(self, instruction: str, state: str) -> List[str]:
        """
        使用当前最优策略生成计划
        """
        # 1. 选择few-shot示例
        examples = self.example_manager.select_examples(instruction, k=3)

        # 2. 获取当前最优prompt策略
        strategy = self.prompt_optimizer.get_current_strategy()

        # 3. 构建prompt
        prompt = self.build_prompt(instruction, state, examples, strategy)

        # 4. LLM生成子目标
        subgoals = self.llm.generate(prompt)

        return subgoals
```

### 3. 与Exp#7/8的对比

| 维度 | Exp#7 | Exp#8 | Exp#9 (协同进化) |
|-----|-------|-------|-----------------|
| LLM策略 | 固定zero-shot | 固定zero-shot | **自适应优化** |
| RL策略 | 无 | 静态学习 | **动态学习+反馈** |
| 信息流 | 单向 | 单向 | **双向协同** |
| 示例使用 | 无 | 无 | **动态few-shot** |
| 策略调整 | 无 | 无 | **每5轮优化** |
| README对齐 | 部分 | 部分 | **完全对齐5.1节** |

### 4. 预期效果

**理想情况下的训练曲线**：
```
Episodes 1-5:
  - LLM使用conservative策略 (安全探索)
  - RL逐步积累经验
  - Success Rate: 60-70%

Episodes 6-10:
  - LLM根据RL反馈调整为rl_guided策略
  - RL策略更精准，confidence提升
  - Success Rate: 75-85%

Episodes 11-20:
  - LLM+RL协同稳定，策略互补
  - Few-shot示例库成熟，提供高质量参考
  - Success Rate: 85-95% (超越Exp#7的90%)
```

**关键指标**：
- RL Usage Rate: 40-60% (平衡RL和LLM)
- RL Confidence: 逐步提升 (0.3 → 0.7)
- Replan Rate: 降低 (RL准确度提升)
- Strategy Switches: 2-3次 (自适应调整)

## 5. 实现计划

1. **models/adaptive_prompt_optimizer.py** - LLM prompt优化器
2. **models/fewshot_example_manager.py** - Few-shot示例管理
3. **models/rl_feedback_analyzer.py** - RL反馈分析
4. **models/coevolution_optimizer.py** - 协同优化器主控
5. **experiments/experiment_09_coevolution.py** - 主实验脚本

## 6. 创新点与研究价值

**vs Exp#8 embedding方案**：
- Exp#8：只优化RL内部实现（语义匹配），LLM不变
- Exp#9：**真正的LLM+RL双向协同进化**

**对齐README 5.1节**：
- ✅ 联合训练：LLM prompt策略和RL policy共同优化
- ✅ 共享奖励：RL执行结果直接影响LLM策略调整
- ✅ 协同进化：通过few-shot和strategy switching实现适应性学习

**研究价值**：
- 首次实现LLM+RL的in-context learning协同训练（无需微调）
- 证明prompt优化+few-shot learning可作为LLM"学习"机制
- 提供了无需大规模GPU资源的LLM+RL协同训练范式

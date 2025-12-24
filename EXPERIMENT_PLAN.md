# 实验执行计划与追踪 (Experiment Execution Plan & Tracking)

**创建时间**: 2025-12-24
**更新时间**: 2025-12-24 15:13

---

## ✅ 已完成实验 (Completed Experiments)

### Experiment #9: Co-Evolution Training (LLM+RL Bidirectional Optimization)

**状态**: ✅ 已完成 (20 episodes)

**3问验证**:
1. **验证README核心点**: Section 5.1 高低层联合训练与优化
2. **对应TODO任务**: Section 3.2 分层RL训练, Section 4.1 动态调整机制
3. **论文价值**: 证明了LLM和RL的双向优化机制有效性（20% → 80% success progression）

**关键结果**:
- Overall Success Rate: 60.0% (12/20)
- Average Reward: 1.11
- RL Usage Rate: 45.8%
- Learning Curve: 20% (eps 1-5) → 80% (eps 16-20)
- Best Strategy: RL_Guided (73.3% success, 1.70 reward)

**结果文件**:
- `/Users/harry./Desktop/AgenticRL2LLM/rp1_hierarchical_rl_llm_planning/experiments/results/exp09_20251224_145516_results.json` (1.0M)
- `/Users/harry./Desktop/AgenticRL2LLM/rp1_hierarchical_rl_llm_planning/logs/exp09_final_all_bugs_fixed_20251224_144604.log` (468K)

**修复的Bug**:
- Bug #12: LLMPlanner mock mode (config reading issue)
- Bug #13: SemanticMapper wrong embedding model (hardcoded OpenAI model)

---

## 🚀 进行中实验 (Running Experiments)

### Experiment #10: Ablation Study - Component Contribution Analysis

**状态**: 🏃 运行中 (Started 2025-12-24 15:13)

**3问验证**:

**Q1. 验证README的哪个核心点？**
- ✅ Section 2.2: "LLM作为高层规划器...RL执行器作为低层控制器" - 验证分层结构的必要性
- ✅ Section 6.1: "高低层解耦设计" - 证明各组件独立运作vs协同运作的性能差异
- ✅ Section 6.2: "利用大模型的推理能力" - 量化LLM reasoning的贡献度

**Q2. 对应TODO的哪些任务？**
```
[Section 5: 评估与测试]
- [ ] 5.1 WebShop任务成功率评估
- [ ] 5.3 子目标生成效果分析（对比baseline）
- [ ] 5.4 RL执行准确性评估

[Section 6: 实验设计]
- [ ] 6.2 消融实验（验证各模块作用）
- [ ] 6.3 对比实验（与baseline方法对比）
```

**Q3. 论文价值是什么？**
- **核心贡献验证**: 论文最关键的Table 1 - Ablation Study Results
- **组件贡献量化**: 精确测量LLM planning、RL execution、semantic mapping各自贡献
- **必要性论证**: 证明hierarchical架构不是over-engineering，而是必需的
- **同行评审说服力**: Ablation study是顶会必要实验，直接决定论文acceptance

**实验设计**:

| 配置 | 描述 | 组件 | Episodes |
|------|------|------|----------|
| **Config A** | Full System | LLM + RL + Semantic + Few-Shot + Adaptation | 20 |
| **Config B** | Pure LLM | LLM + Semantic Mapping (NO RL) | 20 |
| **Config C** | Pure RL | Fixed Simple Subgoals + RL Policy | 20 |
| **Config D** | No Semantic | LLM + Random Action Selection | 20 |
| **Total** | - | - | **80** |

**预期结果**:
- Full System: ~60% success (from Exp#9 baseline)
- Pure LLM: ~30-40% success (无low-level execution优化)
- Pure RL: ~20-30% success (无high-level reasoning)
- No Semantic: ~10% success (随机选择)

**分析指标**:
- RL Contribution = Full System - Pure LLM
- LLM Reasoning Contribution = Full System - Pure RL
- Semantic Mapping Contribution = Pure LLM - Random

**日志文件**: `/hy-tmp/hierarchical_rl_sb3/logs/exp10_ablation_*.log`

**监控任务**: Background Bash 0d90b2 (60s后自动检查)

---

## 📋 计划中实验 (Planned Experiments)

### 优先级1: Experiment #11 - Scalability Test (100 Episodes Long-term Training)

**3问验证**:

**Q1. 验证README的哪个核心点？**
- ✅ Section 5.1: "高低层的联合训练与优化" - 验证长期训练是否持续改进
- ✅ Section 5.2: "奖励塑造与反馈机制" - 观察reward shaping在长期的有效性

**Q2. 对应TODO的哪些任务？**
```
[Section 3: 低层RL执行器]
- [ ] 3.2 分层RL训练（使用PPO/SAC + HER）

[Section 5: 评估与测试]
- [ ] 5.2 训练收敛性分析
```

**Q3. 论文价值是什么？**
- **学习曲线图**: 论文Figure 2 - Training Progress over 100 Episodes
- **收敛性证明**: 证明方法不是偶然好，而是稳定收敛
- **Sample Efficiency**: 对比需要多少episodes达到plateau（vs baselines）

---

### 优先级2: Experiment #12 - Strategy Comparison

**3问验证**:

**Q1. 验证README的哪个核心点？**
- ✅ Section 2.1: "Chain-of-Thought提示进行多步推理" - 验证不同reasoning策略的效果
- ✅ Section 4.1: "LLM任务理解与分解" - 测试不同分解粒度的影响

**Q2. 对应TODO的哪些任务？**
```
[Section 2: 子目标生成（LLM Planner）]
- [ ] 2.2 CoT提示优化（Few-shot示例设计）

[Section 4: 推理与优化]
- [ ] 4.1 动态调整LLM生成的子目标
```

**Q3. 论文价值是什么？**
- **策略分析**: 论文Table 2 - Planning Strategy Comparison
- **最佳实践**: 为后续研究者提供strategy selection指导
- **适应性研究**: 不同task types适合哪种strategy

**实验设计**: 对比5种planning strategies各20 episodes
- Conservative
- Aggressive
- Exploratory
- RL-Guided
- Balanced

---

### 优先级3: Experiment #13 - Few-Shot Learning Effect

**3问验证**:

**Q1. 验证README的哪个核心点？**
- ✅ Section 6.3: "利用大模型的上下文学习能力" - 量化in-context learning的作用

**Q2. 对应TODO的哪些任务？**
```
[Section 2: 子目标生成（LLM Planner）]
- [ ] 2.2 CoT提示优化（Few-shot示例设计）
- [ ] 2.5 Few-shot示例管理
```

**Q3. 论文价值是什么？**
- **In-Context Learning Analysis**: 论文Figure 3 - Few-Shot Learning Curve
- **Cost-Benefit分析**: 更多examples带来多少提升 vs 增加的token cost
- **训练数据效率**: 证明无需fine-tuning，ICL即可达到良好效果

**实验设计**: 对比不同few-shot example数量
- 0-shot (无examples)
- 1-shot
- 3-shot (当前default)
- 5-shot

---

## 📊 实验执行时间线 (Timeline)

```
2025-12-24
├── 14:46 - Exp#9 启动 (Co-Evolution Training)
├── 14:55 - Exp#9 完成 (20 episodes, 60% success)
├── 15:00 - 结果下载与分析
├── 15:05 - README.md & TODO.md 对齐分析
├── 15:10 - Exp#10 脚本开发 (Ablation Study)
├── 15:13 - Exp#10 启动 (80 episodes预计)
└── [进行中] - Exp#10 运行中...

预计完成时间:
- Exp#10: ~2-3小时 (80 episodes with LLM calls)
- Exp#11: ~5-8小时 (100 episodes long-term)
- Exp#12: ~2-3小时 (100 episodes across 5 strategies)
- Exp#13: ~2小时 (80 episodes across 4 configs)
```

---

## 🎯 论文核心贡献映射 (Paper Contribution Mapping)

### 已验证贡献:
- ✅ **贡献1**: LLM-RL Co-Evolution 机制有效性 (Exp#9)
  - Evidence: 60% success rate, 20% → 80% learning curve
  - 对应论文: Section 5, Figure 1 (Architecture)

### 待验证贡献:
- ⏳ **贡献2**: 分层架构各组件必要性 (Exp#10 - 进行中)
  - Expected: Table 1 (Ablation Study Results)
  - Key Metrics: RL contribution, LLM reasoning contribution, semantic mapping contribution

- 🔜 **贡献3**: 长期训练收敛性与稳定性 (Exp#11)
  - Expected: Figure 2 (Training Curves over 100 Episodes)

- 🔜 **贡献4**: Planning策略自适应优化 (Exp#12)
  - Expected: Table 2 (Strategy Comparison)

- 🔜 **贡献5**: In-Context Learning效率 (Exp#13)
  - Expected: Figure 3 (Few-Shot Learning Effect)

---

## 📝 实验执行检查清单 (Execution Checklist)

### 每次新实验前检查 (Pre-Experiment Checklist):
- [ ] 回答3个关键问题
  - [ ] Q1: 验证README的哪个核心点？
  - [ ] Q2: 对应TODO的哪些任务？
  - [ ] Q3: 论文价值是什么？
- [ ] 确认实验设计合理性
- [ ] 检查依赖组件可用性
- [ ] 设置监控与日志
- [ ] 估算执行时间

### 实验执行中检查 (During Experiment):
- [ ] 定期检查日志（首次30s，后续每5-10分钟）
- [ ] 监控success rate是否符合预期
- [ ] 检查API调用是否正常（避免mock mode）
- [ ] 验证数据正确性

### 实验完成后检查 (Post-Experiment):
- [ ] 下载results JSON和log文件
- [ ] 验证episode数量正确
- [ ] 生成结果摘要
- [ ] 更新本文档
- [ ] 标记TODO任务完成状态
- [ ] 规划下一步实验

---

## 🔧 技术债务与待优化项 (Technical Debt)

### 已修复:
- ✅ Bug #12: LLMPlanner config reading issue (导致mock mode)
- ✅ Bug #13: SemanticMapper hardcoded embedding model (404 errors)

### 待优化:
- [ ] WebShopWrapper reward shaping优化 (当前reward可能过于稀疏)
- [ ] Embedding cache持久化 (避免重复API调用)
- [ ] Multi-GPU support for parallel experiments
- [ ] Automatic hyperparameter tuning

---

## 📖 参考文献 (References)

### 核心参考论文:
1. **Hierarchical RL**:
   - Kulkarni et al. "Hierarchical Deep Reinforcement Learning" (2016)

2. **LLM for Planning**:
   - Huang et al. "Language Models as Zero-Shot Planners" (2022)
   - Yao et al. "Tree of Thoughts: Deliberate Problem Solving with LLMs" (2023)

3. **WebShop Benchmark**:
   - Yao et al. "WebShop: Towards Scalable Real-World Web Interaction" (2022)

### 技术文档:
- Alibaba Cloud DashScope API: https://help.aliyun.com/zh/dashscope/
- Claude API: https://docs.anthropic.com/claude/reference
- OpenAI Embeddings: https://platform.openai.com/docs/guides/embeddings

---

**下一步行动**: 等待Exp#10完成，分析消融实验结果，验证组件贡献度

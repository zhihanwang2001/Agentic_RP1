# 批量实验执行计划
**创建时间**: 2025-12-25
**状态**: 🚀 执行中

## 实验时间估算

### 时间计算假设
- **每Episode平均时间**: 25-35秒 (包括LLM调用 + 环境交互 + RL训练)
- **LLM API延迟**: ~1-2秒/调用
- **WebShop交互**: ~0.5-1秒/step
- **RL训练开销**: ~2-3秒/update

### 实验列表与时间估算

| 优先级 | 实验 | Episodes | 预估时间 | 关键特性 |
|-------|------|----------|---------|---------|
| 🔴 P0 | **Exp#1** Baseline | 10 | **5-8分钟** | 规则基线 |
| 🔴 P0 | **Exp#2** Bugfix | 10 | **5-8分钟** | LLM+规则 |
| 🔴 P0 | **Exp#3** Semantic Mapping | 10 | **7-10分钟** | 语义映射 |
| 🟡 P1 | **Exp#4** Few-shot | 20 | **12-15分钟** | Few-shot优化 |
| 🟡 P1 | **Exp#7** Dynamic Replanning | 20 | **15-20分钟** | 动态重规划 |
| 🟡 P1 | **Exp#8** Hierarchical Training | 20 | **15-20分钟** | 完整HRL |
| 🟢 P2 | **Exp#5** RL Training | 200 | **90-120分钟** | RL执行器训练 |
| 🟢 P2 | **Exp#6** SB3 Imitation | 100 | **50-70分钟** | Stable-Baselines3 |
| 🟢 P2 | **Exp#9** Coevolution | 30 | **20-25分钟** | LLM+RL协同进化 |
| 🟢 P2 | **Exp#10** Ablation | 20×4 | **60-80分钟** | 消融研究 |

### 总时间估算

**快速验证 (P0实验)**:
- Exp#1-3 串行: **20-30分钟**
- Exp#1-3 并行: **10-15分钟** (推荐)

**核心实验 (P0+P1)**:
- 串行: **~90分钟**
- 并行 (3个同时): **~30-40分钟** (推荐)

**完整批量 (所有实验)**:
- 串行: **~5-6小时**
- 并行 (3-4个同时): **~2-3小时** (推荐)

## 执行策略

### 阶段1: 快速验证 (立即开始)
启动P0实验验证系统正常工作：
```bash
# 并行启动3个快速实验
Exp#1 + Exp#2 + Exp#3 同时运行
预计完成时间: 10-15分钟
```

### 阶段2: 核心实验 (验证后)
启动P1实验收集核心数据：
```bash
# 并行启动
Exp#4 + Exp#7 + Exp#8 同时运行
预计完成时间: 20-25分钟
```

### 阶段3: 长时训练 (最后)
启动P2大规模训练实验：
```bash
# 建议串行或小批量并行
Exp#5 (200 eps) 独立运行: 90-120分钟
Exp#6 + Exp#9 并行: 60-70分钟
Exp#10 独立运行: 60-80分钟
```

## 监控要点

### 成功指标
- ✅ No action loops (steps < 30 per episode)
- ✅ Success rate > 40% (baseline)
- ✅ LLM API正常响应
- ✅ 无Python错误

### 失败信号
- ❌ Action loops (repeated action 47+ times)
- ❌ Episodes timeout at 50 steps
- ❌ Total reward = 0.0
- ❌ LLM API errors
- ❌ ImportError / TypeError

## 预期结果

### 论文贡献数据
完成后将获得：
1. **10个实验的完整数据** (Exp#1-#10)
2. **Success rate对比**: Rule-based (40%) → LLM+Planning (60%) → HRL (70%+)
3. **消融研究**: 各组件贡献度分析
4. **训练曲线**: RL learning curves over 200+ episodes
5. **Action loop修复验证**: Before/After对比

### 时间线总结
- **最快路径** (仅P0): 10-15分钟
- **推荐路径** (P0+P1): 40-50分钟
- **完整数据** (所有实验): 2-3小时

---

**状态更新记录**:
- 2025-12-25 11:30 - 计划创建，准备启动

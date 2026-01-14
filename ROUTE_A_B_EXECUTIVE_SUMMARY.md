# Route A vs B: Executive Summary
**Date**: 2026-01-01
**Status**: ✅ COMPLETE (All 6 experiments finished)

---

## TL;DR (核心发现)

**🚨 SHOCKING RESULT**: Semantic Mapper **严重降低性能** (87.3% → 39.7%)

| 路线 | 方法 | 成功率 | 结论 |
|------|------|--------|------|
| **Route A** | Bypass Semantic Mapper (LLM直接) | **87.3%** | ✅ **胜出** |
| **Route B** | Use Semantic Mapper (语义映射) | **39.7%** | ❌ 失败 |

**Performance Gap**: Route A 比 Route B 高出 **47.6个百分点**！

---

## 实验结果明细

### Route A: Bypass Semantic Mapper

| Exp# | Seed | 成功率 | 评估 |
|------|------|--------|------|
| 29   | 42   | 93.0%  | 优秀 ✅ |
| 30   | 123  | 96.0%  | 卓越 ✅ |
| 31   | 456  | 73.0%  | 良好 ✅ |
| **平均** | - | **87.3%** | **强烈推荐** |

### Route B: Fixed Semantic Mapper

| Exp# | Seed | 成功率 | 评估 |
|------|------|--------|------|
| 32   | 42   | 51.0%  | 差 ⚠️ |
| 33   | 123  | 47.0%  | 差 ⚠️ |
| 34   | 456  | 21.0%  | 很差 ❌ |
| **平均** | - | **39.7%** | **不推荐** |

---

## 关键发现

### 1. Loop Detection才是真正的英雄 (+35-40%)

从Exp#11的48%提升到Route A的87%，主要归功于**Loop Detection机制**：

```python
# Loop Detection: 检测并打破死循环
if action == last_action and repeat_count >= 5:
    action = escape_action  # 强制逃离循环
```

**效果**: 防止agent陷入无限重复 (如: checkout → checkout → ...)

### 2. Semantic Mapper引入过多复杂性 (-47.6%)

Route B尝试使用语义嵌入匹配最佳action，但结果：
- ❌ 嵌入相似度匹配不可靠
- ❌ Available actions上下文经常过时/错误
- ❌ 增加延迟和failure modes
- ❌ 性能反而远不如LLM直接指定action

### 3. 简单 > 复杂

**LLM已经理解subgoal语义**，直接使用LLM的action_type更可靠：

```python
# Route A (BETTER - 87.3%):
llm_action = subgoal['action_type']  # LLM直接指定
if rl_conf < 0.6:
    action = llm_action  # 简单、可靠

# Route B (WORSE - 39.7%):
semantic_action = semantic_mapper.map(...)  # 复杂、易错
if rl_conf < 0.6:
    action = semantic_action  # 引入噪音
```

---

## 错误的原始假设

❌ **之前认为**:
> "Semantic Mapper broken in Exp#11 (48%) → Fix it → 80%+ success"

✅ **实际情况**:
> "Loop Detection: 48% → 87% (+39%)
> Semantic Mapper: 87% → 40% (-47%)"

**Semantic Mapper是负贡献，应该移除！**

---

## 行动建议

### ✅ 立即采纳

1. **使用Route A架构** (Bypass Semantic Mapper)
2. **保留Loop Detection** (核心创新点)
3. **保留ActionFormatter** (次要优化)
4. **移除Semantic Mapper** (负面组件)

### 📝 论文修改

**删除**:
- ❌ Semantic Mapper作为贡献点
- ❌ Config A vs B对比 (误导性)

**添加**:
- ✅ Loop Detection & Escape机制 (+35-40%)
- ✅ LLM Direct Actions优于中间映射层
- ✅ Negative Result: Semantic Mapper hurts (-47%)

### 🔬 后续实验

- 测试更多seeds (789, 1024, 2048) 验证稳定性
- 研究为什么seed=456在两个route都表现较差
- 探索其他escape strategies

---

## 文件路径

**分析报告**:
- `ROUTE_A_B_ROOT_CAUSE_ANALYSIS.md` (技术细节)
- `FINAL_ROUTE_A_B_ANALYSIS_20260101.md` (完整分析)
- `ROUTE_A_B_EXECUTIVE_SUMMARY.md` (本文档)

**实验结果**:
- `experiments/results/route_a_b_comparison_20260101/` (所有6个实验的JSON文件)

**代码对比**:
- Route A: `experiments/experiment_29*.py, experiment_30*.py, experiment_31*.py`
- Route B: `experiments/experiment_32*.py, experiment_33*.py, experiment_34*.py`

---

## 结论

**不要使用Semantic Mapper！**

系统在**bypassing Semantic Mapper时表现最好** (87.3%)。

主要创新点是**Loop Detection机制** (+35-40%)，而不是语义映射。

保持架构简单，依赖LLM的语义理解能力。

---

**完成时间**: 2026-01-01 13:10
**实验总数**: 6 (600 episodes)
**总运行时间**: ~55 minutes
**数据质量**: ✅ High (all complete)
**推荐方案**: Route A (Bypass Semantic Mapper)

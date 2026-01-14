# 数据同步报告 - 2026-01-02

## 执行摘要

✅ **状态**: 完成
📅 **日期**: 2026-01-02
🔄 **同步方式**: sshpass + scp从GPU服务器
📦 **数据量**: 从服务器下载95个JSON文件，同步54个新文件到本地

---

## 服务器信息

- **地址**: root@i-2.gpushare.com:59825
- **远程目录**: /hy-tmp/hierarchical_rl_sb3/experiments/results/
- **认证方式**: SSH密码认证

---

## 同步结果统计

### 总体数据量

| 类别 | 数量 |
|------|------|
| 服务器下载文件 | 95 个JSON文件 |
| 新增到本地 | 54 个实验结果 |
| 本地已有（跳过） | 11 个实验结果 |
| **本地总计** | **80 个实验结果** |

### 本地数据分布

| 目录 | 文件数 |
|------|--------|
| `experiments/results/` | 74 个 |
| `experiments/results/route_a_b_comparison_20260101/` | 6 个 |
| `server_downloads/2026_01_02_sync/` | 95 个（服务器镜像） |

---

## 实验数据清单

### 按实验编号统计（共31个实验编号）

| Exp# | 文件数 | 说明 |
|------|--------|------|
| 01 | 2 | 早期测试 |
| 02 | 2 | 早期测试 |
| 03 | 2 | 早期测试 |
| 04 | 2 | 早期测试 |
| 05 | 2 | 早期测试 |
| 06 | 3 | Demonstrations收集 |
| 07 | 3 | 早期测试 |
| 08 | 4 | 早期测试 |
| 09 | 7 | 多次调试运行 |
| **10** | **12** | **Ablation Study（重要）** |
| **11** | **1** | **Baseline (48% 成功率)** |
| 12 | 3 | Few-shot Validation |
| 13 | 1 | Config B Pure LLM |
| 14 | 1 | Config C No Few-shot |
| 15 | 3 | Extended Config A |
| 16 | 1 | Config D High Threshold |
| 18 | 1 | Long-term Learning |
| 19 | 3 | Multi-seed Validation |
| 20 | 7 | Few-shot Stages |
| 21 | 2 | Pure LLM Fixed |
| **24** | **1** | **Hierarchical LLM** |
| **25** | **2** | **No Controller (Pure LLM)** |
| **26** | **2** | **No Semantic Mapping** |
| **27** | **2** | **Full System seed123** |
| **28** | **2** | **Full System seed456** |
| **29** | **1** | **Route A: Exp#11 Replicate seed42 (93%)** ⭐ |
| 30 | 4 | Multiseed + Route A seed123 (96%) ⭐ |
| **31** | **1** | **Route A: Exp#11 Replicate seed456 (73%)** ⭐ |
| **32** | **1** | **Route B: Semantic Mapper seed42 (51%)** ❌ |
| **33** | **1** | **Route B: Semantic Mapper seed123 (47%)** ❌ |
| **34** | **1** | **Route B: Semantic Mapper seed456 (21%)** ❌ |

---

## 关键实验数据

### Baseline实验

| Exp# | 文件名 | Episodes | 说明 |
|------|--------|----------|------|
| 11 | exp11_subgoal_rewards_20251226_160136.json | 50 | 无Loop Detection, 48%成功率 |

### Route A实验 (Bypass Semantic Mapper) - ✅ 推荐

| Exp# | Seed | 文件名 | Episodes | 成功率 |
|------|------|--------|----------|--------|
| 29 | 42 | exp29_exp11_replicate_seed42_20260101_123147.json | 100 | **93%** |
| 30 | 123 | exp30_exp11_replicate_seed123_20260101_124238.json | 100 | **96%** |
| 31 | 456 | exp31_exp11_replicate_seed456_20260101_123623.json | 100 | **73%** |

**Route A平均**: **87.3%** (261/300 episodes)

### Route B实验 (Use Semantic Mapper) - ❌ 不推荐

| Exp# | Seed | 文件名 | Episodes | 成功率 |
|------|------|--------|----------|--------|
| 32 | 42 | exp32_semantic_mapper_fixed_seed42_20260101_130228.json | 100 | **51%** |
| 33 | 123 | exp33_semantic_mapper_fixed_seed123_20260101_125526.json | 100 | **47%** |
| 34 | 456 | exp34_semantic_mapper_fixed_seed456_20260101_125256.json | 100 | **21%** |

**Route B平均**: **39.7%** (119/300 episodes)

### 其他重要实验

| Exp# | 名称 | 文件数 | 用途 |
|------|------|--------|------|
| 10 | Ablation Study | 12 | 多配置对比测试 |
| 21 | Pure LLM Fixed | 2 | Pure LLM baseline |
| 24 | Hierarchical LLM | 1 | Hierarchical架构测试 |
| 25 | No Controller | 2 | 移除Subgoal Controller |
| 26 | No Semantic Mapping | 2 | 移除Semantic Mapper |
| 27 | Full System seed123 | 2 | 完整系统seed123 |
| 28 | Full System seed456 | 2 | 完整系统seed456 |
| 30 | Multiseed | 3 | 多seed验证 (服务器上的另一组实验) |

---

## 新增文件详情

### 从服务器新同步的54个文件

**早期测试实验** (Exp#01-09):
- exp01_20251225_192602_results.json
- exp02_20251226_090050_results.json
- exp03_20251226_090056_results.json
- exp04_20251226_090418_results.json
- exp06_20251223_231321_results.json (+ manual版本)
- exp06_20251226_091451_results.json
- exp07 系列: 3个文件
- exp08 系列: 4个文件
- exp09 系列: 6个新文件

**Ablation Study** (Exp#10):
- 12个不同配置的ablation study文件
- 时间跨度: 2025-12-24 至 2025-12-26

**Few-shot & Multi-seed** (Exp#12, #15, #18-20):
- exp12_fewshot_validation_20251227_104152.json
- exp15_extended_config_a_20260101_113422.json
- exp18_long_term_learning_20251227_184730.json
- exp19_multi_seed_validation: 3个文件
- exp20_fewshot_stages: 6个文件

**Pure LLM & Ablation** (Exp#21, #24-28, #30):
- exp21_BROKEN_20251229_145255.json
- exp25_no_subgoal_controller_20251231_123403.json
- exp26_no_semantic_mapping_20251231_231953.json
- exp27_full_system_seed123: 2个文件
- exp28_full_system_seed456: 2个文件
- exp30_multiseed (seed42, seed123, seed456): 3个文件

---

## 数据完整性检查

### ✅ 已有数据（完整）

| 实验组 | 状态 |
|--------|------|
| Route A (Exp#29-31) | ✅ 完整 (3个实验, 300 episodes) |
| Route B (Exp#32-34) | ✅ 完整 (3个实验, 300 episodes) |
| Baseline (Exp#11) | ✅ 完整 (1个实验, 50 episodes) |
| Exp#24-26 (Ablation) | ✅ 完整 |
| Exp#27-28 (Full System) | ✅ 完整 |

### ⚠️ 注意事项

1. **Exp#11 样本量不足**: 只有50 episodes，与Route A/B的100 episodes不对等
2. **Exp#30重复**: 本地有Route A的exp30，服务器也有另一组exp30 multiseed
3. **Checkpoint文件**: 服务器上有多个checkpoint文件（每25 episodes保存），未同步到主目录

---

## 下一步建议

基于当前数据状况，建议执行以下实验以使数据更solid：

### Phase 1: Baseline扩展（最优先）

**目的**: 将Exp#11扩展到100 episodes，与Route A/B对等

```
Exp#35: No Loop Detection, seed=42,  100 episodes
Exp#36: No Loop Detection, seed=123, 100 episodes
Exp#37: No Loop Detection, seed=456, 100 episodes
```

**预期**: 平均 ~48% (验证baseline稳定性)

### Phase 2: Loop Detection Ablation（高优先级）

**目的**: Isolate Loop Detection的单独贡献

```
Exp#38: Loop Detection ONLY (no ActionFormatter), seed=42,  100 episodes
Exp#39: Loop Detection ONLY (no ActionFormatter), seed=123, 100 episodes
Exp#40: Loop Detection ONLY (no ActionFormatter), seed=456, 100 episodes
```

**预期**: 平均 ~80% (证明Loop Detection贡献+30-35%)

### Phase 3: Extended Seed Validation（中优先级）

**目的**: 验证Route A结果的可重复性

```
Exp#41: Full Route A, seed=789,  100 episodes
Exp#42: Full Route A, seed=1024, 100 episodes
Exp#43: Full Route A, seed=2048, 100 episodes
```

**预期**: 平均 ~87% (验证87.3%不是lucky seeds)

---

## 文件存储位置

### 主实验结果
```
/Users/harry./Desktop/AgenticRL2LLM/rp1_hierarchical_rl_llm_planning/experiments/results/
├── exp01-exp28 (74个文件)
└── route_a_b_comparison_20260101/
    ├── exp29_exp11_replicate_seed42_20260101_123147.json
    ├── exp30_exp11_replicate_seed123_20260101_124238.json
    ├── exp31_exp11_replicate_seed456_20260101_123623.json
    ├── exp32_semantic_mapper_fixed_seed42_20260101_130228.json
    ├── exp33_semantic_mapper_fixed_seed123_20260101_125526.json
    └── exp34_semantic_mapper_fixed_seed456_20260101_125256.json
```

### 服务器备份
```
/Users/harry./Desktop/AgenticRL2LLM/rp1_hierarchical_rl_llm_planning/server_downloads/
├── 2026_01_02_sync/ (95个文件，服务器完整镜像)
└── experiments/results/ (9个旧备份)
```

---

## 数据使用示例

### 分析Route A vs B结果

```bash
python scripts/analyze_results_comprehensive.py \
  --exp_ids 29,30,31,32,33,34 \
  --output experiments/results/route_a_b_comparison_20260101/
```

### 统计显著性检验

```bash
python scripts/statistical_significance_analysis.py \
  --group1 experiments/results/exp11_subgoal_rewards_20251226_160136.json \
  --group2 experiments/results/route_a_b_comparison_20260101/exp29*.json,exp30*.json,exp31*.json
```

### 学习曲线分析

```bash
python scripts/learning_curve_analysis.py \
  --input experiments/results/exp10_ablation_study_*.json \
  --output visualizations/learning_curves/
```

---

## 总结

✅ **成功**:
- 从服务器同步95个实验文件
- 新增54个文件到本地主目录
- Route A vs B完整数据已备份
- 总计80个实验结果可用于分析

⚠️ **待改进**:
- Exp#11 baseline需要扩展到100 episodes
- 需要Loop Detection ablation实验
- 需要更多seeds验证（建议6 seeds total）

📊 **数据质量**:
- Route A vs B: 完整，600 episodes total
- Baseline: 不完整，仅50 episodes
- 其他实验: 完整，可用于补充分析

---

**生成时间**: 2026-01-02
**数据版本**: v2.0 (post server sync)
**下次同步**: 完成Phase 1-3实验后

# 并行实验执行计划
**日期**: 2025-12-30
**目的**: 在服务器上并行运行所有补充实验

---

## 1. 实验清单

### Phase 1: Critical Ablations (优先级最高)

| Exp ID | 实验名称 | Episodes | 预计时间 | 优先级 | 目的 |
|--------|---------|----------|---------|--------|------|
| **Exp#30** | Multi-seed (seed=42) | 100 | 3-4小时 | ⭐⭐⭐ | 提供error bars |
| **Exp#31** | Multi-seed (seed=123) | 100 | 3-4小时 | ⭐⭐⭐ | 验证reproducibility |
| **Exp#32** | Multi-seed (seed=456) | 100 | 3-4小时 | ⭐⭐⭐ | 计算mean±std |
| **Exp#25** | w/o Subgoal Controller | 100 | 3-4小时 | ⭐⭐ | Component ablation |
| **Exp#26** | w/o Semantic Mapping | 100 | 3-4小时 | ⭐⭐ | Component ablation |

**Total**: 500 episodes, ~15-20 GPU小时

### Phase 2: Algorithm Variants (次优先级)

| Exp ID | 实验名称 | Episodes | 预计时间 | 优先级 | 目的 |
|--------|---------|----------|---------|--------|------|
| **Exp#28** | A2C algorithm | 100 | 3-4小时 | ⭐ | 算法对比 |
| **Exp#29** | SAC algorithm | 100 | 3-4小时 | ⭐ | 算法对比 |

**Total**: 200 episodes, ~6-8 GPU小时

---

## 2. 并行执行策略

### 服务器资源

```bash
# 当前运行中的实验
PID 5041:  Exp#21 (Pure LLM) - 已运行12小时
PID 13156: Exp#24 (Hierarchical LLM) - 已运行1小时

# 可用GPU: 假设有足够资源并行运行5-7个实验
```

### 并行方案

**方案A: 最大并行度** (如果GPU充足)
```bash
# 同时运行所有7个实验
nohup python experiments/experiment_30_multiseed.py --seed 42 > exp30.log 2>&1 &
nohup python experiments/experiment_31_multiseed.py --seed 123 > exp31.log 2>&1 &
nohup python experiments/experiment_32_multiseed.py --seed 456 > exp32.log 2>&1 &
nohup python experiments/experiment_25_no_subgoal_controller.py > exp25.log 2>&1 &
nohup python experiments/experiment_26_no_semantic_mapping.py > exp26.log 2>&1 &
nohup python experiments/experiment_28_a2c_variant.py > exp28.log 2>&1 &
nohup python experiments/experiment_29_sac_variant.py > exp29.log 2>&1 &
```

**预计完成时间**: 3-4小时 (所有实验并行)

**方案B: 分批执行** (如果GPU有限)
```bash
# Batch 1: Multi-seed (最重要)
nohup python experiments/experiment_30_multiseed.py --seed 42 > exp30.log 2>&1 &
nohup python experiments/experiment_31_multiseed.py --seed 123 > exp31.log 2>&1 &
nohup python experiments/experiment_32_multiseed.py --seed 456 > exp32.log 2>&1 &

# 等待Batch 1完成后启动Batch 2
# Batch 2: Ablations
nohup python experiments/experiment_25_no_subgoal_controller.py > exp25.log 2>&1 &
nohup python experiments/experiment_26_no_semantic_mapping.py > exp26.log 2>&1 &

# Batch 3: Algorithm variants (可选)
nohup python experiments/experiment_28_a2c_variant.py > exp28.log 2>&1 &
nohup python experiments/experiment_29_sac_variant.py > exp29.log 2>&1 &
```

**预计完成时间**: 12-15小时 (分3批)

---

## 3. 实验脚本设计要点

### 3.1 统一的实验框架

所有实验脚本应包含：

```python
"""
Experiment #XX: [Name]

Purpose: [What this experiment tests]
Expected Result: [Success rate prediction]
Key Difference: [What's different from Full System]
"""

class ExperimentXX:
    def __init__(self, config_path: str, seed: int = 42):
        # Set random seed for reproducibility
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)

        # Load config and components
        # ...

    def run_experiment(self, num_episodes: int = 100):
        # Main experiment loop
        for episode in range(1, num_episodes + 1):
            # Episode execution
            # Progress logging every 10 episodes
            # Save results incrementally
            pass

    def _save_results(self):
        # Save to JSON with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'experiments/results/expXX_{timestamp}.json'
        # ...
```

### 3.2 进度监控

每个实验应：
1. 每10个episodes打印进度
2. 每10个episodes保存checkpoint
3. 使用tqdm或简单的进度条
4. 记录运行时间

```python
if episode % 10 == 0:
    print(f"[{datetime.now()}] Episode {episode}/{num_episodes}")
    print(f"  Recent success rate: {recent_success/10*100:.1f}%")
    print(f"  Avg reward: {avg_reward:.3f}")
    self._save_checkpoint(episode)
```

### 3.3 错误处理

```python
try:
    obs, reward, done, truncated, info = self.env.step(action)
except Exception as e:
    print(f"Error at episode {episode}, step {step}: {e}")
    # Log error and continue
    continue
```

---

## 4. 部署脚本设计

### deploy_parallel_experiments.sh

```bash
#!/bin/bash
# 并行实验部署脚本

echo "================================================"
echo "Parallel Experiments Deployment"
echo "Date: $(date)"
echo "================================================"

# 1. 打包所有新实验脚本
echo -e "\n[Step 1] Packaging experiment scripts..."
tar czf experiments_phase2.tar.gz \
    experiments/experiment_25*.py \
    experiments/experiment_26*.py \
    experiments/experiment_30*.py \
    experiments/experiment_31*.py \
    experiments/experiment_32*.py \
    models/*.py \
    env/*.py \
    config/config.yaml

echo "✓ Package created: experiments_phase2.tar.gz"

# 2. 上传到服务器
echo -e "\n[Step 2] Uploading to server..."
sshpass -p 'PASSWORD' scp -P 59825 \
    experiments_phase2.tar.gz \
    root@i-2.gpushare.com:/hy-tmp/hierarchical_rl_sb3/

echo "✓ Uploaded to server"

# 3. 在服务器上解压
echo -e "\n[Step 3] Extracting on server..."
sshpass -p 'PASSWORD' ssh -p 59825 root@i-2.gpushare.com << 'EOF'
cd /hy-tmp/hierarchical_rl_sb3
tar xzf experiments_phase2.tar.gz
echo "✓ Files extracted"
EOF

# 4. 启动实验
echo -e "\n[Step 4] Launching experiments..."
sshpass -p 'PASSWORD' ssh -p 59825 root@i-2.gpushare.com << 'EOF'
cd /hy-tmp/hierarchical_rl_sb3

# Batch 1: Multi-seed (最重要)
echo "Starting Multi-seed experiments..."
nohup python -u experiments/experiment_30_multiseed.py > exp30_seed42.log 2>&1 &
echo "  ✓ Exp#30 (seed=42) launched - PID: $!"

sleep 5

nohup python -u experiments/experiment_31_multiseed.py > exp31_seed123.log 2>&1 &
echo "  ✓ Exp#31 (seed=123) launched - PID: $!"

sleep 5

nohup python -u experiments/experiment_32_multiseed.py > exp32_seed456.log 2>&1 &
echo "  ✓ Exp#32 (seed=456) launched - PID: $!"

sleep 5

# Batch 2: Ablations
echo "Starting Ablation experiments..."
nohup python -u experiments/experiment_25_no_subgoal_controller.py > exp25.log 2>&1 &
echo "  ✓ Exp#25 (no controller) launched - PID: $!"

sleep 5

nohup python -u experiments/experiment_26_no_semantic_mapping.py > exp26.log 2>&1 &
echo "  ✓ Exp#26 (no mapping) launched - PID: $!"

echo ""
echo "All experiments launched!"
echo "Check status with: ps aux | grep 'experiment_[23]' | grep -v grep"
EOF

# 5. 显示运行状态
echo -e "\n[Step 5] Checking experiment status..."
sshpass -p 'PASSWORD' ssh -p 59825 root@i-2.gpushare.com << 'EOF'
echo "Currently running experiments:"
ps aux | grep 'python.*experiment_[23]' | grep -v grep | awk '{print $2, $11, $12}'
EOF

echo -e "\n================================================"
echo "Deployment complete!"
echo "Monitor progress with:"
echo "  ssh root@i-2.gpushare.com 'tail -f /hy-tmp/hierarchical_rl_sb3/exp*.log'"
echo "================================================"
```

---

## 5. 监控脚本

### monitor_experiments.sh

```bash
#!/bin/bash
# 实验监控脚本

echo "================================================"
echo "Experiments Status Monitor"
echo "================================================"

sshpass -p 'PASSWORD' ssh -p 59825 root@i-2.gpushare.com << 'EOF'
cd /hy-tmp/hierarchical_rl_sb3

echo -e "\n=== Running Experiments ==="
ps aux | grep 'python.*experiment' | grep -v grep | awk '{print $2, $9, $11, $12}'

echo -e "\n=== Latest Progress ==="
for log in exp30*.log exp31*.log exp32*.log exp25.log exp26.log; do
    if [ -f "$log" ]; then
        echo -e "\n[$log]"
        tail -5 "$log" | grep -E "Episode|Success|Reward"
    fi
done

echo -e "\n=== Result Files ==="
ls -lth experiments/results/exp{25,26,30,31,32}*.json 2>/dev/null | head -10

echo -e "\n=== Disk Usage ==="
du -sh /hy-tmp/hierarchical_rl_sb3
EOF
```

---

## 6. 预期结果

### Multi-seed Validation (Exp#30-32)

**Expected**:
```
Exp#30 (seed=42):  88.0% ± 3.0%
Exp#31 (seed=123): 86.0% ± 3.0%
Exp#32 (seed=456): 90.0% ± 3.0%
─────────────────────────────────
Mean ± Std:        88.0% ± 2.0%
```

**Impact**: 可以报告 "88.0 ± 2.0%" with 95% CI

### Component Ablations (Exp#25-26)

**Expected**:
```
Full System:              88.0%
w/o Subgoal Controller:   65.0% (-23pp)
w/o Semantic Mapping:     73.0% (-15pp)
```

**Impact**: 量化每个组件的贡献

---

## 7. 时间表

### Day 1 (今天)
- ✅ 实现所有实验脚本
- ✅ 创建部署脚本
- ⏳ 部署到服务器
- ⏳ 启动实验

### Day 2-3
- ⏳ 监控实验进度
- ⏳ 检查日志输出
- ⏳ 处理可能的错误

### Day 4
- ⏳ 下载所有结果
- ⏳ 运行统计分析
- ⏳ 更新LaTeX表格

### Day 5-7
- ⏳ 查找SOTA baselines
- ⏳ 创建comparison table
- ⏳ 开始论文写作

---

## 8. 风险控制

### 潜在问题

1. **GPU资源不足**
   - Solution: 分批运行，先multi-seed再ablations

2. **实验crash**
   - Solution: 每10 episodes保存checkpoint，可以resume

3. **WebShop环境问题**
   - Solution: 使用已验证的环境配置

4. **内存溢出**
   - Solution: 限制RL policy buffer size

### 应急方案

如果服务器资源有限：
1. 优先运行Exp#30-32 (multi-seed最重要)
2. Exp#25-26可以延后
3. Exp#28-29 (算法variants) 可以跳过或最后运行

---

## 9. 成功标准

### Minimum Viable Results

**Must Have** (论文必需):
- ✅ Exp#30-32: Multi-seed validation (mean ± std)
- ✅ Current data: Exp#11-16 已有数据

**Nice to Have** (加分项):
- ⭐ Exp#25-26: Component ablations
- ⭐ SOTA comparison table

### Paper-Ready Criteria

论文ready when:
1. ✅ Multi-seed validation complete
2. ✅ Statistical analysis updated
3. ✅ SOTA comparison added
4. ✅ All tables and figures generated

---

## 10. 下一步行动

### Immediate (今天)

1. **完成所有实验脚本编写**
   - Exp#25: w/o Subgoal Controller
   - Exp#26: w/o Semantic Mapping
   - Exp#30-32: Multi-seed Full System

2. **创建并测试部署脚本**
   - deploy_parallel_experiments.sh
   - monitor_experiments.sh

3. **部署到服务器**
   - 上传所有文件
   - 启动并行实验

### Tomorrow

4. **监控实验进度**
   - 每小时检查一次日志
   - 确保实验正常运行

5. **处理问题**
   - 如果crash，分析原因并重启

### This Week

6. **完成所有实验**
   - 下载结果文件
   - 运行统计分析
   - 更新报告

---

**Document Created**: 2025-12-30
**Status**: ⏳ Ready to implement scripts
**Timeline**: 4-7天完成所有实验
**Priority**: Multi-seed > Ablations > Algorithm variants

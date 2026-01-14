# 并行实验推进计划

**日期**: 2025-12-27
**目的**: 最大化实验效率，充分利用等待时间并行推进多个实验

---

## 🚀 当前正在运行的实验

### Experiment #12: Few-shot Learning Validation

**状态**: 🟢 **正在运行中**
**进程ID**: 18067
**日志**: `/hy-tmp/hierarchical_rl_sb3/logs/exp12_20251227_001828.log`
**预计完成时间**: ~40分钟 (00:58左右)

**配置**:
- Config A1: 有Few-shot examples (20 episodes)
- Config A2: 无Few-shot examples (20 episodes)
- Total: 40 episodes

**目标**: 量化Few-shot learning的贡献度

**监控命令**:
```bash
./monitor_exp12.sh
```

---

## 📝 已准备好可立即启动的实验

### Experiment #15: Extended Config A

**状态**: ✅ **脚本已创建，可立即启动**
**脚本位置**: `/hy-tmp/hierarchical_rl_sb3/experiments/experiment_15_extended_config_a.py`

**配置**:
- Config A Extended: Episodes 51-100 (50 episodes)
- 与Exp#11 Config A相同配置
- 目标: 验证性能稳定性和RL learning plateau

**预计运行时间**: ~1.5小时

**启动命令**:
```bash
cd /hy-tmp/hierarchical_rl_sb3
nohup python3 experiments/experiment_15_extended_config_a.py > logs/exp15_$(date +%Y%m%d_%H%M%S).log 2>&1 &
```

**优势**: 可以与Exp#12并行运行，互不干扰

---

## 🔧 需要准备的实验

### Experiment #13: Semantic Mapper Optimization

**状态**: ⏳ **需要代码修复**

**需要的工作**:

**Step 1: 修复Config A的决策逻辑** (30分钟)
```python
# 当前（错误）
if rl_confidence > 0.6:
    action = rl_action
else:
    action = llm_action  # 直接用LLM的action_type

# 修复后
if rl_confidence > 0.75:  # 提高阈值
    action = rl_action
else:
    # 正确使用Semantic Mapper
    action, _ = semantic_mapper.map_subgoal_to_action(
        subgoal=current_subgoal,
        current_page=_detect_page_type(obs),
        available_actions=_extract_available_actions(obs),
        context={'instruction': instruction, 'history': trajectory[-3:]}
    )
```

**Step 2: 优化Semantic Mapper** (1-2小时)
- 添加环境状态感知
- 改进embedding匹配逻辑
- 优化action候选生成

**Step 3: 创建3个Config进行对比** (30分钟)
- Config A_original: 当前Config A (Semantic被绕过)
- Config A_fixed: 修复后 (正确使用Semantic)
- Config A_optimized: 修复+优化

**预计总时间**:
- 准备: 2-3小时
- 运行: 1.5小时 (60 episodes)

---

### Experiment #14: RL Policy Pre-training

**状态**: ⏳ **需要实现BC预训练**

**需要的工作**:

**Step 1: 实现BC预训练模块** (1-2小时)
```python
class BehavioralCloningPretrainer:
    def __init__(self, rl_policy):
        self.rl_policy = rl_policy

    def pretrain_from_episodes(self, successful_episodes):
        # 从24个成功episodes中学习
        for episode in successful_episodes:
            for step in episode['trajectory']:
                self.rl_policy.add_experience(
                    state=step['state'],
                    subgoal=step['subgoal'],
                    action=step['action'],
                    reward=step['reward']
                )
```

**Step 2: 创建2个Config** (30分钟)
- Config A_scratch: 从零开始 (baseline)
- Config A_pretrained: BC预训练后

**预计总时间**:
- 准备: 2-3小时
- 运行: 1.5小时 (60 episodes)

---

## 📊 并行推进策略

### Phase 1: 立即执行（今晚）⚡

**已完成**:
- ✅ Experiment #12 正在运行中 (进程18067)

**可并行启动**:
- ✅ **Experiment #15** - 立即可启动！

**操作步骤**:
```bash
# 1. 启动Experiment #15
ssh -p 59825 root@i-2.gpushare.com "cd /hy-tmp/hierarchical_rl_sb3 && nohup python3 experiments/experiment_15_extended_config_a.py > logs/exp15_\$(date +%Y%m%d_%H%M%S).log 2>&1 &"

# 2. 确认两个实验都在运行
ps aux | grep 'experiment_'

# 3. 监控进度
tail -f logs/exp12_*.log  # Exp#12
tail -f logs/exp15_*.log  # Exp#15
```

**预期结果**:
- Exp#12: ~40分钟完成
- Exp#15: ~1.5小时完成
- 总时间: ~1.5小时 (而不是2小时10分钟)
- **节省时间: ~40分钟** ✅

---

### Phase 2: 明天准备（2-3小时代码工作）

**准备Experiment #13**:
1. 修复Semantic Mapper决策逻辑 (30分钟)
2. 优化Semantic Mapper实现 (1-2小时)
3. 创建3个Config对比脚本 (30分钟)

**准备Experiment #14**:
1. 实现BC预训练模块 (1-2小时)
2. 创建2个Config对比脚本 (30分钟)

**并行策略**:
- 可以先准备Exp#13，同时监控Exp#12和Exp#15
- Exp#12完成后分析结果
- Exp#15完成后可以立即启动Exp#13

---

### Phase 3: 明天执行（实验运行）

**顺序执行**:
1. Experiment #13 (1.5小时)
2. Experiment #14 (1.5小时)

**总运行时间**: 3小时

---

## 🎯 完整时间线规划

### 今晚 (2025-12-27 00:00 - 02:00)

| 时间 | Exp#12 | Exp#15 | 人工工作 |
|------|--------|--------|---------|
| 00:00 | 🟢 启动 | - | - |
| 00:20 | 🟢 运行中 | ✅ 启动 | 准备Exp#13代码 |
| 00:40 | ✅ 完成 | 🟢 运行中 | 分析Exp#12结果 |
| 01:00 | - | 🟢 运行中 | 继续Exp#13代码 |
| 01:30 | - | ✅ 完成 | 完成Exp#13准备 |

**今晚产出**:
- ✅ Exp#12结果和分析
- ✅ Exp#15结果和分析
- ✅ Exp#13代码准备完成

---

### 明天 (2025-12-27 09:00 - 15:00)

| 时间 | 实验运行 | 人工工作 |
|------|---------|---------|
| 09:00 | - | 最后检查Exp#13代码 |
| 09:30 | 🟢 Exp#13启动 | 准备Exp#14代码 |
| 11:00 | ✅ Exp#13完成 | 分析Exp#13结果 |
| 11:30 | 🟢 Exp#14启动 | 撰写论文/休息 |
| 13:00 | ✅ Exp#14完成 | 分析Exp#14结果 |
| 13:30-15:00 | - | 生成所有论文Table和图表 |

**明天产出**:
- ✅ Exp#13结果和分析
- ✅ Exp#14结果和分析
- ✅ 所有实验完成
- ✅ 论文Table 1-4完成

---

## 💡 并行优化技巧

### 1. 充分利用等待时间

**原则**: 实验运行时不要闲着，准备下一个实验

**实践**:
- Exp#12运行时 → 创建Exp#15脚本 ✅
- Exp#15运行时 → 准备Exp#13代码
- Exp#13运行时 → 准备Exp#14代码
- Exp#14运行时 → 撰写论文

**节省时间**: 原本需要2-3小时的准备工作，可以在实验运行期间完成

---

### 2. 监控脚本自动化

**监控Exp#12**:
```bash
./monitor_exp12.sh
```

**监控Exp#15** (待创建):
```bash
./monitor_exp15.sh
```

**多实验监控**:
```bash
watch -n 30 'ps aux | grep experiment_ && echo "---" && tail -5 logs/exp*.log'
```

---

### 3. 快速验证脚本

**在正式运行前，用3个episodes快速验证**:

```bash
# Quick test Exp#15
python3 experiments/test_exp15_quick.py  # 3 episodes, 5分钟
```

**优势**: 发现bug不会浪费1.5小时

---

## 📈 效率对比

### 串行执行（传统方式）

```
Exp#12 (40分钟) → Exp#15 (1.5小时) → Exp#13 (1.5小时) → Exp#14 (1.5小时)
总时间: 5小时10分钟
```

### 并行执行（优化方式）

```
今晚:
  Exp#12 (40分钟)
  ↓ 同时
  Exp#15 (1.5小时) + 准备Exp#13代码

  实际时间: 1.5小时

明天:
  Exp#13 (1.5小时) + 准备Exp#14代码
  → Exp#14 (1.5小时) + 撰写论文

  实际时间: 3小时

总时间: 4.5小时
```

**节省时间: ~40分钟** ⚡

---

## ✅ 行动清单

### 立即（现在）

- [x] Exp#12 正在运行
- [ ] **启动Exp#15** ← 下一步！
- [ ] 开始准备Exp#13代码

### 今晚完成前

- [ ] 分析Exp#12结果
- [ ] 分析Exp#15结果
- [ ] Exp#13代码准备完成

### 明天

- [ ] 运行Exp#13
- [ ] 运行Exp#14
- [ ] 所有实验完成
- [ ] 生成论文Tables

---

## 🎓 关键洞察

### 并行推进的优势

1. **时间效率**: 节省40分钟
2. **心理效率**: 减少等待焦虑
3. **工作流畅**: 避免中断
4. **错误发现**: 早期发现问题

### 风险与应对

**风险1**: 两个实验同时出错
**应对**: 快速验证测试

**风险2**: 服务器资源不足
**应对**: 监控CPU/内存使用

**风险3**: 代码准备不充分
**应对**: 使用模板，复制已验证代码

---

**总结**: 通过合理的并行策略，可以在4.5小时内完成所有4个实验，而不是5+ hours！

**下一步**: 立即启动Experiment #15 🚀

---

**最后更新**: 2025-12-27 00:25

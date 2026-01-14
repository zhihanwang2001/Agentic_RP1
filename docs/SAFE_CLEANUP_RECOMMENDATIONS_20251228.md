# 安全清理建议报告
**日期**: 2025-12-28
**状态**: ⚠️ **需要用户确认后执行**

---

## 执行摘要

经过详细的依赖关系检查，以下是可以安全删除的文件类型和不能删除的内容。

**关键原则**: 宁可保留，不可误删！

---

## ❌ 绝对不能删除的内容

### 1. ALFRED环境 (env/alfred*)
**状态**: ✅ **正在使用中**
- **原因**: 实验#17 (experiment_17_alfred_generalization.py) 正在服务器上运行
- **依赖**: Background Bash 1c0cff 正在执行此实验
- **论文价值**: ★★★★★ (AAMAS 2026的关键贡献 - 跨环境泛化)
- **文件**:
  - `env/alfred_env.py`
  - `env/alfred/` (目录)
  - `env/setup_alfred.sh`
  - `experiments/experiment_17_alfred_generalization.py`
  - `scripts/test_alfred.py`

**结论**: **绝对不能删除ALFRED相关内容！**

### 2. WebShop完整环境
**状态**: ✅ **核心依赖**
- `env/webshop_wrapper.py` - 被所有WebShop实验调用
- `server_downloads/env/webshop_complete/` (109MB) - 完整环境备份

### 3. 核心模型代码 (models/)
**状态**: ✅ **核心依赖**
- 12个核心Python模块
- 全部调用关系已验证完整

### 4. 实验#12-20
**状态**: ✅ **Phase 2实验，正在运行**
- 多个后台进程正在执行
- 这些是论文的核心实验

---

## ✅ 可以考虑删除的内容 (需用户确认)

### 选项1: 测试和调试脚本 (120KB)

**说明**: 这些是开发期间的临时测试脚本，**没有被任何正式实验导入**

**文件列表** (18个文件):
```
experiments/test_action_formatter.py (4.3K)
experiments/test_action_formatter_integration.py (6.1K)
experiments/test_claude_sonnet4.py (2.3K)
experiments/test_controller_integration.py (6.4K)
experiments/test_controller_simple.py (4.7K)
experiments/test_exp10_debug.py (4.4K)
experiments/test_fix_validation.py (6.5K)
experiments/test_keyword_debug.py (1.5K)
experiments/test_keyword_extraction.py (4.0K)
experiments/test_llm_api_recovery.py (2.6K)
experiments/test_llm_debug.py (2.2K)
experiments/test_real_webshop_with_formatter.py (8.3K)
experiments/test_subgoal_tracking.py (5.0K)
experiments/test_task_state_reset_fix.py (未列出)
experiments/test_webshop_action_validation.py (未列出)
experiments/test_webshop_end_to_end.py (未列出)
experiments/quick_test_config_b_d_fixed.py (3.1K)
experiments/quick_validation_exp10.py (1.0K)
```

**依赖检查结果**:
- ✅ **无导入依赖**: Grep检查显示没有其他Python文件导入这些test/quick脚本
- ⚠️ **有一个例外**: `quick_validation_exp10.py` 引用了 `experiment_10` (已完成的消融实验)

**建议操作**:
```bash
# 选项A: 归档到 experiments/archived_tests/ (推荐)
mkdir -p experiments/archived_tests
mv experiments/test_*.py experiments/quick_*.py experiments/archived_tests/

# 选项B: 完全删除 (激进，节省120KB)
rm experiments/test_*.py experiments/quick_*.py
```

**风险评估**: ⭐ **低风险**
- 这些脚本完成了历史使命(调试和验证)
- 正式实验不依赖它们
- 如果需要，可以从Git历史恢复

---

### 选项2: Python缓存文件 (196KB)

**说明**: `__pycache__` 目录是Python自动生成的字节码缓存

**文件列表**:
```
env/__pycache__/ (52K)
models/__pycache__/ (144K)
+ 其他12个目录
```

**建议操作**:
```bash
# 清理所有__pycache__目录
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null

# 或添加到.gitignore (如果还没有)
echo "__pycache__/" >> .gitignore
echo "*.pyc" >> .gitignore
```

**风险评估**: ⭐ **零风险**
- Python会在下次运行时自动重新生成
- 标准清理操作
- 可随时删除

---

### 选项3: 早期实验脚本 (实验#1-11) - ⚠️ 需要仔细确认

**说明**: Phase 1的实验脚本，如果Phase 2已经完成可能不再需要

**潜在候选文件**:
```
experiments/experiment_01_*.py
experiments/experiment_02_*.py
...
experiments/experiment_11_*.py
```

**⚠️ 警告**: 需要先确认:
1. 论文是否需要引用这些实验的结果？
2. 是否需要重现这些实验？
3. 服务器上是否还有结果备份？

**建议**: **暂不删除**，等论文撰写阶段再决定

---

## 🔍 依赖关系验证总结

### 核心调用链 (已验证完整✅)
```
experiments/experiment_*.py
    ↓
models/llm_planner.py (高层规划)
    ↓
models/subgoal_controller.py (子目标协调)
    ↓
models/embedding_rl_policy.py (低层执行)
    ↓
models/action_formatter.py (动作格式化)
    ↓
env/webshop_wrapper.py (WebShop接口)
    ↓
server_downloads/env/webshop_complete/ (完整环境)
```

**ALFRED分支** (实验#17):
```
experiments/experiment_17_alfred_generalization.py
    ↓
env/alfred_env.py
    ↓
env/alfred/ (数据目录)
```

所有依赖关系检查完毕，**无断链**。

---

## 📊 空间节省估算

| 清理选项 | 文件数 | 节省空间 | 风险等级 |
|---------|-------|---------|---------|
| **选项1**: test/quick脚本 | 18 | 120KB | ⭐ 低风险 |
| **选项2**: __pycache__ | 14目录 | 196KB | ⭐ 零风险 |
| **选项3**: 早期实验(1-11) | ~30 | ~1-2MB | ⚠️ 中风险(需确认) |
| **总计** | - | 316KB-2.3MB | - |

---

## ✅ 推荐执行方案 (分阶段)

### 阶段1: 零风险清理 (立即可执行)
```bash
# 清理Python缓存
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null

# 节省: 196KB
# 风险: 零
```

### 阶段2: 低风险清理 (建议执行)
```bash
# 归档测试脚本
mkdir -p experiments/archived_tests
mv experiments/test_*.py experiments/quick_*.py experiments/archived_tests/

# 节省: 120KB
# 风险: 低 (无依赖)
```

### 阶段3: 待确认清理 (需用户明确批准)
```bash
# 评估早期实验是否需要
# 与用户讨论后决定

# 潜在节省: 1-2MB
# 风险: 中 (需确认论文不需要)
```

---

## ❗ 重要提醒

### 删除前必须确认的问题:
1. ✅ **ALFRED内容绝对不能删** - 实验#17正在运行，论文关键贡献
2. ✅ **核心模型代码不能动** - 调用关系已验证完整
3. ✅ **WebShop环境不能动** - 所有实验的基础
4. ⚠️ **早期实验需确认** - 论文可能需要引用结果

### 推荐的安全流程:
1. 先备份整个项目: `tar czf backup_$(date +%Y%m%d).tar.gz rp1_hierarchical_rl_llm_planning/`
2. 执行阶段1(零风险清理)
3. 执行阶段2(低风险清理)
4. 运行一次完整测试验证系统仍正常
5. 如果一切正常，考虑阶段3

---

## 📝 已完成的清理记录

根据之前的清理报告 (`CLEANUP_COMPLETE_REPORT_20251228.md`):
- ✅ 已删除 `server_sync/` (19MB)
- ✅ 已删除 `server_results_analysis/` (2.2MB)
- ✅ 已删除 6个根目录临时文件
- ✅ 已归档 8个MD文档

总节省: 21MB

---

## 🎯 总结

**最安全的方案**: 仅执行阶段1和阶段2，总节省316KB，零到低风险

**激进方案**: 执行全部三阶段，总节省2.3MB，需要仔细确认

**我的建议**:
1. 立即执行阶段1 (清理__pycache__)
2. 执行阶段2 (归档test脚本到archived_tests/)
3. **不要删除ALFRED任何内容**
4. **不要删除早期实验**，等论文撰写时再决定

---

**报告生成时间**: 2025-12-28 19:00
**依赖检查**: 完成 ✅
**调用关系验证**: 完成 ✅
**ALFRED状态**: 正在使用中 ⚠️

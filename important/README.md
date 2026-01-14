# Important Documentation / 重要文档

本文件夹包含项目的核心技术文档和修复记录。

---

## 文档列表 (Document List)

### 1. WEBSHOP_INTEGRATION_GUIDE.md
**WebShop 真实环境集成指南**

**内容概览**:
- ✅ **关键Bug修复记录** (3个critical bugs)
  - Bug #1: 动作格式缺少click[]包装器 (Missing click[] wrapper)
  - Bug #2: 搜索查询过于冗长 (Overly verbose search queries)
  - Bug #3: 误解WebShop奖励机制 (Misunderstood reward mechanism)

- ✅ **如何使用Real WebShop环境**
  - 前置条件与安装
  - 配置切换 (Mock vs Real)
  - 使用示例代码
  - 测试脚本说明

- ✅ **RL与WebShop的对应关系**
  - 动作空间映射 (Action Space Mapping)
  - 观察空间映射 (Observation Space Mapping)
  - 奖励塑形策略 (Reward Shaping)
  - 分层RL结构 (Hierarchical RL Structure)

- ✅ **测试验证**
  - 单元测试结果 (7/7通过)
  - End-to-end集成测试 (Reward: 0.75)
  - 性能指标对比

- ✅ **常见问题FAQ**
  - 6个常见问题解答

**适用场景**:
- 理解Real WebShop集成
- 调试action formatting问题
- 配置RL训练环境
- 解决常见集成问题

**快速查找**:
```
- 修复代码位置: models/action_formatter.py (lines 259-392)
- 测试脚本: experiments/test_*.py
- 配置文件: config/config.yaml
```

---

## 快速导航 (Quick Navigation)

### 问题诊断

**Q: WebShop返回reward=0怎么办?**
→ 查看 `WEBSHOP_INTEGRATION_GUIDE.md` § Bug #1

**Q: 搜索无结果怎么办?**
→ 查看 `WEBSHOP_INTEGRATION_GUIDE.md` § Bug #2

**Q: 中间动作为什么reward=0?**
→ 查看 `WEBSHOP_INTEGRATION_GUIDE.md` § Bug #3 + FAQ #2

**Q: 如何切换Mock/Real模式?**
→ 查看 `WEBSHOP_INTEGRATION_GUIDE.md` § 如何使用Real WebShop → 配置切换

**Q: RL训练收敛慢?**
→ 查看 `WEBSHOP_INTEGRATION_GUIDE.md` § FAQ #6

### 代码实现

**Action Formatter使用**:
```python
from models.action_formatter import RealWebShopActionFormatter

formatter = RealWebShopActionFormatter(env)
action = formatter.format_action(
    'search',
    {'subgoal': ''},
    context={'instruction': instruction}
)
# 输出: 'search[cargo pants]'
```

**RL训练配置**:
```yaml
# config/config.yaml
environment:
  use_real_webshop: true  # 切换到Real模式
  max_steps: 100

rl:
  use_reward_shaping: true
  exploration_bonus: true
```

---

## 验证状态 (Validation Status)

| 组件 | 状态 | 测试覆盖 | 最后验证 |
|-----|------|---------|---------|
| Action Formatter | ✅ 已修复 | 7/7单元测试通过 | 2025-12-25 |
| Keyword Extraction | ✅ 已修复 | 7/7单元测试通过 | 2025-12-25 |
| End-to-end Flow | ✅ 已验证 | Reward=0.75 | 2025-12-25 |
| Real WebShop集成 | ✅ 生产就绪 | 完整流程测试通过 | 2025-12-25 |

---

## 相关文档 (Related Documents)

### 项目根目录文档:
- `../VALIDATION_SUMMARY.md` - 完整的验证报告
- `../SEARCH_QUERY_ROOT_CAUSE_ANALYSIS.md` - Bug #2的详细分析

### 代码文件:
- `../models/action_formatter.py:259-392` - 核心修复代码
- `../experiments/test_keyword_extraction.py` - 单元测试
- `../experiments/test_webshop_end_to_end.py` - 集成测试

---

## 更新记录 (Update Log)

| 日期 | 更新内容 | 作者 |
|------|---------|------|
| 2025-12-25 | 创建WEBSHOP_INTEGRATION_GUIDE.md | Claude |
| 2025-12-25 | 修复3个critical bugs | Claude |
| 2025-12-25 | 完成end-to-end验证 | Claude |

---

**最后更新**: 2025-12-25
**文档维护**: important/README.md

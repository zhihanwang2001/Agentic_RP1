# 🎯 Pure LLM Baselines 修复进度总结

**时间**: 2025-12-30 08:30
**当前状态**: 发现根本问题，需要对比Full System实现

---

##完成的工作

### 1. ✅ 发现Root Cause #1: `_parse_action_from_response()` 去掉了括号
- **问题**: `action.strip('[](){}')` 导致 `search[query]` 变成 `search[query` (缺少]
- **修复**: 移除了strip操作
- **文件**: experiment_21_pure_llm_fixed.py:283, experiment_23_pure_llm_with_memory.py:268

### 2. ✅ 添加Debug日志到WebShop Wrapper
- 在`get_available_actions()`中添加了详细DEBUG输出
- 可以看到WebShop原始返回值

### 3. ✅ 发现Root Cause #2: WebShop `get_available_actions()` 本身有问题
从DEBUG日志证实：
```
Step 0 (初始):
[WebShopWrapper DEBUG] get_available_actions() raw result:
  Value: {'has_search_bar': True, 'clickables': ['search']}

Step 1 (搜索后):
[WebShopWrapper DEBUG] get_available_actions() raw result:
  Value: {'has_search_bar': True, 'clickables': ['search']}  ← ⚠️ 还是只有search!
```

---

## 🔍 核心发现

### WebShop的行为异常

**预期**:
```python
# Step 0: 初始状态
get_available_actions() → {'clickables': ['search']}

# Step 1: 执行 search[orange cargo pants]
get_available_actions() → {'clickables': ['B07ABC123', 'B08XYZ789', ...]}  # 产品列表
```

**实际**:
```python
# Step 0: 初始状态
get_available_actions() → {'clickables': ['search']}

# Step 1: 执行 search[orange cargo pants]
get_available_actions() → {'clickables': ['search']}  # ⚠️ 还是只有search!
```

### 可能的原因

#### 原因1: Pure LLM的action格式仍然不对
- 虽然修复了括号strip，但可能还有其他格式问题
- 需要检查实际发送给WebShop的action字符串

#### 原因2: WebShop环境状态没有更新
- search action可能没有正确执行
- WebShop内部状态机可能卡住了

#### 原因3: Full System使用了不同的方法
- Full System可能不直接依赖`get_available_actions()`
- 可能有wrapper或特殊处理

---

## 🚧 遇到的障碍

### LLM API额度不足
```
Error code: 403 - 用户剩余额度: $0.021138, 需要预扣费额度: $0.030050
```

**影响**:
- 无法继续运行Pure LLM实验验证修复
- 需要充值或使用本地测试

---

## 📋 下一步行动计划

### 方案A: 对比Full System的实现 (推荐)

**目标**: 找出Full System如何成功使用WebShop

**步骤**:
1. 查看Full System (Exp#10/Exp#12) 的成功日志
2. 对比Full System和Pure LLM发送给WebShop的action
3. 检查ActionFormatter如何处理search
4. 找出差异并应用到Pure LLM

**需要检查的文件**:
- `experiments/results/exp10*.json` (Full System成功的结果)
- `experiments/results/exp12*.json`
- `models/action_formatter.py` (已读)
- Full System实验的日志文件

### 方案B: 直接测试WebShop行为

**创建测试脚本**:
```python
# test_webshop_search.py
from env.webshop_wrapper import WebShopWrapper
import yaml

with open('config/config.yaml') as f:
    config = yaml.safe_load(f)

env = WebShopWrapper(config)
obs, info = env.reset()

print("Step 0 - Initial state:")
print(f"  Available actions: {env.get_available_actions()}")

# 测试不同的search格式
search_formats = [
    "search[orange cargo pants]",
    "search[orange_cargo_pants]",
    "search orange cargo pants",
    {"action": "search", "query": "orange cargo pants"}
]

for i, action in enumerate(search_formats):
    print(f"\nTest {i+1}: {action}")
    obs, reward, done, truncated, info = env.step(action)
    print(f"  After search:")
    print(f"    Available actions: {env.get_available_actions()}")
    print(f"    Observation length: {len(obs)}")
    env.reset()
```

### 方案C: 检查早期成功的Pure LLM日志

如果之前有任何Pure LLM成功的例子，对比:
- 成功时的action格式
- 成功时的observation
- 成功时的available_actions

---

## ✅ 推荐执行顺序

1. **立即**: 对比Full System日志和Pure LLM日志
   - 找出Full System如何生成search action
   - 对比action格式差异

2. **然后**: 创建并运行test_webshop_search.py
   - 直接测试WebShop对不同action格式的响应
   - 确认正确的action格式

3. **最后**: 应用修复到Pure LLM
   - 确保Pure LLM生成与Full System相同的action格式
   - 重新部署并验证

---

## 📊 当前状态记录

### 已修复
- ✅ Action parsing中的括号strip问题
- ✅ 添加了详细DEBUG日志
- ✅ 使用available_actions提供产品列表给LLM

### 未解决
- ❌ WebShop在search后不返回产品列表
- ❌ 不清楚Full System为何能成功
- ❌ LLM API额度不足，无法继续测试

### 待验证
- ⏳ 括号修复后action格式是否正确
- ⏳ WebShop是否需要特殊的action格式
- ⏳ Full System的成功机制

---

**下一步**: 对比Full System的成功日志！

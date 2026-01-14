# 🔍 **WebShop `get_available_actions()` 返回值异常分析**

**发现时间**: 2025-12-29 20:00
**关键发现**: WebShop的 `get_available_actions()` 在Pure LLM实验中**一直返回`['search']`**，即使执行了search action之后！

---

## 🎯 核心问题

### Debug日志显示的真相:

```
Step 0 (初始状态):
[WebShopWrapper DEBUG] get_available_actions() raw result:
  Type: <class 'dict'>
  Value: {'has_search_bar': True, 'clickables': ['search']}
  → Returning clickables: ['search']... (total: 1)

执行: search[orange cargo pants hiking under 40]

Step 1 (搜索后):
[WebShopWrapper DEBUG] get_available_actions() raw result:
  Type: <class 'dict'>
  Value: {'has_search_bar': True, 'clickables': ['search']}  ← ⚠️ 还是只有search!
  → Returning clickables: ['search']... (total: 1)

Step 2 (再次搜索后):
[WebShopWrapper DEBUG] get_available_actions() raw result:
  Type: <class 'dict'>
  Value: {'has_search_bar': True, 'clickables': ['search']}  ← ⚠️ 永远只有search!
  → Returning clickables: ['search']... (total: 1)
```

**问题本质**: WebShop环境在执行 `search[query]` 动作后，**没有返回产品列表**！

---

## 🔍 可能的原因

### 假设1: Search Action格式不正确

Pure LLM生成的action: `search[orange cargo pants hiking under 40`

**问题**:
- 缺少闭合括号？
- WebShop期待的格式可能不同？

**检查**:
```python
# 在 experiment_21_pure_llm_fixed.py
action = "search[orange cargo pants hiking under 40"  # ⚠️ 没有闭合]!
```

**可能的修复**:
```python
# 需要确保action格式正确
action = "search[orange cargo pants hiking under 40]"  # ✅ 有闭合]
```

### 假设2: WebShop环境状态没有更新

WebShop可能需要:
- 完整的action格式
- 特定的调用顺序
- 或者某些参数

### 假设3: Full System使用了不同的方法

Full System可能:
- 有额外的wrapper或processing
- 使用了不同的WebShop API
- 或者有某种workaround

---

## 📊 对比Full System

需要检查Full System中:

1. **Action格式**:
   - Full System如何生成search action?
   - 是否有特殊的formatting?

2. **WebShop调用**:
   - Full System如何调用 `env.step()`?
   - 是否有额外的步骤?

3. **State管理**:
   - Full System如何管理WebShop状态?
   - 是否有特殊的reset或update?

---

## 🔧 下一步行动

### 1. **立即修复**: 检查action格式

检查Pure LLM是否正确闭合括号:

```python
# 在 _parse_action_from_response() 中
def _parse_action_from_response(self, response: str) -> str:
    """从LLM response中解析action"""
    lines = response.strip().split('\n')

    for line in lines:
        line_lower = line.lower().strip()
        if line_lower.startswith('action:'):
            action = line.split(':', 1)[1].strip()
            action = action.strip('[](){}')  # ⚠️ 这里可能去掉了括号!
            return action

    # ...
```

**问题**: `action.strip('[](){}')` 会去掉括号！

**修复**:
```python
def _parse_action_from_response(self, response: str) -> str:
    """从LLM response中解析action"""
    lines = response.strip().split('\n')

    for line in lines:
        line_lower = line.lower().strip()
        if line_lower.startswith('action:'):
            action = line.split(':', 1)[1].strip()
            # ✅ 不要strip括号!
            return action

    # ...
```

### 2. **对比Full System**: 检查成功的实验

查看Full System (Exp#10, Exp#12) 的logs:
- 它们如何生成action?
- WebShop返回什么?

### 3. **深度Debug**: 打印WebShop内部状态

在 `env.step()` 之后打印:
```python
print(f"[DEBUG] After step:")
print(f"  Observation length: {len(obs)}")
print(f"  Observation preview: {obs[:500]}...")
print(f"  Info: {info}")
print(f"  get_available_actions: {self.env.get_available_actions()}")
```

---

## ✅ 预期修复后的行为

修复后，应该看到:

```
Step 0 (初始状态):
[WebShopWrapper DEBUG] get_available_actions() raw result:
  Value: {'has_search_bar': True, 'clickables': ['search']}

执行: search[orange cargo pants]  # ✅ 正确格式

Step 1 (搜索后):
[WebShopWrapper DEBUG] get_available_actions() raw result:
  Value: {'has_search_bar': True, 'clickables': ['B07ABC123', 'B08XYZ789', ...]}  ← ✅ 产品列表!
```

---

**下一步**: 立即修复 `_parse_action_from_response()` 中的括号stripping问题！

# 🚨 CRITICAL BUG FOUND - Pure LLM Baselines

**发现时间**: 2025-12-29 19:30
**问题**: Pure LLM Exp#21 和 Exp#23 的 0% success rate不是LLM的问题，是WebShop环境的问题！

---

## 🎯 **Root Cause (真正的根因)**

通过添加DEBUG日志，我发现了真正的问题：

### Pure LLM看到的Available Actions:

```
[DEBUG Step 0] Available Actions:
  Clickables (1): ['search']

[DEBUG Step 1] Available Actions:
  Clickables (1): ['search']  ← ⚠️ 搜索后仍然只有search!

[DEBUG Step 2] Available Actions:
  Clickables (1): ['search']  ← ⚠️ 还是只有search!
```

**问题**: `env.get_available_actions()` 在搜索后**没有返回任何产品ID**！

---

## 📊 对比Full System应该看到什么

Full System在搜索后应该看到类似这样的available_actions:

```python
['B07ABC123', 'B08XYZ789', 'B09DEF456', ...]  # 产品列表
```

但Pure LLM **永远只看到**:
```python
['search']  # 只有搜索框
```

---

## 💡 为什么Pure LLM只会search?

1. **Step 0**: LLM看到 available_actions = `['search']`
   - LLM生成: `search[orange cargo pants]` ✅ 正确

2. **Step 1**: 搜索后，LLM **仍然**看到 available_actions = `['search']`
   - LLM不知道有产品可以点击
   - LLM只能继续搜索: `search[orange cargo pants hiking]`

3. **Step 2-100**: 一直循环search，因为LLM从来没看到过任何products!

---

## 🔍 WebShop环境的问题

### 可能的原因:

#### 原因1: `get_available_actions()` 实现不正确

查看 `env/webshop_wrapper.py:201-210`:

```python
def get_available_actions(self) -> List[str]:
    """获取可用动作列表 - 仅支持真实WebShop环境"""
    if hasattr(self.env, 'get_available_actions'):
        result = self.env.get_available_actions()
        # WebShop returns dict: {'has_search_bar': bool, 'clickables': list}
        if isinstance(result, dict) and 'clickables' in result:
            return result['clickables']
        elif isinstance(result, list):
            return result
    return []
```

**可能的Bug**: WebShop底层的 `self.env.get_available_actions()` 可能:
- 没有正确解析search results
- 没有提取产品IDs
- 返回空list或只返回 `['search']`

#### 原因2: WebShop环境状态没更新

- Pure LLM的action格式是 `search[query]`
- 但WebShop可能期待不同的格式?
- 或者search action没有正确触发状态更新?

---

## 🔧 如何修复

### 方案A: 调试WebShop的 `get_available_actions()`

需要在WebShop源代码中添加debug:

```python
# In env/webshop_wrapper.py or webshop_repo source
def get_available_actions(self) -> List[str]:
    result = self.env.get_available_actions()

    # 🔍 DEBUG
    print(f"[WebShop DEBUG] get_available_actions raw result: {result}")
    print(f"[WebShop DEBUG] Current state: {self.env.state}")  # 或类似的状态

    if isinstance(result, dict) and 'clickables' in result:
        print(f"[WebShop DEBUG] Returning clickables: {result['clickables']}")
        return result['clickables']
    ...
```

### 方案B: 从observation中解析products

如果WebShop的 `get_available_actions()` 确实broken，我们可以从observation文本中提取产品:

```python
import re

def extract_products_from_obs(observation: str) -> List[str]:
    """从observation文本中提取产品IDs"""
    # WebShop的observation通常包含类似:
    # "B07ABC123: Red Cotton T-Shirt - $25"
    # "B08XYZ789: Blue Jeans - $40"

    pattern = r'(B[0-9A-Z]{9})'  # ASIN格式
    products = re.findall(pattern, observation)
    return list(set(products))  # 去重

# In generate_next_action():
available_actions = self.env.get_available_actions()
if not available_actions or available_actions == ['search']:
    # Fallback: 从observation中提取
    available_actions = extract_products_from_obs(observation)
```

### 方案C: 使用observation直接给LLM

不依赖 `get_available_actions()`，直接把完整的observation给LLM:

```python
prompt = f"""
Current Observation (full):
{observation}

Based on the observation above, you can see the available products.
Choose a product ID to click, or search for something else.

Action: [your action]
"""
```

---

## 🚀 立即行动

**推荐顺序**:

1. ✅ **方案C - 最简单** (10分钟)
   - 直接给LLM完整observation
   - 让LLM自己从observation中找产品ID
   - 不依赖broken的 `get_available_actions()`

2. ✅ **方案B - 备选** (20分钟)
   - 从observation中提取产品IDs
   - 放到available_actions中
   - 作为fallback机制

3. ⏳ **方案A - 长期修复** (需要研究WebShop源码)
   - 调试WebShop的 `get_available_actions()`
   - 找出为什么它不返回products
   - 修复底层实现

---

## ✅ 验证清单

修复后需要确认:

- [ ] `available_actions` 在search后包含产品IDs (不只是`['search']`)
- [ ] LLM生成 `click[B07...]` actions
- [ ] 至少有一些episodes能够完成 search → click → buy 流程
- [ ] Success rate > 0%

---

## 📝 关键教训

1. **Debug logging救命** - 如果没有加debug日志，永远发现不了这个bug
2. **不要假设环境是对的** - 问题不在LLM，在环境的API
3. **Available actions很关键** - LLM只能使用它知道的actions
4. **Full System为什么work?** - 因为ActionFormatter可能有workaround或者用了不同的API

---

**下一步**: 立即实施方案C，重新部署Pure LLM baselines！

"""
服务器环境诊断脚本
测试WebShop环境、依赖和配置
"""

import sys
import os

print("="*80)
print(" 服务器环境诊断工具")
print("="*80)

# Test 1: Python Path
print("\n[Test 1] Python Path检查")
print(f"Python: {sys.version}")
print(f"Python Path: {sys.executable}")
print("\nSys.path (前5项):")
for i, path in enumerate(sys.path[:5]):
    print(f"  {i+1}. {path}")

# Test 2: WebShop路径
print("\n[Test 2] WebShop路径检查")
webshop_path = "/hy-tmp/hierarchical_rl_sb3/env/webshop"
print(f"WebShop路径: {webshop_path}")
print(f"路径存在: {os.path.exists(webshop_path)}")
if os.path.exists(webshop_path):
    sys.path.insert(0, webshop_path)
    print("✅ 已添加到sys.path")
else:
    print("❌ 路径不存在")

# Test 3: WebShop导入
print("\n[Test 3] WebShop环境导入测试")
try:
    from web_agent_site.envs import WebAgentTextEnv
    print("✅ WebAgentTextEnv导入成功")

    # 尝试初始化
    try:
        env = WebAgentTextEnv(observation_mode="text", human_goals=True)
        print("✅ WebShop环境初始化成功")

        # 测试reset
        try:
            obs = env.reset()
            print(f"✅ Environment reset成功")
            print(f"   观察类型: {type(obs)}")
            print(f"   观察内容 (前100字符): {str(obs)[:100] if obs else 'NONE'}")
        except Exception as e:
            print(f"❌ Environment reset失败: {e}")

    except Exception as e:
        print(f"❌ WebShop初始化失败: {e}")
        import traceback
        traceback.print_exc()

except ImportError as e:
    print(f"❌ WebAgentTextEnv导入失败: {e}")
    print(f"   这将导致使用Mock环境")
    import traceback
    traceback.print_exc()

# Test 4: 依赖检查
print("\n[Test 4] 关键依赖检查")

dependencies = [
    ('numpy', 'NumPy'),
    ('torch', 'PyTorch'),
    ('gymnasium', 'Gymnasium'),
    ('yaml', 'PyYAML'),
    ('openai', 'OpenAI'),
    ('spacy', 'spaCy'),
]

for module_name, display_name in dependencies:
    try:
        module = __import__(module_name)
        version = getattr(module, '__version__', 'unknown')
        print(f"✅ {display_name:15s} - v{version}")
    except ImportError:
        print(f"❌ {display_name:15s} - NOT INSTALLED")

# Test 5: spaCy模型
print("\n[Test 5] spaCy语言模型")
try:
    import spacy
    try:
        nlp = spacy.load("en_core_web_sm")
        print("✅ en_core_web_sm加载成功")
    except OSError:
        print("❌ en_core_web_sm未安装")
except ImportError:
    print("❌ spaCy未安装")

# Test 6: Java环境 (for pyserini)
print("\n[Test 6] Java环境 (用于Lucene搜索)")
import subprocess
try:
    result = subprocess.run(['java', '-version'], capture_output=True, text=True)
    if result.returncode == 0:
        java_version = result.stderr.split('\n')[0]
        print(f"✅ Java已安装: {java_version}")
    else:
        print("❌ Java未安装或配置错误")
except FileNotFoundError:
    print("❌ Java未找到")

# Test 7: WebShopWrapper测试
print("\n[Test 7] WebShopWrapper环境包装器测试")
try:
    sys.path.insert(0, '/hy-tmp/hierarchical_rl_sb3')
    from env.webshop_wrapper import WebShopWrapper

    # 创建配置
    config = {
        'max_steps': 100,
        'env': {'max_steps': 100}
    }

    wrapper = WebShopWrapper(config)
    print(f"✅ WebShopWrapper初始化成功")
    print(f"   使用真实WebShop: {wrapper.webshop_available}")
    print(f"   是否Mock模式: {getattr(wrapper, 'mock_mode', False)}")

    if wrapper.webshop_available:
        print("   ✅ 真实WebShop环境可用")
    else:
        print("   ⚠️  警告: 使用Mock环境（随机数据）")

except Exception as e:
    print(f"❌ WebShopWrapper测试失败: {e}")
    import traceback
    traceback.print_exc()

# Test 8: ActionFormatter检查
print("\n[Test 8] ActionFormatter文件检查")
formatter_path = "/hy-tmp/hierarchical_rl_sb3/models/action_formatter.py"
print(f"ActionFormatter路径: {formatter_path}")
print(f"文件存在: {os.path.exists(formatter_path)}")

if os.path.exists(formatter_path):
    try:
        from models.action_formatter import RealWebShopActionFormatter
        print("✅ ActionFormatter导入成功")
    except ImportError as e:
        print(f"❌ ActionFormatter导入失败: {e}")
else:
    print("❌ ActionFormatter文件不存在 - 需要从本地部署")

# Test 9: SubgoalController检查
print("\n[Test 9] SubgoalController文件检查")
controller_path = "/hy-tmp/hierarchical_rl_sb3/models/subgoal_controller.py"
print(f"SubgoalController路径: {controller_path}")
print(f"文件存在: {os.path.exists(controller_path)}")

if os.path.exists(controller_path):
    try:
        from models.subgoal_controller import SubgoalExecutionController
        print("✅ SubgoalController导入成功")
    except ImportError as e:
        print(f"❌ SubgoalController导入失败: {e}")
else:
    print("❌ SubgoalController文件不存在 - 需要从本地部署")

# Summary
print("\n" + "="*80)
print(" 诊断摘要")
print("="*80)
print("\n关键发现:")
print("1. 检查上述测试结果中的 ❌ 标记")
print("2. 如果WebShop不可用，建议:")
print("   - 选项A: 修复WebShop环境配置")
print("   - 选项B: 使用WebShopSimpleEnv替代")
print("3. 如果ActionFormatter/SubgoalController不存在:")
print("   - 需要从本地部署这些文件")
print("\n运行完成！")

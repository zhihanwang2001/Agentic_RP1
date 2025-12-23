"""
Test Real WebShop Environment
验证真实WebShop环境是否正确安装和工作
"""

import sys
import os
from pathlib import Path

# 添加项目根目录和WebShop到路径
project_root = Path(__file__).parent.parent
webshop_path = project_root / "env" / "webshop"
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(webshop_path))


def test_data_files():
    """测试数据文件是否存在"""
    print("\n=== Testing WebShop Data Files ===")
    data_dir = webshop_path / "data"

    required_files = [
        'items_shuffle_1000.json',
        'items_ins_v2_1000.json',
        'items_human_ins.json'
    ]

    all_exist = True
    for filename in required_files:
        file_path = data_dir / filename
        if file_path.exists():
            size_mb = file_path.stat().st_size / (1024 * 1024)
            print(f"✓ {filename}: {size_mb:.2f} MB")
        else:
            print(f"✗ {filename}: NOT FOUND")
            all_exist = False

    return all_exist


def test_webshop_imports():
    """测试WebShop模块是否可以导入"""
    print("\n=== Testing WebShop Imports ===")

    try:
        from web_agent_site.envs import WebAgentTextEnv
        print("✓ WebAgentTextEnv imported successfully")
        return True, WebAgentTextEnv
    except Exception as e:
        print(f"✗ Failed to import WebAgentTextEnv: {e}")
        import traceback
        traceback.print_exc()
        return False, None


def test_environment_creation(WebAgentTextEnv):
    """测试环境创建"""
    print("\n=== Testing Environment Creation ===")

    try:
        env = WebAgentTextEnv(
            observation_mode='text',
            num_products=100  # 使用较小的数量进行快速测试
        )
        print("✓ Environment created successfully")
        print(f"  - Observation mode: text")
        print(f"  - Products loaded: 100")
        return True, env
    except Exception as e:
        print(f"✗ Failed to create environment: {e}")
        import traceback
        traceback.print_exc()
        return False, None


def test_environment_reset(env):
    """测试环境重置"""
    print("\n=== Testing Environment Reset ===")

    try:
        obs = env.reset()
        print("✓ Environment reset successfully")
        print(f"  - Observation length: {len(obs)}")
        print(f"  - Observation preview: {obs[:200]}...")
        return True, obs
    except Exception as e:
        print(f"✗ Failed to reset environment: {e}")
        import traceback
        traceback.print_exc()
        return False, None


def test_environment_step(env):
    """测试环境步进"""
    print("\n=== Testing Environment Step ===")

    try:
        # 尝试执行一个搜索动作
        action = "search[laptop]"
        obs, reward, done, info = env.step(action)
        print("✓ Environment step successful")
        print(f"  - Action: {action}")
        print(f"  - Reward: {reward}")
        print(f"  - Done: {done}")
        print(f"  - Observation length: {len(obs)}")
        return True
    except Exception as e:
        print(f"✗ Failed to step environment: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_wrapper_with_real_data():
    """测试我们的包装器与真实数据"""
    print("\n=== Testing WebShopWrapper with Real Data ===")

    try:
        from env.webshop_wrapper import WebShopWrapper
        import yaml

        # 加载配置
        config_path = project_root / "config" / "config.yaml"
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        env_config = config['environment'].get('webshop', {})
        env_config['max_steps'] = 50

        env = WebShopWrapper(env_config)
        print("✓ WebShopWrapper created")
        print(f"  - Using real WebShop: {env.webshop_available}")

        if not env.webshop_available:
            print("⚠  Warning: Wrapper is in mock mode, not using real WebShop data")
            return False

        # 测试reset
        obs, info = env.reset()
        print("✓ Wrapper reset successful")
        print(f"  - Instruction: {info.get('instruction', 'N/A')[:100]}...")

        # 测试step
        obs, reward, terminated, truncated, info = env.step(0)
        print("✓ Wrapper step successful")
        print(f"  - Reward: {reward}")

        return True

    except Exception as e:
        print(f"✗ Wrapper test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("=" * 60)
    print("WebShop Real Environment Test")
    print("=" * 60)

    results = {}

    # 测试数据文件
    results['data_files'] = test_data_files()

    # 测试导入
    success, WebAgentTextEnv = test_webshop_imports()
    results['imports'] = success

    if not success:
        print("\n✗ Cannot proceed without successful imports")
        print_summary(results)
        return 1

    # 测试环境创建
    success, env = test_environment_creation(WebAgentTextEnv)
    results['creation'] = success

    if success and env:
        # 测试重置
        success, obs = test_environment_reset(env)
        results['reset'] = success

        if success:
            # 测试步进
            results['step'] = test_environment_step(env)

    # 测试包装器
    results['wrapper'] = test_wrapper_with_real_data()

    # 打印总结
    print_summary(results)

    # 返回状态
    return 0 if all(results.values()) else 1


def print_summary(results):
    """打印测试总结"""
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{test_name.replace('_', ' ').title()}: {status}")

    all_passed = all(results.values())
    print("\n" + ("=" * 60))
    if all_passed:
        print("✓ ALL TESTS PASSED! Real WebShop environment is working.")
    else:
        print("✗ SOME TESTS FAILED. Please check the errors above.")
    print("=" * 60)


if __name__ == "__main__":
    exit(main())

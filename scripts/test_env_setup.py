"""
测试环境设置
验证配置文件和环境是否正确加载
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml
from pathlib import Path


def test_config_loading():
    """测试配置文件加载"""
    print("\n=== 测试配置文件加载 ===")
    config_path = Path(__file__).parent.parent / "config" / "config.yaml"

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        print("✓ config.yaml加载成功")
        print(f"  - LLM模型: {config['llm']['model_name']}")
        print(f"  - RL算法: {config['rl']['algorithm']}")
        print(f"  - 环境类型: {config['environment']['type']}")
        return True
    except Exception as e:
        print(f"✗ 配置文件加载失败: {e}")
        return False


def test_requirements():
    """测试依赖文件"""
    print("\n=== 测试依赖文件 ===")
    req_path = Path(__file__).parent.parent / "requirements.txt"

    try:
        with open(req_path, 'r') as f:
            lines = f.readlines()
        packages = [line.strip() for line in lines if line.strip() and not line.startswith('#')]
        print(f"✓ requirements.txt存在，包含{len(packages)}个依赖包")
        return True
    except Exception as e:
        print(f"✗ requirements.txt读取失败: {e}")
        return False


def test_webshop_wrapper():
    """测试WebShop包装器"""
    print("\n=== 测试WebShop包装器 ===")

    try:
        from env.webshop_wrapper import WebShopWrapper
        print("✓ WebShopWrapper导入成功")

        # 尝试创建环境实例
        config = {'max_steps': 10}
        env = WebShopWrapper(config)
        print("✓ WebShopWrapper实例化成功")

        # 测试reset
        obs, info = env.reset()
        print("✓ 环境reset成功")
        print(f"  - 观察空间形状: {obs.shape if hasattr(obs, 'shape') else 'N/A'}")
        print(f"  - 任务指令: {info.get('instruction', 'N/A')[:50]}...")

        # 测试step
        obs, reward, terminated, truncated, info = env.step(0)
        print("✓ 环境step成功")
        print(f"  - 奖励: {reward}")

        env.close()
        return True

    except Exception as e:
        print(f"✗ WebShop包装器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_project_structure():
    """测试项目结构"""
    print("\n=== 测试项目结构 ===")
    project_root = Path(__file__).parent.parent

    required_dirs = ['models', 'training', 'evaluation', 'config', 'env', 'scripts', 'data', 'experiments']
    required_files = ['README.md', 'TODO.md', 'requirements.txt', 'gitlist.md']

    all_good = True
    for dir_name in required_dirs:
        dir_path = project_root / dir_name
        if dir_path.exists():
            print(f"✓ 目录存在: {dir_name}/")
        else:
            print(f"✗ 目录缺失: {dir_name}/")
            all_good = False

    for file_name in required_files:
        file_path = project_root / file_name
        if file_path.exists():
            print(f"✓ 文件存在: {file_name}")
        else:
            print(f"✗ 文件缺失: {file_name}")
            all_good = False

    return all_good


def main():
    """运行所有测试"""
    print("=" * 60)
    print("层次化RL+LLM项目环境测试")
    print("=" * 60)

    results = {
        '项目结构': test_project_structure(),
        '配置文件': test_config_loading(),
        '依赖文件': test_requirements(),
        'WebShop环境': test_webshop_wrapper()
    }

    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)

    all_passed = all(results.values())
    for test_name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test_name}: {status}")

    if all_passed:
        print("\n✓ 所有测试通过！项目初始化成功。")
        return 0
    else:
        print("\n✗ 部分测试失败，请检查错误信息。")
        return 1


if __name__ == "__main__":
    exit(main())

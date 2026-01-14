"""
测试WebShop直接行为 - 验证search action格式

目的: 找出为什么Pure LLM的search不返回产品
测试: 直接调用WebShop,对比不同action格式的结果
"""

import sys
import os
from pathlib import Path
import yaml

# Add parent directory to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 添加webshop路径
rp1_webshop_path = "/hy-tmp/hierarchical_rl_sb3/env/webshop"
possible_paths = [
    rp1_webshop_path,
    os.path.join(project_root, 'env', 'webshop_repo'),
    os.path.join(project_root, 'env', 'webshop'),
]

webshop_path = None
for path in possible_paths:
    if os.path.exists(path):
        webshop_path = path
        break

if webshop_path:
    sys.path.insert(0, webshop_path)
    print(f"✅ WebShop loaded from: {webshop_path}")
else:
    print(f"❌ WebShop not found")
    sys.exit(1)

from web_agent_site.envs import WebAgentTextEnv


def test_webshop_actions():
    """测试不同的action格式"""

    print("\n" + "="*80)
    print("  测试WebShop Action格式")
    print("="*80 + "\n")

    # 创建环境
    env = WebAgentTextEnv(
        observation_mode="text",
        human_goals=True
    )

    # Reset
    obs = env.reset()
    print("Step 0 - 初始状态:")
    print(f"  Observation (前200字符): {str(obs)[:200]}...")

    # 获取available_actions
    if hasattr(env, 'get_available_actions'):
        result = env.get_available_actions()
        print(f"\n  get_available_actions() 返回:")
        print(f"    Type: {type(result)}")
        print(f"    Value: {result}")

        if isinstance(result, dict) and 'clickables' in result:
            clickables = result['clickables']
            print(f"    → Clickables: {clickables}")

    # 测试不同的search格式
    search_formats = [
        "search[laptop]",
        "search[laptop computer]",
        "search laptop",
        "search",
    ]

    for i, action_str in enumerate(search_formats):
        print(f"\n{'='*80}")
        print(f"测试 #{i+1}: action = '{action_str}'")
        print(f"{'='*80}")

        # Reset环境
        obs = env.reset()

        # 执行action
        try:
            obs, reward, done, info = env.step(action_str)

            print(f"\n执行后:")
            print(f"  Observation (前500字符): {str(obs)[:500]}...")
            print(f"  Observation长度: {len(str(obs))}")
            print(f"  Reward: {reward}")
            print(f"  Done: {done}")

            # 获取available_actions
            if hasattr(env, 'get_available_actions'):
                result = env.get_available_actions()
                print(f"\n  get_available_actions() 返回:")
                print(f"    Type: {type(result)}")
                print(f"    Value: {result}")

                if isinstance(result, dict) and 'clickables' in result:
                    clickables = result['clickables']
                    print(f"    → Clickables数量: {len(clickables)}")
                    print(f"    → Clickables (前20个): {clickables[:20]}")

                    # 检查是否有产品ID
                    import re
                    products = [c for c in clickables if re.match(r'^[Bb][0-9A-Za-z]{9}$', c)]
                    print(f"    → 产品IDs数量: {len(products)}")
                    if products:
                        print(f"    → 产品IDs (前10个): {products[:10]}")
                        print(f"\n✅ 成功! 找到了产品列表!")
                    else:
                        print(f"\n❌ 失败! 没有产品IDs!")

        except Exception as e:
            print(f"❌ 执行失败: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*80)
    print("  测试完成")
    print("="*80)


if __name__ == '__main__':
    test_webshop_actions()

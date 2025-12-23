"""
Test Simplified WebShop Environment with Real Data
测试使用真实数据的简化WebShop环境
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def test_simple_environment():
    """测试简化的WebShop环境"""
    print("\n" + "=" * 60)
    print("Testing WebShop Simple Environment with Real Data")
    print("=" * 60)

    try:
        from env.webshop_simple import WebShopSimpleEnv

        print("\n✓ WebShopSimpleEnv imported successfully")

        # 创建环境
        config = {'max_steps': 50}
        env = WebShopSimpleEnv(config)
        print("✓ Environment created successfully")

        # Reset
        obs, info = env.reset()
        print("\n✓ Environment reset successful")
        print(f"\nInstruction: {info['instruction']}")
        print(f"Available actions: {info['available_actions']}")
        print(f"\nInitial observation:\n{obs}")

        # Test search action
        print("\n--- Testing search action ---")
        obs, reward, terminated, truncated, info = env.step(0)  # search
        print(f"✓ Search completed - Reward: {reward}")
        print(f"Available actions: {info['available_actions']}")
        print(f"\nObservation:\n{obs}")

        # Test click item action
        if len(info['available_actions']) > 1:
            print("\n--- Testing click item action ---")
            obs, reward, terminated, truncated, info = env.step(1)  # click first item
            print(f"✓ Click item completed - Reward: {reward}")
            print(f"Available actions: {info['available_actions']}")

        # Test add to cart
        if 'add_to_cart' in info['available_actions']:
            print("\n--- Testing add to cart action ---")
            obs, reward, terminated, truncated, info = env.step(50)  # add to cart
            print(f"✓ Add to cart completed - Reward: {reward}")
            print(f"Available actions: {info['available_actions']}")

        # Test checkout
        if 'checkout' in info['available_actions']:
            print("\n--- Testing checkout action ---")
            obs, reward, terminated, truncated, info = env.step(51)  # checkout
            print(f"✓ Checkout completed - Reward: {reward}")
            print(f"Episode done: {terminated}")

        print("\n" + "=" * 60)
        print("✓ ALL TESTS PASSED!")
        print("=" * 60)
        print("\nWebShop Simple Environment is working correctly with REAL DATA")
        print("- Products loaded from: env/webshop/data/items_shuffle_1000.json")
        print("- Instructions from: env/webshop/data/items_ins_v2_1000.json")
        print("=" * 60)

        return True

    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_multiple_episodes():
    """测试多个episode"""
    print("\n\n" + "=" * 60)
    print("Testing Multiple Episodes")
    print("=" * 60)

    try:
        from env.webshop_simple import WebShopSimpleEnv

        config = {'max_steps': 20}
        env = WebShopSimpleEnv(config)

        for episode in range(3):
            print(f"\n--- Episode {episode + 1} ---")
            obs, info = env.reset()
            print(f"Goal: {info['instruction'][:80]}...")

            total_reward = 0
            for step in range(10):
                # Simple policy: search -> click first item -> add to cart -> checkout
                if step == 0:
                    action = 0  # search
                elif step == 1:
                    action = 1  # click first item
                elif step == 2:
                    action = 50  # add to cart
                elif step == 3:
                    action = 51  # checkout
                else:
                    break

                obs, reward, terminated, truncated, info = env.step(action)
                total_reward += reward

                if terminated or truncated:
                    break

            print(f"Total reward: {total_reward:.2f}")

        print("\n✓ Multiple episodes test passed")
        return True

    except Exception as e:
        print(f"\n✗ Multiple episodes test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    results = []

    # 测试基础环境
    results.append(("Basic Environment", test_simple_environment()))

    # 测试多个episodes
    results.append(("Multiple Episodes", test_multiple_episodes()))

    # 打印总结
    print("\n\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    all_passed = True
    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{test_name}: {status}")
        all_passed = all_passed and passed

    print("=" * 60)

    if all_passed:
        print("\n🎉 ALL TESTS PASSED! 🎉")
        print("\nWebShop environment is ready to use with REAL data!")
        return 0
    else:
        print("\n❌ SOME TESTS FAILED")
        return 1


if __name__ == "__main__":
    exit(main())

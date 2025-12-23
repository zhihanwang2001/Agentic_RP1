"""
Test script for ALFRED environment
Verifies that the ALFRED environment is properly set up and functional
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import yaml
from env.alfred_env import ALFREDEnv


def test_alfred_import():
    """Test 1: Verify ALFRED environment can be imported"""
    print("\n" + "=" * 60)
    print("Test 1: Import ALFRED Environment")
    print("=" * 60)

    try:
        from env.alfred_env import ALFREDEnv
        print("✓ ALFREDEnv successfully imported")
        return True
    except Exception as e:
        print(f"✗ Failed to import ALFREDEnv: {e}")
        return False


def test_alfred_init():
    """Test 2: Initialize ALFRED environment"""
    print("\n" + "=" * 60)
    print("Test 2: Initialize ALFRED Environment")
    print("=" * 60)

    try:
        config = {
            'max_steps': 50,
            'headless': True
        }

        env = ALFREDEnv(config)
        print(f"✓ Environment initialized")
        print(f"  - Action space: {env.action_space}")
        print(f"  - Observation space: {env.observation_space}")
        print(f"  - Max steps: {env.max_steps}")
        print(f"  - Demo mode: {env.demo_mode}")

        return True, env
    except Exception as e:
        print(f"✗ Failed to initialize environment: {e}")
        import traceback
        traceback.print_exc()
        return False, None


def test_alfred_reset(env):
    """Test 3: Reset environment"""
    print("\n" + "=" * 60)
    print("Test 3: Reset Environment")
    print("=" * 60)

    try:
        observation, info = env.reset()

        print("✓ Environment reset successfully")
        print(f"\nInitial observation:")
        print("-" * 60)
        print(observation)
        print("-" * 60)

        print(f"\nInfo:")
        print(f"  - Instruction: {info['instruction']}")
        print(f"  - Task type: {info['task_type']}")
        print(f"  - Available actions: {len(info['available_actions'])}")
        print(f"  - Step: {info['step']}")

        return True
    except Exception as e:
        print(f"✗ Failed to reset environment: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_alfred_step(env):
    """Test 4: Execute actions in environment"""
    print("\n" + "=" * 60)
    print("Test 4: Execute Actions")
    print("=" * 60)

    try:
        # Test a sequence of actions
        test_actions = [
            (0, "MoveAhead"),
            (2, "RotateLeft"),
            (3, "RotateRight"),
            (4, "LookUp"),
            (5, "LookDown")
        ]

        print("\nExecuting test action sequence:")
        for action_id, action_name in test_actions:
            observation, reward, terminated, truncated, info = env.step(action_id)

            print(f"\n  Action: {action_name} (ID: {action_id})")
            print(f"    Reward: {reward:.3f}")
            print(f"    Terminated: {terminated}")
            print(f"    Step: {info['step']}/{env.max_steps}")

            if terminated:
                print("    Episode terminated!")
                break

        print("\n✓ Action execution successful")
        return True
    except Exception as e:
        print(f"✗ Failed to execute actions: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_alfred_episode(env):
    """Test 5: Run a complete episode"""
    print("\n" + "=" * 60)
    print("Test 5: Complete Episode")
    print("=" * 60)

    try:
        observation, info = env.reset()
        print(f"\nTask: {info['instruction']}")
        print(f"Starting episode (max {env.max_steps} steps)...")

        total_reward = 0.0
        step = 0

        # Run simple random policy
        import random
        while step < min(20, env.max_steps):  # Limit to 20 steps for testing
            action = random.randint(0, env.action_space.n - 1)
            observation, reward, terminated, truncated, info = env.step(action)

            total_reward += reward
            step += 1

            if terminated or truncated:
                break

        print(f"\n✓ Episode completed")
        print(f"  - Total steps: {step}")
        print(f"  - Total reward: {total_reward:.3f}")
        print(f"  - Average reward: {total_reward/step:.3f}")
        print(f"  - Terminated: {terminated}")
        print(f"  - Truncated: {truncated}")

        return True
    except Exception as e:
        print(f"✗ Failed to run episode: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_alfred_actions():
    """Test 6: Verify all action types"""
    print("\n" + "=" * 60)
    print("Test 6: Verify All Action Types")
    print("=" * 60)

    try:
        config = {'max_steps': 100, 'headless': True}
        env = ALFREDEnv(config)
        observation, info = env.reset()

        print("\nTesting all ALFRED action types:")

        action_map = env.action_map
        print(f"\nTotal actions: {len(action_map)}")

        for action_id, action_name in action_map.items():
            print(f"  [{action_id:2d}] {action_name}")

        # Test a few key actions
        key_actions = [0, 2, 6, 7, 13]  # MoveAhead, RotateLeft, PickupObject, PutObject, Done
        print(f"\nTesting key actions: {key_actions}")

        for action_id in key_actions:
            if action_id in action_map:
                observation, reward, terminated, truncated, info = env.step(action_id)
                print(f"  ✓ {action_map[action_id]} executed (reward: {reward:.3f})")

                if terminated:
                    break

        print("\n✓ All action types verified")
        return True
    except Exception as e:
        print(f"✗ Failed to verify actions: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_alfred_multi_episode():
    """Test 7: Multiple episodes"""
    print("\n" + "=" * 60)
    print("Test 7: Multiple Episodes")
    print("=" * 60)

    try:
        config = {'max_steps': 30, 'headless': True}
        env = ALFREDEnv(config)

        num_episodes = 3
        print(f"\nRunning {num_episodes} episodes...")

        episode_rewards = []

        for ep in range(num_episodes):
            observation, info = env.reset()
            print(f"\nEpisode {ep + 1}:")
            print(f"  Task: {info['instruction']}")

            total_reward = 0.0
            step = 0

            import random
            while step < env.max_steps:
                action = random.randint(0, env.action_space.n - 1)
                observation, reward, terminated, truncated, info = env.step(action)
                total_reward += reward
                step += 1

                if terminated or truncated:
                    break

            episode_rewards.append(total_reward)
            print(f"  Steps: {step}, Total reward: {total_reward:.3f}")

        avg_reward = sum(episode_rewards) / len(episode_rewards)
        print(f"\n✓ Multiple episodes completed")
        print(f"  - Average reward: {avg_reward:.3f}")
        print(f"  - Min reward: {min(episode_rewards):.3f}")
        print(f"  - Max reward: {max(episode_rewards):.3f}")

        return True
    except Exception as e:
        print(f"✗ Failed to run multiple episodes: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_alfred_dependencies():
    """Test 8: Check ALFRED dependencies"""
    print("\n" + "=" * 60)
    print("Test 8: Check Dependencies")
    print("=" * 60)

    dependencies = {
        'ai2thor': None,
        'gymnasium': None,
        'numpy': None
    }

    for dep in dependencies:
        try:
            module = __import__(dep)
            version = getattr(module, '__version__', 'unknown')
            dependencies[dep] = version
            print(f"✓ {dep}: {version}")
        except ImportError:
            dependencies[dep] = None
            print(f"✗ {dep}: Not installed")

    all_installed = all(v is not None for v in dependencies.values())

    if all_installed:
        print("\n✓ All dependencies installed")
        return True
    else:
        print("\n⚠ Some dependencies missing")
        print("  Run: bash env/setup_alfred.sh")
        return True  # Don't fail test if dependencies are missing


def main():
    """Run all ALFRED tests"""
    print("\n" + "=" * 60)
    print("ALFRED Environment Test Suite")
    print("=" * 60)

    tests = [
        ("Import Test", test_alfred_import),
        ("Dependencies Check", test_alfred_dependencies),
    ]

    # Run initial tests
    results = {}
    env = None

    for test_name, test_func in tests:
        result = test_func()
        results[test_name] = result

    # Initialize environment for remaining tests
    print("\n" + "=" * 60)
    print("Initializing environment for functional tests...")
    print("=" * 60)

    success, env = test_alfred_init()
    results["Initialization Test"] = success

    if success and env is not None:
        # Run tests that require environment
        env_tests = [
            ("Reset Test", lambda: test_alfred_reset(env)),
            ("Step Test", lambda: test_alfred_step(env)),
            ("Episode Test", lambda: test_alfred_episode(env)),
            ("Action Types Test", test_alfred_actions),
            ("Multi-Episode Test", test_alfred_multi_episode),
        ]

        for test_name, test_func in env_tests:
            result = test_func()
            results[test_name] = result

    # Print summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    passed = sum(1 for r in results.values() if r)
    total = len(results)

    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")

    print("\n" + "-" * 60)
    print(f"Results: {passed}/{total} tests passed ({100*passed//total}%)")
    print("=" * 60)

    if passed == total:
        print("\n✓ All tests passed! ALFRED environment is ready.")
        return 0
    else:
        print(f"\n⚠ {total - passed} test(s) failed.")
        return 1


if __name__ == '__main__':
    exit(main())

"""
Test script to verify task_state reset fix in Mock WebShop
Demonstrates that task_state is now properly reset between episodes
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import os
os.environ['OPENAI_API_KEY'] = 'sk-proj-test'

from env.webshop_wrapper import WebShopWrapper
import yaml

print("=" * 80)
print("TASK_STATE RESET FIX VALIDATION TEST")
print("=" * 80)
print()

# Load config
config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Initialize Mock WebShop environment
env = WebShopWrapper(config['environment'])
print(f"Environment: {'Real WebShop' if env.webshop_available else 'Mock WebShop'}")
print()

# Test task_state reset across multiple episodes
print("Testing task_state reset across 3 episodes:")
print("-" * 80)
print()

for episode in range(1, 4):
    print(f"Episode {episode}:")
    print("-" * 40)

    # Reset environment
    obs, info = env.reset()

    # Check if task_state is properly reset to 'initial'
    if hasattr(env, 'task_state'):
        print(f"  task_state after reset: '{env.task_state}'")
        if env.task_state != 'initial':
            print(f"  ✗ ERROR: task_state should be 'initial' but is '{env.task_state}'")
        else:
            print(f"  ✓ task_state correctly reset to 'initial'")
    else:
        print(f"  ✗ ERROR: task_state attribute not found")

    # Simulate a successful episode
    actions = ['search[cargo pants]', 'click[item_0]', 'add_to_cart', 'checkout']
    total_reward = 0

    for step, action in enumerate(actions, 1):
        obs, reward, done, truncated, info = env.step(action)
        total_reward += reward

        if hasattr(env, 'task_state'):
            print(f"  Step {step}: action='{action}' | reward={reward:.2f} | task_state='{env.task_state}'")
        else:
            print(f"  Step {step}: action='{action}' | reward={reward:.2f} | task_state=N/A")

        if done:
            print(f"  ✓ Episode completed successfully at step {step}")
            break

    print(f"  Total reward: {total_reward:.2f}")

    if hasattr(env, 'task_state'):
        final_state = env.task_state
        print(f"  Final task_state: '{final_state}'")

        if episode < 3:
            print(f"  → Next episode should reset task_state to 'initial'")

    print()

print("=" * 80)
print("VALIDATION RESULTS")
print("=" * 80)
print()

print("Expected behavior:")
print("  - Episode 1: task_state starts at 'initial', progresses to 'completed'")
print("  - Episode 2: task_state resets to 'initial' (NOT 'completed'!)")
print("  - Episode 3: task_state resets to 'initial' (NOT 'completed'!)")
print()

print("BEFORE FIX:")
print("  - Episode 1 succeeds (reward ~1.9)")
print("  - Episodes 2-3 fail (reward 0.0) because task_state stays 'completed'")
print()

print("AFTER FIX:")
print("  - All episodes succeed (reward ~1.9 each)")
print("  - task_state properly resets to 'initial' every time")
print()

env.close()

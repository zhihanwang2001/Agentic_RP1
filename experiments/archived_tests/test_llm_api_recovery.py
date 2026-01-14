#!/usr/bin/env python3
"""
Quick test to verify LLM API recovery after recharge
Tests if LLM can generate valid subgoals
"""

import yaml
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from models.llm_planner import LLMPlanner
from env.webshop_wrapper import WebShopWrapper

def test_llm_api():
    """Test if LLM API is working properly"""
    print("\n" + "="*70)
    print("  LLM API RECOVERY TEST")
    print("="*70 + "\n")

    # Load config
    config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    # Initialize components
    print("Initializing LLM Planner and WebShop environment...")
    llm_planner = LLMPlanner(config)
    env = WebShopWrapper(config)

    # Reset environment to get a test instruction
    obs, info = env.reset()
    instruction = info.get('instruction', 'Find and purchase a product')

    print(f"\nTest Instruction: {instruction[:100]}...")
    print(f"Initial Observation: {str(obs)[:200]}...\n")

    # Test LLM subgoal generation
    print("Calling LLM to generate subgoals...")
    try:
        subgoals = llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=str(obs)[:1000],
            available_actions=['search', 'click_item_0', 'click_item_1', 'add_to_cart', 'checkout', 'back'],
            context=""
        )

        print(f"\n✅ SUCCESS! LLM API is working properly.")
        print(f"Generated {len(subgoals)} subgoals:\n")

        for i, subgoal in enumerate(subgoals[:5], 1):  # Show first 5
            print(f"  {i}. Subgoal: {subgoal.get('subgoal', 'N/A')[:80]}")
            print(f"     Action Type: {subgoal.get('action_type', 'N/A')}")
            print()

        # Check action_type diversity
        action_types = [s.get('action_type', 'unknown') for s in subgoals]
        unique_actions = set(action_types)

        print(f"Action Type Analysis:")
        print(f"  Total subgoals: {len(subgoals)}")
        print(f"  Unique action types: {len(unique_actions)}")
        print(f"  Action types: {unique_actions}")

        if len(unique_actions) >= 2:
            print(f"\n✅ GOOD: LLM generating diverse actions (not stuck in loop)")
            return True
        else:
            print(f"\n⚠️  WARNING: LLM generating repetitive actions")
            return False

    except Exception as e:
        print(f"\n❌ FAILED! LLM API call failed:")
        print(f"Error: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_llm_api()
    sys.exit(0 if success else 1)

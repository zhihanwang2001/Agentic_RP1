"""
Quick Debug Test: Examine LLM Output
Run 1 episode to see what the LLM is actually returning
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from models.llm_planner import LLMPlanner
from env.webshop_wrapper import WebShopWrapper
import yaml

def main():
    # Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    print("=" * 80)
    print("DEBUG TEST: LLM Subgoal Generation")
    print("=" * 80)

    # Initialize LLM Planner
    print("\n[1] Initializing LLM Planner...")
    planner = LLMPlanner(config)

    # Initialize Environment
    print("\n[2] Initializing WebShop Environment...")
    env = WebShopWrapper(config['environment'])

    # Reset environment
    print("\n[3] Resetting Environment...")
    obs, info = env.reset()
    instruction = info.get('instruction', 'No instruction')

    print(f"\n[4] Task Instruction:")
    print(f"    {instruction}")

    print(f"\n[5] Initial Observation (first 200 chars):")
    print(f"    {str(obs)[:200]}...")

    # Generate subgoals
    print("\n[6] Generating Subgoals (DEBUG logging should appear below):")
    print("-" * 80)

    available_actions = ['search', 'click', 'add_to_cart', 'checkout', 'back']
    subgoals = planner.generate_subgoals(
        task_instruction=instruction,
        current_state=str(obs)[:500],  # Limit state text
        available_actions=available_actions,
        context=None
    )

    print("-" * 80)
    print(f"\n[7] Final Result:")
    print(f"    Number of subgoals generated: {len(subgoals)}")

    if len(subgoals) > 0:
        print(f"\n[8] Detailed Subgoal Breakdown:")
        for i, sg in enumerate(subgoals):
            print(f"\n    Subgoal {i+1}:")
            print(f"      - Description: '{sg.get('subgoal', 'NONE')}'")
            print(f"      - Action Type: '{sg.get('action_type', 'NONE')}'")
            print(f"      - Priority: {sg.get('priority', 'NONE')}")
            print(f"      - Reasoning: '{sg.get('reasoning', 'NONE')}'")
    else:
        print("\n    ⚠️  WARNING: No subgoals generated!")

    print("\n" + "=" * 80)
    print("DEBUG TEST COMPLETED")
    print("=" * 80)

    env.close()

if __name__ == "__main__":
    main()

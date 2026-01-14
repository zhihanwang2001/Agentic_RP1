"""
Quick test to verify Claude Sonnet 4 model accessibility
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import yaml
from models.llm_planner import LLMPlanner

def test_model():
    """Test if Claude Sonnet 4 model is accessible"""

    print("=" * 60)
    print("Testing Claude Sonnet 4 Model Accessibility")
    print("=" * 60)

    # Load config
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.yaml')
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    print(f"\n✓ Config loaded")
    print(f"  Provider: {config['llm']['provider']}")
    print(f"  Model: {config['llm']['claude']['model']}")

    # Initialize planner
    try:
        planner = LLMPlanner(config)
        print(f"\n✓ LLM Planner initialized")
        print(f"  Using model: {planner.model_name}")
    except Exception as e:
        print(f"\n✗ Failed to initialize planner: {e}")
        return False

    # Test subgoal generation
    test_instruction = "I'm looking for orange cargo pants with elastic waist and pockets, priced under $50.00"
    test_state = "Search results: [item 1] Orange Cargo Pants, [item 2] Black Joggers"
    test_actions = ["search[query]", "click[item]", "click[add to cart]", "click[buy now]"]

    print(f"\n✓ Testing subgoal generation...")
    print(f"  Instruction: {test_instruction[:60]}...")

    try:
        subgoals = planner.generate_subgoals(
            task_instruction=test_instruction,
            current_state=test_state,
            available_actions=test_actions
        )

        print(f"\n✓ SUCCESS! Model is working!")
        print(f"\n  Generated {len(subgoals)} subgoals:")
        for i, sg in enumerate(subgoals, 1):
            print(f"    {i}. {sg.get('subgoal', 'N/A')} ({sg.get('action_type', 'N/A')})")

        # Check if checkout subgoal is included
        has_checkout = any('checkout' in sg.get('action_type', '').lower() for sg in subgoals)
        print(f"\n  Includes checkout: {'✓ YES' if has_checkout else '✗ NO (missing!)'}")

        return True

    except Exception as e:
        print(f"\n✗ FAILED! Model call error: {e}")
        print(f"\n  Error type: {type(e).__name__}")
        return False

if __name__ == "__main__":
    success = test_model()
    sys.exit(0 if success else 1)

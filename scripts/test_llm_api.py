"""
Test Real LLM API Integration
Tests Claude, Gemini, and GPT APIs with real task instructions
"""

import sys
from pathlib import Path
import yaml

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from models.llm_planner import LLMPlanner


def test_llm_api(provider: str):
    """
    Test LLM API with specific provider

    Args:
        provider: "claude", "gemini", or "gpt"
    """
    print("\n" + "=" * 60)
    print(f"Testing {provider.upper()} API")
    print("=" * 60)

    # Load configuration
    config_path = project_root / "config" / "config.yaml"
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    # Override provider
    config['llm']['provider'] = provider

    # Initialize LLM planner
    llm_planner = LLMPlanner(config['llm'])

    # Test task
    task_instruction = "Find a red t-shirt under $30 with good reviews"
    current_state = "You are on the home page. You can search for products."
    available_actions = ["search", "click", "add_to_cart", "checkout"]

    print(f"\nTask: {task_instruction}")
    print(f"Current State: {current_state}")
    print(f"Available Actions: {available_actions}\n")

    # Generate subgoals
    try:
        print("Calling LLM API...")
        subgoals = llm_planner.generate_subgoals(
            task_instruction=task_instruction,
            current_state=current_state,
            available_actions=available_actions
        )

        print(f"\n✓ Successfully generated {len(subgoals)} subgoals:\n")
        for i, subgoal in enumerate(subgoals, 1):
            print(f"{i}. {subgoal.get('subgoal', 'N/A')}")
            print(f"   - Action Type: {subgoal.get('action_type', 'N/A')}")
            print(f"   - Priority: {subgoal.get('priority', 'N/A')}")
            print(f"   - Reasoning: {subgoal.get('reasoning', 'N/A')[:100]}...")
            print()

        return True, subgoals

    except Exception as e:
        print(f"\n✗ API call failed: {e}")
        import traceback
        traceback.print_exc()
        return False, None


def main():
    """Test all providers"""
    print("\n" + "=" * 60)
    print("REAL LLM API INTEGRATION TEST")
    print("=" * 60)

    results = {}

    # Test each provider
    providers = ["claude", "gemini", "gpt"]

    for provider in providers:
        success, subgoals = test_llm_api(provider)
        results[provider] = success

        if not success:
            print(f"\n⚠ {provider.upper()} API test failed, but continuing...")

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    for provider, success in results.items():
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{provider.upper()}: {status}")

    print("=" * 60)

    # Overall result
    if any(results.values()):
        print("\n✓ At least one API working successfully!")
        return 0
    else:
        print("\n✗ All API tests failed")
        return 1


if __name__ == "__main__":
    exit(main())

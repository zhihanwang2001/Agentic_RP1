"""
Diagnostic Test: WebShop Action Validation
This test verifies that our Action Formatter produces actions that Real WebShop will accept

Critical Discovery:
- WebShop validates: action_arg in self.text_to_clickable.keys() (web_agent_text_env.py:107-109)
- If validation fails: returns reward=0, done=False (web_agent_text_env.py:112)
- This explains the 0% success rate!

This test will:
1. Initialize Real WebShop environment
2. Get actual available actions from WebShop's text_to_clickable
3. Test our Action Formatter output
4. Verify if formatted actions would be accepted by WebShop
"""

import sys
import os
from pathlib import Path
import yaml
import re

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import our models FIRST before adding WebShop to path
from env.webshop_wrapper import WebShopWrapper
from models.action_formatter import RealWebShopActionFormatter

# Define parse_action function (based on WebShop's implementation)
def parse_action(action_str):
    """
    Parse action string to extract action name and argument
    Based on WebShop's engine.engine.parse_action implementation

    Examples:
        'search[red t-shirt]' → ('search', 'red t-shirt')
        'click[B07XYZ123]' → ('click', 'B07XYZ123')
    """
    pattern = re.compile(r'^(\w+)\[(.+)\]$')
    match = pattern.match(action_str)
    if match:
        return match.group(1), match.group(2)
    return None, None


def main():
    print("=" * 80)
    print("  DIAGNOSTIC: WebShop Action Validation Test")
    print("  Purpose: Verify Action Formatter produces WebShop-compatible actions")
    print("=" * 80 + "\n")

    # Load config
    with open('config/config.yaml', 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    # Initialize environment
    env = WebShopWrapper(config['environment'])

    if not env.webshop_available:
        print("ERROR: Real WebShop is not available!")
        print("Please set up Real WebShop first: cd env/webshop_repo && bash setup.sh -d small")
        return 1

    print("✓ Real WebShop environment initialized\n")

    # Initialize action formatter
    formatter = RealWebShopActionFormatter(env)

    # Reset environment to get initial state
    obs, info = env.reset()
    instruction = info.get('instruction', 'Find and purchase a product')

    print(f"[TEST TASK] {instruction[:100]}...\n")

    # Get available actions from Real WebShop
    print("[STEP 1] Getting available actions from Real WebShop...")
    available_actions = env.get_available_actions()

    print(f"Available actions type: {type(available_actions)}")

    if isinstance(available_actions, dict):
        has_search = available_actions.get('has_search_bar', False)
        clickables = available_actions.get('clickables', [])
        print(f"  - Has search bar: {has_search}")
        print(f"  - Number of clickables: {len(clickables)}")
        print(f"  - Clickables (first 10): {clickables[:10]}")
    else:
        clickables = available_actions if isinstance(available_actions, list) else []
        print(f"  - Available actions: {clickables[:10]}")

    # Test different action types
    print("\n" + "=" * 80)
    print("[STEP 2] Testing Action Formatter Output")
    print("=" * 80 + "\n")

    test_cases = [
        {
            'name': 'Search Action',
            'abstract_action': 'search',
            'subgoal': {'subgoal': 'Search for red cotton t-shirt', 'action_type': 'search'},
            'context': {'instruction': instruction}
        },
        {
            'name': 'Click Item 0',
            'abstract_action': 'click_item_0',
            'subgoal': {'subgoal': 'Click on first product', 'action_type': 'click'},
            'context': {}
        },
        {
            'name': 'Add to Cart',
            'abstract_action': 'add_to_cart',
            'subgoal': {'subgoal': 'Add product to cart', 'action_type': 'add_to_cart'},
            'context': {}
        },
        {
            'name': 'Checkout',
            'abstract_action': 'checkout',
            'subgoal': {'subgoal': 'Complete purchase', 'action_type': 'checkout'},
            'context': {}
        },
        {
            'name': 'Back',
            'abstract_action': 'back',
            'subgoal': {'subgoal': 'Go back to previous page', 'action_type': 'back'},
            'context': {}
        }
    ]

    results = []

    for i, test in enumerate(test_cases, 1):
        print(f"TEST {i}: {test['name']}")
        print("-" * 80)

        # Format action
        formatted_action = formatter.format_action(
            abstract_action=test['abstract_action'],
            subgoal=test['subgoal'],
            current_obs=str(obs)[:200],
            context=test['context']
        )

        # Parse action (simulate what WebShop does)
        action_name, action_arg = parse_action(formatted_action)

        print(f"  Abstract action: '{test['abstract_action']}'")
        print(f"  Formatted action: '{formatted_action}'")
        print(f"  Parsed: action_name='{action_name}', action_arg='{action_arg}'")

        # Check if action would be accepted by WebShop
        if action_name == 'search':
            would_accept = action_arg is not None and action_arg != ''
            reason = "Search query present" if would_accept else "Empty search query"
        elif action_name == 'click':
            if action_arg is None:
                would_accept = False
                reason = "action_arg is None"
            else:
                # WebShop lowercases action_arg (line 102 in web_agent_text_env.py)
                action_arg_lower = action_arg.lower()
                # Check if it's in clickables
                would_accept = action_arg_lower in clickables
                if would_accept:
                    reason = f"'{action_arg_lower}' found in clickables"
                else:
                    reason = f"'{action_arg_lower}' NOT in clickables"
                    # Show similar matches
                    similar = [c for c in clickables if action_arg_lower in c or c in action_arg_lower]
                    if similar:
                        reason += f" (similar: {similar[:3]})"
        else:
            would_accept = False
            reason = f"Unknown action_name: {action_name}"

        status = "✓ ACCEPT" if would_accept else "✗ REJECT"

        print(f"  WebShop validation: {status}")
        print(f"  Reason: {reason}")
        print()

        results.append({
            'test': test['name'],
            'formatted': formatted_action,
            'would_accept': would_accept,
            'reason': reason
        })

    # Summary
    print("=" * 80)
    print("[VALIDATION SUMMARY]")
    print("=" * 80)

    accepted = sum(1 for r in results if r['would_accept'])
    total = len(results)

    print(f"\nActions that would be accepted by WebShop: {accepted}/{total}\n")

    for r in results:
        status = "✓" if r['would_accept'] else "✗"
        print(f"  {status} {r['test']:<20} → {r['formatted']:<30} ({r['reason']})")

    print("\n" + "=" * 80)

    # Diagnosis
    if accepted == total:
        print("✓ DIAGNOSIS: Action Formatter is working correctly!")
        print("  All formatted actions would be accepted by Real WebShop.")
        print("  Problem must be elsewhere in the execution loop.")
    elif accepted == 0:
        print("✗ DIAGNOSIS: Action Formatter has critical issues!")
        print("  NO formatted actions would be accepted by Real WebShop.")
        print("  This explains the 0% success rate.")
    else:
        print("⚠ DIAGNOSIS: Action Formatter has partial issues!")
        print(f"  Only {accepted}/{total} actions would be accepted.")
        print("  Need to fix formatting for rejected actions.")

    print("=" * 80 + "\n")

    env.close()

    return 0 if accepted > 0 else 1


if __name__ == "__main__":
    exit(main())

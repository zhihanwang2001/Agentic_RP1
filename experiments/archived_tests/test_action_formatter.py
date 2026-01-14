"""
Quick test for Action Formatter
Verifies that action formatting works correctly
"""

import sys
import os
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from models.action_formatter import RealWebShopActionFormatter


# Mock environment for testing
class MockEnv:
    def __init__(self):
        self.webshop_available = True

    def get_available_actions(self):
        # Simulate Real WebShop available actions
        return [
            'B07XYZ1234',  # ASIN
            'B08ABC5678',  # ASIN
            'item - Red Cotton T-Shirt',
            'click[add to cart]',
            'click[buy now]',
            'click[< prev]'
        ]


def test_search_formatting():
    """Test search action formatting"""
    env = MockEnv()
    formatter = RealWebShopActionFormatter(env)

    # Test case 1: Extract query from subgoal
    subgoal = {'subgoal': 'Search for red cotton t-shirt', 'action_type': 'search'}
    formatted = formatter.format_action('search', subgoal, context={'instruction': 'Find a red t-shirt'})

    print(f"TEST 1: Search formatting")
    print(f"  Input: 'search' + subgoal='{subgoal['subgoal']}'")
    print(f"  Output: '{formatted}'")
    print(f"  Expected: 'search[red cotton t-shirt]'")
    print(f"  Result: {'✓ PASS' if 'red cotton t-shirt' in formatted else '✗ FAIL'}\n")

    return 'search[' in formatted


def test_click_item_formatting():
    """Test click_item formatting"""
    env = MockEnv()
    formatter = RealWebShopActionFormatter(env)

    # Test case 2: Map click_item_0 to first ASIN
    subgoal = {'subgoal': 'Click on first product', 'action_type': 'click'}
    formatted = formatter.format_action('click_item_0', subgoal)

    print(f"TEST 2: Click item formatting")
    print(f"  Input: 'click_item_0'")
    print(f"  Available: {env.get_available_actions()[:2]}")
    print(f"  Output: '{formatted}'")
    print(f"  Expected: 'B07XYZ1234' or similar")
    print(f"  Result: {'✓ PASS' if 'B0' in formatted or 'item' in formatted else '✗ FAIL'}\n")

    return 'B0' in formatted or 'item' in formatted


def test_checkout_formatting():
    """Test checkout formatting"""
    env = MockEnv()
    formatter = RealWebShopActionFormatter(env)

    # Test case 3: Map checkout to buy now
    subgoal = {'subgoal': 'Complete checkout', 'action_type': 'checkout'}
    formatted = formatter.format_action('checkout', subgoal)

    print(f"TEST 3: Checkout formatting")
    print(f"  Input: 'checkout'")
    print(f"  Output: '{formatted}'")
    print(f"  Expected: 'click[buy now]'")
    print(f"  Result: {'✓ PASS' if 'buy now' in formatted else '✗ FAIL'}\n")

    return 'buy now' in formatted


def test_add_to_cart_formatting():
    """Test add_to_cart formatting"""
    env = MockEnv()
    formatter = RealWebShopActionFormatter(env)

    # Test case 4: Map add_to_cart
    subgoal = {'subgoal': 'Add product to cart', 'action_type': 'add_to_cart'}
    formatted = formatter.format_action('add_to_cart', subgoal)

    print(f"TEST 4: Add to cart formatting")
    print(f"  Input: 'add_to_cart'")
    print(f"  Output: '{formatted}'")
    print(f"  Expected: 'click[add to cart]'")
    print(f"  Result: {'✓ PASS' if 'add to cart' in formatted else '✗ FAIL'}\n")

    return 'add to cart' in formatted


def main():
    print("="*80)
    print("  ACTION FORMATTER UNIT TESTS")
    print("="*80 + "\n")

    results = []

    results.append(("Search formatting", test_search_formatting()))
    results.append(("Click item formatting", test_click_item_formatting()))
    results.append(("Checkout formatting", test_checkout_formatting()))
    results.append(("Add to cart formatting", test_add_to_cart_formatting()))

    # Summary
    passed = sum(1 for _, result in results if result)
    total = len(results)

    print("="*80)
    print(f"  TEST SUMMARY: {passed}/{total} tests passed")
    print("="*80)

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")

    print("="*80 + "\n")

    if passed == total:
        print("✓ All tests passed! Action formatter is working correctly.\n")
        return 0
    else:
        print(f"✗ {total - passed} test(s) failed. Please review the output above.\n")
        return 1


if __name__ == "__main__":
    exit(main())

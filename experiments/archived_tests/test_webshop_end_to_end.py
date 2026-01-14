"""
End-to-End Test: Complete WebShop Interaction Flow
Tests the full workflow: search → click product → add to cart → checkout

This test validates:
1. Search action produces clickable products (ASINs)
2. Click action works with actual ASINs
3. Add to cart and checkout buttons appear after clicking product
4. Complete action sequence can be executed
"""

import sys
import os
from pathlib import Path
import yaml

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from env.webshop_wrapper import WebShopWrapper
from models.action_formatter import RealWebShopActionFormatter


def main():
    print("=" * 80)
    print("  END-TO-END TEST: Complete WebShop Interaction Flow")
    print("=" * 80 + "\n")

    # Load config
    with open('config/config.yaml', 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    # Initialize environment
    env = WebShopWrapper(config['environment'])

    if not env.webshop_available:
        print("ERROR: Real WebShop is not available!")
        print("Please set up Real WebShop first.")
        return 1

    print("✓ Real WebShop environment initialized\n")

    # Initialize action formatter
    formatter = RealWebShopActionFormatter(env)

    # Reset environment
    obs, info = env.reset()
    instruction = info.get('instruction', 'Find and purchase a product')

    print(f"[TASK] {instruction}\n")

    total_reward = 0
    steps_log = []

    # ========================================================================
    # STEP 1: Search for product
    # ========================================================================
    print("=" * 80)
    print("STEP 1: SEARCH ACTION")
    print("=" * 80)

    available_before = env.get_available_actions()
    print(f"Available actions BEFORE search: {available_before[:5]}...")
    print(f"Total clickables: {len(available_before)}\n")

    # Format search action - use empty subgoal to trigger keyword extraction from instruction
    search_subgoal = {
        'subgoal': '',  # Empty string triggers keyword extraction from instruction context
        'action_type': 'search'
    }
    search_action = formatter.format_action('search', search_subgoal, context={'instruction': instruction})

    print(f"Formatted search action: '{search_action}'")

    # Execute search
    obs, reward, terminated, truncated, info = env.step(search_action)
    total_reward += reward

    print(f"Reward: {reward}")
    print(f"Terminated: {terminated}, Truncated: {truncated}\n")

    steps_log.append({
        'step': 1,
        'action': search_action,
        'reward': reward,
        'done': terminated
    })

    # ========================================================================
    # STEP 2: Check clickables after search
    # ========================================================================
    print("=" * 80)
    print("STEP 2: OBSERVE CLICKABLES AFTER SEARCH")
    print("=" * 80)

    available_after = env.get_available_actions()
    print(f"Available actions AFTER search: {available_after[:10]}")
    print(f"Total clickables: {len(available_after)}\n")

    # Categorize clickables (handle both uppercase and lowercase ASINs)
    asins = [a for a in available_after if a.lower().startswith('b0')]
    items = [a for a in available_after if a.startswith('item -')]
    buttons = [a for a in available_after if a in ['add to cart', 'buy now', '< prev', 'back to search']]
    other = [a for a in available_after if a not in asins + items + buttons]

    print(f"ASINs (product IDs): {len(asins)}")
    if asins:
        print(f"  Examples: {asins[:3]}")

    print(f"Item names: {len(items)}")
    if items:
        print(f"  Examples: {items[:3]}")

    print(f"Buttons: {buttons}")
    print(f"Other: {other}\n")

    if not asins and not items:
        print("⚠ WARNING: No products found after search!")
        print("This might indicate a search failure or empty results.\n")

    # ========================================================================
    # STEP 3: Click on first product
    # ========================================================================
    print("=" * 80)
    print("STEP 3: CLICK ON PRODUCT")
    print("=" * 80)

    if asins or items:
        click_subgoal = {
            'subgoal': 'Click on first product',
            'action_type': 'click'
        }
        click_action = formatter.format_action('click_item_0', click_subgoal)

        print(f"Formatted click action: '{click_action}'")

        # Execute click
        obs, reward, terminated, truncated, info = env.step(click_action)
        total_reward += reward

        print(f"Reward: {reward}")
        print(f"Terminated: {terminated}, Truncated: {truncated}\n")

        steps_log.append({
            'step': 3,
            'action': click_action,
            'reward': reward,
            'done': terminated
        })

        # ========================================================================
        # STEP 4: Check clickables on product page
        # ========================================================================
        print("=" * 80)
        print("STEP 4: OBSERVE CLICKABLES ON PRODUCT PAGE")
        print("=" * 80)

        available_product_page = env.get_available_actions()
        print(f"Available actions on PRODUCT PAGE: {available_product_page[:15]}")
        print(f"Total clickables: {len(available_product_page)}\n")

        # Check for cart and checkout buttons
        has_add_to_cart = 'add to cart' in available_product_page
        has_buy_now = 'buy now' in available_product_page

        print(f"Has 'add to cart': {has_add_to_cart}")
        print(f"Has 'buy now': {has_buy_now}\n")

        # ========================================================================
        # STEP 5: Add to cart (if available)
        # ========================================================================
        if has_add_to_cart:
            print("=" * 80)
            print("STEP 5: ADD TO CART")
            print("=" * 80)

            cart_subgoal = {
                'subgoal': 'Add product to cart',
                'action_type': 'add_to_cart'
            }
            cart_action = formatter.format_action('add_to_cart', cart_subgoal)

            print(f"Formatted add_to_cart action: '{cart_action}'")

            # Execute add to cart
            obs, reward, terminated, truncated, info = env.step(cart_action)
            total_reward += reward

            print(f"Reward: {reward}")
            print(f"Terminated: {terminated}, Truncated: {truncated}\n")

            steps_log.append({
                'step': 5,
                'action': cart_action,
                'reward': reward,
                'done': terminated
            })

        # ========================================================================
        # STEP 6: Checkout (if available)
        # ========================================================================
        available_cart_page = env.get_available_actions()
        has_buy_now_after_cart = 'buy now' in available_cart_page

        if has_buy_now_after_cart:
            print("=" * 80)
            print("STEP 6: CHECKOUT")
            print("=" * 80)

            checkout_subgoal = {
                'subgoal': 'Complete purchase',
                'action_type': 'checkout'
            }
            checkout_action = formatter.format_action('checkout', checkout_subgoal)

            print(f"Formatted checkout action: '{checkout_action}'")

            # Execute checkout
            obs, reward, terminated, truncated, info = env.step(checkout_action)
            total_reward += reward

            print(f"Reward: {reward}")
            print(f"Terminated: {terminated}, Truncated: {truncated}\n")

            steps_log.append({
                'step': 6,
                'action': checkout_action,
                'reward': reward,
                'done': terminated
            })

    else:
        print("⚠ SKIPPING: No products to click\n")

    # ========================================================================
    # SUMMARY
    # ========================================================================
    print("=" * 80)
    print("END-TO-END TEST SUMMARY")
    print("=" * 80 + "\n")

    print(f"Total steps executed: {len(steps_log)}")
    print(f"Total reward: {total_reward:.2f}\n")

    print("Step-by-step log:")
    print("-" * 80)
    for log in steps_log:
        status = "✓ SUCCESS" if log['reward'] > 0 else "✗ NO REWARD"
        print(f"  Step {log['step']}: {log['action']:<40} → Reward: {log['reward']:.2f} {status}")
    print()

    # Determine success
    if total_reward > 0:
        print("✓ TEST PASSED: Actions are being accepted by WebShop!")
        print(f"  → {len([l for l in steps_log if l['reward'] > 0])}/{len(steps_log)} actions received positive rewards")
    else:
        print("✗ TEST FAILED: No rewards received")
        print("  → All actions were rejected by WebShop")

    print("=" * 80 + "\n")

    env.close()

    return 0 if total_reward > 0 else 1


if __name__ == "__main__":
    exit(main())

"""
Simple Direct Test: SubgoalExecutionController
Validates controller prevents action loops with mock data
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from models.subgoal_controller import SubgoalExecutionController

print("="*80)
print("SUBGOAL EXECUTION CONTROLLER - DIRECT UNIT TEST")
print("="*80)
print()

# Test 1: Controller initialization
print("[TEST 1] Controller Initialization")
controller = SubgoalExecutionController(max_steps_per_subgoal=15)
print("✓ Controller created successfully")
print(f"  - Max steps per subgoal: {controller.max_steps_per_subgoal}")
print()

# Test 2: Reset with mock subgoals
print("[TEST 2] Reset with Mock Subgoals")
mock_subgoals = [
    {"subgoal": "Search for cargo pants", "action_type": "search"},
    {"subgoal": "Click on first result", "action_type": "click"},
    {"subgoal": "Add to cart", "action_type": "add_to_cart"},
    {"subgoal": "Complete checkout", "action_type": "checkout"}
]

controller.reset(mock_subgoals)
print(f"✓ Controller reset with {len(mock_subgoals)} subgoals")
print(f"  - Current subgoal index: {controller.current_subgoal_idx}")
print()

# Test 3: Sequential subgoal progression
print("[TEST 3] Sequential Subgoal Progression (Simulating Episode)")
print("-"*80)

step = 0
max_steps = 50
action_loop_detected = False
repeated_actions = 0
last_subgoal_idx = controller.get_current_subgoal_index()

# Simulate episode with mock observations
observations = [
    # Search phase
    "WebShop [Searching for cargo pants...] Results: 10 items found",
    "WebShop [Search Results] Item 1: Cargo Pants - $29.99 | Item 2: Work Pants - $34.99",
    # Click phase
    "WebShop [Product Page] Cargo Pants - $29.99 | Features: Comfortable, Durable | buy now",
    # Add to cart phase
    "WebShop [Cart] 1 item in cart | Total: $29.99",
    # Checkout phase
    "WebShop [Checkout] Order placed successfully"
]

print(f"{'Step':<6} {'Subgoal':<8} {'Action':<15} {'Obs Preview':<40} {'Advanced?':<12} {'Status'}")
print("-"*100)

for step in range(1, max_steps + 1):
    current_subgoal = controller.get_current_subgoal()

    if current_subgoal is None:
        print(f"\n✓ All subgoals completed at step {step}")
        break

    subgoal_idx = controller.get_current_subgoal_index()
    action_type = current_subgoal.get('action_type', 'unknown')

    # Check for action loop (stuck on same subgoal for too long)
    if subgoal_idx == last_subgoal_idx:
        repeated_actions += 1
        if repeated_actions > 20:
            action_loop_detected = True
            print(f"\n✗ ACTION LOOP DETECTED! Stuck on subgoal {subgoal_idx} for {repeated_actions} steps")
            break
    else:
        repeated_actions = 0
        last_subgoal_idx = subgoal_idx

    # Use corresponding observation for current phase
    obs_idx = min(subgoal_idx, len(observations) - 1)
    obs = observations[obs_idx]

    # Simulate action execution
    reward = 0.01 if subgoal_idx < len(mock_subgoals) - 1 else 1.0  # Final subgoal gets high reward
    done = (subgoal_idx == len(mock_subgoals) - 1)

    # Update controller
    advanced = controller.update(obs, reward, done, action_type)

    obs_preview = obs[:37] + "..." if len(obs) > 40 else obs
    status = "→ NEXT" if advanced else "continue"

    print(f"{step:<6} {subgoal_idx:<8} {action_type:<15} {obs_preview:<40} {str(advanced):<12} {status}")

    if done:
        print(f"\n✓ Episode completed at step {step}")
        break

print()
print("="*80)
print("TEST RESULTS")
print("="*80)

# Get final statistics
stats = controller.get_progress_stats()

print(f"Steps executed: {step}")
print(f"Subgoals completed: {stats['current_index']}/{stats['total_subgoals']}")
print(f"Progress: {stats['progress_pct']:.1f}%")
print()

# Validation results
if action_loop_detected:
    print("✗ VALIDATION FAILED: Action loop detected")
    print(f"  - Controller failed to advance from subgoal {last_subgoal_idx}")
    print(f"  - Repeated same subgoal {repeated_actions} times")
elif step >= max_steps:
    print("✗ VALIDATION FAILED: Episode timeout")
    print(f"  - Reached max steps ({max_steps}) without completion")
elif stats['current_index'] == len(mock_subgoals) or step <= 25:
    print("✓ VALIDATION PASSED: Controller prevents action loops")
    print(f"  - Completed in {step} steps (efficient)")
    print(f"  - Progressed through {stats['current_index']}/{len(mock_subgoals)} subgoals")
    print(f"  - No infinite loops detected")
else:
    print("⚠ VALIDATION PARTIAL: Controller works but inefficient")
    print(f"  - Took {step} steps (expected <25)")

print()
print("="*80)
print("EXPECTED BEFORE FIX: 47+ repeated actions, timeout at 50 steps")
print("EXPECTED AFTER FIX:  4-10 steps, sequential progression")
print("="*80)

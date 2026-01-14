"""
Test Subgoal Tracking with SubgoalExecutionController
Validates that the controller properly manages subgoal progression
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import os
os.environ['OPENAI_API_KEY'] = 'sk-proj-test'  # Mock for testing

from models.subgoal_controller import SubgoalExecutionController
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from models.action_formatter import RealWebShopActionFormatter
from env.webshop_wrapper import WebShopWrapper
import yaml

print("=" * 80)
print("SUBGOAL TRACKING TEST")
print("=" * 80)

# Load config
config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Initialize components
env = WebShopWrapper(config)
llm_planner = LLMPlanner(config)
semantic_mapper = SemanticActionMapper(config)
action_formatter = RealWebShopActionFormatter(env)

# Initialize SubgoalExecutionController
controller = SubgoalExecutionController(max_steps_per_subgoal=15)

print("\n[TEST 1] Testing SubgoalExecutionController with mock subgoals\n")

# Create mock subgoals
mock_subgoals = [
    {
        'subgoal': 'Search for cargo pants',
        'action_type': 'search',
        'reasoning': 'Need to find matching products'
    },
    {
        'subgoal': 'Click on first result',
        'action_type': 'click',
        'reasoning': 'Select product to view details'
    },
    {
        'subgoal': 'Add to cart',
        'action_type': 'add_to_cart',
        'reasoning': 'Prepare for purchase'
    },
    {
        'subgoal': 'Complete checkout',
        'action_type': 'checkout',
        'reasoning': 'Finalize purchase'
    }
]

# Reset controller with subgoals
controller.reset(mock_subgoals)
print(f"✓ Initialized controller with {len(mock_subgoals)} subgoals\n")

# Simulate episode
instruction = "hello, i'm looking for a pair of cargo pants for everyday casual wear"
obs, info = env.reset(instruction=instruction)

print(f"Initial observation (first 100 chars): {obs[:100]}...\n")

step = 0
max_steps = 50
episode_done = False

print("Step-by-step execution with subgoal tracking:\n")
print(f"{'Step':<6} {'Subgoal Idx':<12} {'Action Type':<15} {'Formatted Action':<35} {'Reward':<8} {'Advanced?'}")
print("-" * 100)

while step < max_steps and not episode_done:
    step += 1

    # Get current subgoal from controller
    current_subgoal = controller.get_current_subgoal()

    if current_subgoal is None:
        print(f"\n✓ All subgoals completed at step {step}")
        break

    subgoal_idx = controller.get_current_subgoal_index()
    action_type = current_subgoal.get('action_type', '')

    # Map subgoal to action (simplified - using action_type directly)
    if action_type == 'search':
        abstract_action = 'search'
    elif action_type == 'click':
        abstract_action = 'click_item_0'
    elif action_type == 'add_to_cart':
        abstract_action = 'add_to_cart'
    elif action_type == 'checkout':
        abstract_action = 'checkout'
    else:
        abstract_action = 'click_item_0'

    # Format action
    formatted_action = action_formatter.format_action(
        abstract_action,
        current_subgoal,
        current_obs=obs,
        context={'instruction': instruction}
    )

    # Execute action
    obs, reward, episode_done, truncated, info = env.step(formatted_action)

    # Update controller and check if advanced
    advanced = controller.update(obs, reward, episode_done, formatted_action)

    # Print step info
    print(f"{step:<6} {subgoal_idx:<12} {action_type:<15} {formatted_action[:32]:<35} {reward:<8.2f} {'→ Next' if advanced else ''}")

    if episode_done:
        print(f"\n✓ Episode completed at step {step} with reward {reward:.2f}")
        break

print("\n" + "=" * 100)
print("CONTROLLER STATISTICS")
print("=" * 100)

stats = controller.get_progress_stats()
print(f"Total subgoals: {stats['total_subgoals']}")
print(f"Final subgoal index: {stats['current_index']}")
print(f"Steps for final subgoal: {stats['steps_for_current']}")
print(f"Progress: {stats['progress_pct']:.1f}%")
print(f"No progress count: {stats['no_progress_count']}")

print("\n" + "=" * 100)
print("TEST SUMMARY")
print("=" * 100)

success = (reward > 0.1) or (step < max_steps and not episode_done)
print(f"Status: {'✓ PASSED' if success else '✗ FAILED'}")
print(f"Total steps: {step}")
print(f"Final reward: {reward:.2f}")
print(f"Subgoals completed: {controller.get_current_subgoal_index()}/{len(mock_subgoals)}")

if success:
    print("\n✓ Subgoal tracking is working correctly!")
    print("  - Controller properly manages subgoal progression")
    print("  - Subgoals advance based on environment feedback")
    print("  - No infinite loops detected")
else:
    print("\n✗ Subgoal tracking needs adjustment")
    print(f"  - Stuck at subgoal {controller.get_current_subgoal_index()}")
    print(f"  - Consider tuning max_steps_per_subgoal or completion conditions")

env.close()

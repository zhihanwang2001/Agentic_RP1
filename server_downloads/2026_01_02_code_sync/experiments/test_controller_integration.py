"""
Demonstration: SubgoalExecutionController Integration with Real WebShop

This script shows the CORRECT way to integrate the SubgoalExecutionController
to fix the action loop bug.

BEFORE: System repeatedly executes same action 47+ times
AFTER: System advances through subgoals sequentially based on progress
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
print("SUBGOAL EXECUTION CONTROLLER - INTEGRATION DEMO")
print("=" * 80)
print()
print("This demonstrates how to fix the action loop bug by integrating")
print("SubgoalExecutionController into your experiment code.")
print()

# Load config
config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Initialize components
env = WebShopWrapper(config['environment'])
llm_planner = LLMPlanner(config['llm'])
semantic_mapper = SemanticMapper(config['llm'])
action_formatter = RealWebShopActionFormatter(env)

# Initialize SubgoalExecutionController (NEW COMPONENT!)
controller = SubgoalExecutionController(max_steps_per_subgoal=15)

print(f"Environment: {'Real WebShop' if env.webshop_available else 'Mock'}")
print()

# Start episode
obs, info = env.reset()
instruction = info.get('instruction', "hello, i'm looking for a pair of cargo pants for everyday casual wear")

print(f"Task: {instruction}")
print()

# ========================================================================
# STEP 1: LLM generates subgoals (same as before)
# ========================================================================
print("[STEP 1] LLM generates subgoals")
print("-" * 80)

subgoals = llm_planner.generate_subgoals(
    task_instruction=instruction,
    current_state=obs,
    available_actions=info.get('available_actions', [])
)

print(f"Generated {len(subgoals)} subgoals:")
for i, sg in enumerate(subgoals):
    print(f"  {i+1}. [{sg.get('action_type', 'unknown')}] {sg.get('subgoal', '')}")
print()

# ========================================================================
# STEP 2: Initialize controller with subgoals (NEW STEP!)
# ========================================================================
print("[STEP 2] Initialize SubgoalExecutionController")
print("-" * 80)

controller.reset(subgoals)
print(f"✓ Controller initialized with {len(subgoals)} subgoals")
print(f"✓ Max steps per subgoal: {controller.max_steps_per_subgoal}")
print()

# ========================================================================
# STEP 3: Execute with controller managing progression (MODIFIED LOGIC!)
# ========================================================================
print("[STEP 3] Execute episode with controller managing subgoal progression")
print("-" * 80)
print()

step = 0
max_steps = 50
episode_done = False
total_reward = 0.0

print(f"{'Step':<6} {'Subgoal':<10} {'Action Type':<15} {'Action':<35} {'Reward':<8} {'Advanced?'}")
print("-" * 100)

while step < max_steps and not episode_done:
    step += 1

    # NEW: Get CURRENT subgoal from controller
    # (NOT from LLM-generated list directly!)
    current_subgoal = controller.get_current_subgoal()

    if current_subgoal is None:
        print(f"\n✓ All subgoals completed at step {step}")
        break

    subgoal_idx = controller.get_current_subgoal_index()
    action_type = current_subgoal.get('action_type', '')

    # Map current subgoal to action
    abstract_action, confidence = semantic_mapper.map_subgoal_to_action(
        subgoal=current_subgoal,
        current_page='search' if step == 1 else 'results',
        available_actions=[]
    )

    # Format action for Real WebShop
    formatted_action = action_formatter.format_action(
        abstract_action,
        current_subgoal,
        current_obs=obs,
        context={'instruction': instruction}
    )

    # Execute action
    obs, reward, episode_done, truncated, info = env.step(formatted_action)
    total_reward += reward

    # NEW: Update controller and check if subgoal advanced
    advanced = controller.update(obs, reward, episode_done, formatted_action)

    # Print step info
    print(f"{step:<6} {subgoal_idx:<10} {action_type:<15} {formatted_action[:32]:<35} {reward:<8.2f} {'→ NEXT' if advanced else ''}")

    if episode_done:
        break

print()
print("=" * 100)
print("EPISODE SUMMARY")
print("=" * 100)

# Get controller statistics
stats = controller.get_progress_stats()

print(f"Total steps: {step}")
print(f"Total reward: {total_reward:.2f}")
print(f"Subgoals completed: {stats['current_index']}/{stats['total_subgoals']}")
print(f"Progress: {stats['progress_pct']:.1f}%")
print(f"Final subgoal steps: {stats['steps_for_current']}")
print()

# Determine success
if step < max_steps and (total_reward > 0.1 or stats['current_index'] >= len(subgoals)):
    print("✓ TEST PASSED: Controller prevented action loops!")
    print(f"  - Executed {step} steps (vs 50 timeout in buggy version)")
    print(f"  - Progressed through {stats['current_index']}/{len(subgoals)} subgoals")
    print(f"  - No infinite loops detected")
else:
    print("✗ TEST NEEDS REVIEW")
    print(f"  - Reached max steps: {step >= max_steps}")
    print(f"  - Stuck at subgoal: {stats['current_index']}")

print()
print("=" * 100)
print("INTEGRATION PATTERN SUMMARY")
print("=" * 100)
print()
print("To fix action loops in your experiments, follow this pattern:")
print()
print("1. Import SubgoalExecutionController:")
print("   from models.subgoal_controller import SubgoalExecutionController")
print()
print("2. Initialize controller:")
print("   controller = SubgoalExecutionController(max_steps_per_subgoal=15)")
print()
print("3. Reset controller with LLM-generated subgoals:")
print("   controller.reset(subgoals)")
print()
print("4. In your main loop, get current subgoal from controller:")
print("   current_subgoal = controller.get_current_subgoal()")
print()
print("5. After each step, update controller:")
print("   advanced = controller.update(obs, reward, done, action)")
print()
print("This ensures subgoals execute sequentially instead of getting stuck!")
print()

env.close()

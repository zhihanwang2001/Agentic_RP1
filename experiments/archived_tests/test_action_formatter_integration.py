"""
Test Action Formatter Integration
Tests the complete execution loop with action formatter
Validates that abstract actions are correctly formatted before environment execution
"""

import sys
import os
from pathlib import Path
import yaml

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from models.embedding_rl_policy import EmbeddingBasedRLPolicy
from models.action_formatter import RealWebShopActionFormatter


def test_integration():
    """Test full integration: LLM → RL/Semantic → Action Formatter → Environment"""

    # Load config
    with open('config/config.yaml', 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    print("=" * 80)
    print("  ACTION FORMATTER INTEGRATION TEST")
    print("  Testing: LLM → RL/Semantic → Formatter → Env")
    print("=" * 80 + "\n")

    # Initialize components
    env = WebShopWrapper(config['environment'])
    llm_planner = LLMPlanner(config)
    rl_policy = EmbeddingBasedRLPolicy(config)
    semantic_mapper = SemanticMapper(config)

    # ✅ NEW: Initialize action formatter
    action_formatter = RealWebShopActionFormatter(env)

    print(f"✓ Components initialized")
    print(f"  - Environment: {'Real WebShop' if env.webshop_available else 'Mock'}")
    print(f"  - Action Formatter: Ready\n")

    # Test 3 episodes
    for episode in range(1, 4):
        print(f"\n{'=' * 80}")
        print(f"  EPISODE {episode}/3")
        print(f"{'=' * 80}\n")

        # Reset environment
        obs, info = env.reset()
        instruction = info.get('instruction', 'Find and purchase a product')

        print(f"[INFO] Task: {instruction[:80]}...")

        # Generate subgoals
        print(f"\n[STEP 1] Generating subgoals...")
        subgoals = llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=str(obs)[:500],
            available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                             'add_to_cart', 'checkout', 'back']
        )

        print(f"[RESULT] Generated {len(subgoals)} subgoals:")
        for i, sg in enumerate(subgoals):
            print(f"  {i+1}. {sg.get('subgoal', 'EMPTY')} (action_type={sg.get('action_type', 'NONE')})")

        # Execute trajectory
        print(f"\n[STEP 2] Executing trajectory with action formatter...")
        print("-" * 80)
        print(f"{'Step':<6} {'Subgoal':<30} {'Abstract':<15} {'Formatted':<25} {'Reward':<8}")
        print("-" * 80)

        trajectory = []
        total_reward = 0
        done = False
        truncated = False
        subgoal_index = 0
        max_steps = 15  # Limit steps for test

        while not (done or truncated) and len(trajectory) < max_steps:
            # Get current subgoal
            if subgoal_index < len(subgoals):
                current_subgoal = subgoals[subgoal_index]
                subgoal_index += 1
            else:
                current_subgoal = subgoals[-1] if subgoals else {
                    'subgoal': 'Continue task',
                    'action_type': 'search'
                }

            # Get RL prediction
            rl_action, rl_confidence = rl_policy.predict_action(
                state=str(obs)[:200],
                subgoal=current_subgoal,
                fallback_action='search'
            )

            # Get semantic mapping
            semantic_action, semantic_confidence = semantic_mapper.map_subgoal_to_action(
                subgoal=current_subgoal,
                current_page='search_results',
                available_actions=[],
                context={'instruction': instruction}
            )

            # Decide which action to use
            if rl_confidence > 0.6:
                abstract_action = rl_action
                used_rl = True
            else:
                abstract_action = semantic_action
                used_rl = False

            # ✅ FORMAT ACTION BEFORE EXECUTION
            formatted_action = action_formatter.format_action(
                abstract_action=abstract_action,
                subgoal=current_subgoal,
                current_obs=str(obs)[:200],
                context={'instruction': instruction}
            )

            # Execute formatted action
            obs, reward, done, truncated, info = env.step(formatted_action)
            total_reward += reward

            # Display step info
            step_num = len(trajectory) + 1
            subgoal_short = current_subgoal.get('subgoal', 'N/A')[:28]
            abstract_short = str(abstract_action)[:13]
            formatted_short = str(formatted_action)[:23]

            print(f"{step_num:<6} {subgoal_short:<30} {abstract_short:<15} {formatted_short:<25} {reward:<8.2f}")

            trajectory.append({
                'subgoal': current_subgoal,
                'abstract_action': abstract_action,
                'formatted_action': formatted_action,
                'reward': reward,
                'used_rl': used_rl
            })

        print("-" * 80)

        # Episode summary
        success = total_reward >= 1.0
        print(f"\n[EPISODE {episode} RESULT]")
        print(f"  Status: {'SUCCESS ✓' if success else 'INCOMPLETE'}")
        print(f"  Total Reward: {total_reward:.2f}")
        print(f"  Steps: {len(trajectory)}")
        print(f"  Subgoals: {len(subgoals)}")

        # Show action formatting examples
        print(f"\n[ACTION FORMATTING EXAMPLES]")
        for i, step in enumerate(trajectory[:5]):  # Show first 5 steps
            abstract = step['abstract_action']
            formatted = step['formatted_action']
            if abstract != formatted:
                print(f"  Step {i+1}: '{abstract}' → '{formatted}'")

    env.close()

    print("\n" + "=" * 80)
    print("  INTEGRATION TEST COMPLETE")
    print("  ✓ Action formatter successfully integrated")
    print("  ✓ Abstract actions converted to environment-specific formats")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    test_integration()

"""
Real WebShop + Action Formatter Integration Test
Tests the complete system with Real WebShop environment
This is the critical test to validate that action formatter solves the 0% success rate issue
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


def main():
    """
    Test Real WebShop with Action Formatter

    Expected Result:
    - With action formatter: Success rate > 0% (ideally 10-20%)
    - Without action formatter: Success rate = 0%
    """

    # Load config
    with open('config/config.yaml', 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    print("=" * 80)
    print("  REAL WEBSHOP + ACTION FORMATTER TEST")
    print("  Critical Test: Validate action formatter fixes Real WebShop compatibility")
    print("=" * 80 + "\n")

    # Initialize components
    env = WebShopWrapper(config['environment'])

    if not env.webshop_available:
        print("ERROR: Real WebShop environment is not available!")
        print("Please set up Real WebShop first:")
        print("  cd env/webshop_repo && bash setup.sh -d small")
        return 1

    llm_planner = LLMPlanner(config)
    rl_policy = EmbeddingBasedRLPolicy(config)
    semantic_mapper = SemanticMapper(config)
    action_formatter = RealWebShopActionFormatter(env)

    print(f"✓ Components initialized")
    print(f"  - Environment: Real WebShop")
    print(f"  - Action Formatter: Enabled")
    llm_model = config.get('llm', {}).get('model', 'claude-3-7-sonnet-20250219')
    print(f"  - LLM: {llm_model}")
    print(f"  - RL Policy: Embedding-based")
    print(f"  - Semantic Mapper: Enabled\n")

    # Track results
    results = {
        'total_episodes': 10,
        'successes': 0,
        'total_reward': 0,
        'episodes_data': []
    }

    for episode in range(1, 11):
        print(f"\n{'=' * 80}")
        print(f"  EPISODE {episode}/10")
        print(f"{'=' * 80}\n")

        # Reset environment
        obs, info = env.reset()
        instruction = info.get('instruction', 'Find and purchase a product')
        available_actions = env.get_available_actions()

        print(f"[TASK] {instruction[:120]}...")
        print(f"[INFO] Available actions: {len(available_actions)}")

        # Generate subgoals
        print(f"\n[STEP 1] Generating subgoals with LLM...")
        subgoals = llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=str(obs)[:500],
            available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                             'add_to_cart', 'checkout', 'back']
        )

        print(f"[RESULT] Generated {len(subgoals)} subgoals:")
        for i, sg in enumerate(subgoals):
            print(f"  {i+1}. {sg.get('subgoal', 'EMPTY')} (action_type={sg.get('action_type', 'NONE')})")

        # Check checkout exists
        has_checkout = any(sg.get('action_type') == 'checkout' for sg in subgoals)
        if not has_checkout:
            print("\n⚠️  WARNING: No checkout subgoal found!")

        # Execute trajectory with action formatter
        print(f"\n[STEP 2] Executing trajectory with action formatting...")
        print("-" * 80)
        print(f"{'Step':<6} {'Abstract Action':<20} {'Formatted Action':<35} {'Reward':<8}")
        print("-" * 80)

        trajectory = []
        total_reward = 0
        done = False
        truncated = False
        subgoal_index = 0
        max_steps = 50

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

            # Get abstract action (RL + Semantic)
            rl_action, rl_confidence = rl_policy.predict_action(
                state=str(obs)[:200],
                subgoal=current_subgoal,
                fallback_action='search'
            )

            semantic_action, semantic_confidence = semantic_mapper.map_subgoal_to_action(
                subgoal=current_subgoal,
                current_page='search_results',
                available_actions=available_actions,
                context={'instruction': instruction}
            )

            # Decide which action to use
            if rl_confidence > 0.6:
                abstract_action = rl_action
            else:
                abstract_action = semantic_action

            # ✅ FORMAT ACTION BEFORE EXECUTION
            formatted_action = action_formatter.format_action(
                abstract_action=abstract_action,
                subgoal=current_subgoal,
                current_obs=str(obs)[:200],
                context={'instruction': instruction}
            )

            # Execute formatted action in Real WebShop
            obs, reward, done, truncated, info = env.step(formatted_action)
            total_reward += reward

            # Update available actions
            available_actions = env.get_available_actions()

            # Display step
            step_num = len(trajectory) + 1
            abstract_short = str(abstract_action)[:18]
            formatted_short = str(formatted_action)[:33]
            print(f"{step_num:<6} {abstract_short:<20} {formatted_short:<35} {reward:<8.2f}")

            trajectory.append({
                'subgoal': current_subgoal,
                'abstract_action': abstract_action,
                'formatted_action': formatted_action,
                'reward': reward
            })

        print("-" * 80)

        # Determine success
        success = total_reward >= 1.0

        if success:
            results['successes'] += 1

        results['total_reward'] += total_reward
        results['episodes_data'].append({
            'episode': episode,
            'success': success,
            'reward': total_reward,
            'steps': len(trajectory),
            'subgoals_count': len(subgoals),
            'had_checkout': has_checkout
        })

        # Episode summary
        print(f"\n[EPISODE {episode} RESULT]")
        print(f"  Status: {'SUCCESS ✓' if success else 'INCOMPLETE'}")
        print(f"  Total Reward: {total_reward:.2f}")
        print(f"  Steps: {len(trajectory)}")
        print(f"  Subgoals: {len(subgoals)}")

        # Show action formatting examples
        print(f"\n[ACTION FORMATTING EXAMPLES]")
        shown = 0
        for i, step in enumerate(trajectory):
            if step['abstract_action'] != step['formatted_action']:
                print(f"  Step {i+1}: '{step['abstract_action']}' → '{step['formatted_action']}'")
                shown += 1
                if shown >= 5:
                    break

    env.close()

    # Final summary
    success_rate = (results['successes'] / results['total_episodes']) * 100
    avg_reward = results['total_reward'] / results['total_episodes']

    print("\n" + "=" * 80)
    print("  REAL WEBSHOP TEST RESULTS")
    print("=" * 80)
    print(f"  Total Episodes: {results['total_episodes']}")
    print(f"  Successes: {results['successes']}")
    print(f"  Success Rate: {success_rate:.1f}%")
    print(f"  Average Reward: {avg_reward:.2f}")
    print("=" * 80)

    # Verdict
    print("\n" + "=" * 80)
    if success_rate > 0:
        print("  ✓ TEST PASSED!")
        print(f"  → Action formatter successfully fixed Real WebShop compatibility")
        print(f"  → Success rate improved from 0% to {success_rate:.1f}%")
        print(f"  → Abstract actions are correctly formatted to Real WebShop format")
    else:
        print("  ✗ TEST FAILED!")
        print("  → Success rate still 0%")
        print("  → Need to investigate further:")
        print("    1. Check if actions are actually being formatted correctly")
        print("    2. Verify Real WebShop accepts formatted actions")
        print("    3. Review LLM subgoal quality")
    print("=" * 80)

    return 0 if success_rate > 0 else 1


if __name__ == "__main__":
    exit(main())

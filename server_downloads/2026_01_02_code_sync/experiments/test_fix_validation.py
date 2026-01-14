"""
Test Fix Validation - Phase 1 Quick Test
验证checkout自动添加逻辑是否有效
运行5个episodes,检查成功率是否>0%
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


def main():
    # Load config
    with open('config/config.yaml', 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    print("=" * 80)
    print("  PHASE 1: FIX VALIDATION TEST")
    print("  Testing: Auto-add checkout subgoal logic")
    print("  Episodes: 5")
    print("=" * 80 + "\n")

    # Initialize components
    env = WebShopWrapper(config['environment'])
    llm_planner = LLMPlanner(config)
    rl_policy = EmbeddingBasedRLPolicy(config)
    semantic_mapper = SemanticMapper(config)

    # Track results
    results = {
        'total_episodes': 5,
        'successes': 0,
        'total_reward': 0,
        'episodes_data': []
    }

    for episode in range(1, 6):
        print(f"\n{'=' * 80}")
        print(f"  EPISODE {episode}/5")
        print(f"{'=' * 80}\n")

        # Reset environment
        obs, info = env.reset()
        instruction = info.get('instruction', 'Find and purchase a product')

        print(f"[INFO] Task: {instruction[:100]}...")

        # Generate subgoals
        print(f"\n[STEP 1] Calling LLM to generate subgoals...")
        print("-" * 80)

        subgoals = llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=str(obs)[:500],
            available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                             'add_to_cart', 'checkout', 'back']
        )

        print("-" * 80)
        print(f"\n[RESULT] Generated {len(subgoals)} subgoals:")
        for i, sg in enumerate(subgoals):
            action_type = sg.get('action_type', 'NONE')
            marker = " ✓ CHECKOUT!" if action_type == 'checkout' else ""
            print(f"  {i+1}. {sg.get('subgoal', 'EMPTY')} (action_type={action_type}){marker}")

        # Check if checkout exists
        has_checkout = any(sg.get('action_type') == 'checkout' for sg in subgoals)
        if not has_checkout:
            print("\n⚠️  CRITICAL ERROR: No checkout subgoal found after validation!")
            continue

        print(f"\n✓ Validation passed: Checkout subgoal exists")

        # Execute trajectory
        # ✅ FIX: Continue execution until done/truncated, not just when subgoals exhausted
        print(f"\n[STEP 2] Executing trajectory...")
        trajectory = []
        total_reward = 0
        rl_usage_count = 0
        subgoal_index = 0
        max_steps = 100
        done = False
        truncated = False

        # Use while loop to continue beyond initial subgoals if needed
        while not (done or truncated) and len(trajectory) < max_steps:
            # Get current subgoal (reuse last one if we've exhausted the list)
            if subgoal_index < len(subgoals):
                current_subgoal = subgoals[subgoal_index]
                subgoal_index += 1
            else:
                # Subgoals exhausted but task not complete - use fallback
                current_subgoal = subgoals[-1] if subgoals else {'subgoal': 'Continue task', 'action_type': 'search'}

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
                action = rl_action
                used_rl = True
                rl_usage_count += 1
            else:
                action = semantic_action
                used_rl = False

            # Execute action
            obs, reward, done, truncated, info = env.step(action)
            total_reward += reward

            trajectory.append({
                'subgoal': current_subgoal,
                'action': action,
                'reward': reward,
                'used_rl': used_rl
            })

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
        print(f"\n{'=' * 80}")
        print(f"  EPISODE {episode} SUMMARY:")
        print(f"  - Success: {'YES ✓' if success else 'NO ✗'}")
        print(f"  - Total Reward: {total_reward:.2f}")
        print(f"  - Steps: {len(trajectory)}")
        print(f"  - Subgoals: {len(subgoals)}")
        print(f"  - RL Usage: {rl_usage_count}/{len(trajectory)}")
        print(f"{'=' * 80}\n")

    env.close()

    # Final summary
    success_rate = (results['successes'] / results['total_episodes']) * 100
    avg_reward = results['total_reward'] / results['total_episodes']

    print("\n" + "=" * 80)
    print("  PHASE 1 VALIDATION RESULTS")
    print("=" * 80)
    print(f"  Total Episodes: {results['total_episodes']}")
    print(f"  Successes: {results['successes']}")
    print(f"  Success Rate: {success_rate:.1f}%")
    print(f"  Average Reward: {avg_reward:.2f}")
    print("=" * 80)

    # Verdict
    print("\n" + "=" * 80)
    if success_rate > 0:
        print("  ✓ FIX VALIDATION PASSED!")
        print(f"  → Success rate improved from 0% to {success_rate:.1f}%")
        print("  → Checkout validation logic is working")
        print("\n  RECOMMENDATION: Proceed to Phase 2 (Full Experiment #10)")
    else:
        print("  ✗ FIX VALIDATION FAILED!")
        print("  → Success rate still 0%")
        print("  → Need to implement Solution C (Hybrid approach)")
        print("\n  RECOMMENDATION: Add execution loop protection")
    print("=" * 80)


if __name__ == "__main__":
    main()

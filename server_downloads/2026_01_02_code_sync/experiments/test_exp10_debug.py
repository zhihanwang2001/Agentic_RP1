"""
Quick Debug Test for Exp#10 - Config A Only (2 episodes)
Purpose: See LLM DEBUG output to diagnose empty subgoal issue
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

    print("="*80)
    print("  QUICK DEBUG TEST - Config A (Full System) - 2 Episodes")
    print("="*80 + "\n")

    # Initialize components
    env = WebShopWrapper(config['environment'])
    llm_planner = LLMPlanner(config)
    rl_policy = EmbeddingBasedRLPolicy(config)
    semantic_mapper = SemanticMapper(config)

    for episode in range(1, 3):  # Only 2 episodes
        print(f"\n{'='*80}")
        print(f"  EPISODE {episode}/2")
        print(f"{'='*80}\n")

        # Reset environment
        obs, info = env.reset()
        instruction = info.get('instruction', 'Find and purchase a product')

        print(f"[INFO] Task: {instruction[:100]}...")
        print(f"[INFO] Observation length: {len(str(obs))} chars\n")

        # Generate subgoals (DEBUG output should appear here)
        print("[STEP 1] Calling LLM to generate subgoals...")
        print("-" * 80)

        subgoals = llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=str(obs)[:500],  # Limit to 500 chars
            available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                             'add_to_cart', 'checkout', 'back']
        )

        print("-" * 80)
        print(f"\n[RESULT] LLM returned {len(subgoals)} subgoals\n")

        if len(subgoals) == 0:
            print("⚠️  WARNING: No subgoals generated!")
            continue

        # Execute trajectory
        print("[STEP 2] Executing trajectory with RL policy...")
        trajectory = []
        total_reward = 0
        rl_usage_count = 0

        for i, subgoal in enumerate(subgoals[:5]):  # Max 5 subgoals
            print(f"\n  Subgoal {i+1}: {subgoal.get('subgoal', 'EMPTY')}")

            # Get RL prediction (this is where empty text warning might occur)
            print(f"    - Calling RL policy...")
            rl_action, rl_confidence = rl_policy.predict_action(
                state=str(obs)[:200],  # Limit state
                subgoal=subgoal,
                fallback_action='search'
            )
            print(f"      RL: action={rl_action}, confidence={rl_confidence:.2f}")

            # Get semantic mapping
            semantic_action, semantic_confidence = semantic_mapper.map_subgoal_to_action(
                subgoal=subgoal,
                current_page='search_results',
                available_actions=[],
                context={'instruction': instruction}
            )
            print(f"      Semantic: action={semantic_action}, confidence={semantic_confidence:.2f}")

            # Decide which action to use
            if rl_confidence > 0.6:
                action = rl_action
                used_rl = True
                rl_usage_count += 1
                print(f"    → Using RL action: {action}")
            else:
                action = semantic_action
                used_rl = False
                print(f"    → Using Semantic action: {action}")

            # Execute action
            obs, reward, done, truncated, info = env.step(action)
            total_reward += reward

            trajectory.append({
                'subgoal': subgoal,
                'action': action,
                'reward': reward,
                'used_rl': used_rl
            })

            if done or truncated:
                print(f"    [EPISODE END: done={done}, truncated={truncated}]")
                break

        # Summary
        success = total_reward >= 1.0
        print(f"\n{'='*80}")
        print(f"  EPISODE {episode} SUMMARY:")
        print(f"  - Success: {'YES' if success else 'NO'}")
        print(f"  - Total Reward: {total_reward:.2f}")
        print(f"  - Steps: {len(trajectory)}")
        print(f"  - RL Usage: {rl_usage_count}/{len(trajectory)}")
        print(f"{'='*80}\n")

    env.close()
    print("\n" + "="*80)
    print("  DEBUG TEST COMPLETED")
    print("="*80)

if __name__ == "__main__":
    main()

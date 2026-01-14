"""
Experiment #28: Full System Multi-Seed Validation (Seed 456)

Purpose: TNNLS Publication Requirement - Multi-seed robustness validation
- Seed: 456 (Different from Exp#15's seed 42 and Exp#27's seed 123)
- Episodes: 50
- Configuration: Full System (ALL components)

Expected Result: 85-90% success rate (similar to Exp#15: 88%)

This experiment validates that our system's high performance is robust across different random seeds,
which is a critical requirement for IEEE TNNLS publication.
"""

import sys
import os
from pathlib import Path
import yaml
import json
from datetime import datetime
from typing import Dict, List, Any
import numpy as np
import random

# Add parent directory to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import components
from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from models.embedding_rl_policy import EmbeddingBasedRLPolicy
from models.fewshot_example_manager import FewShotExampleManager
from models.rl_feedback_analyzer import RLFeedbackAnalyzer
from models.adaptive_prompt_optimizer import AdaptivePromptOptimizer
from models.action_formatter import RealWebShopActionFormatter
from models.subgoal_controller import SubgoalExecutionController


def set_seed(seed: int):
    """Set random seed for reproducibility"""
    random.seed(seed)
    np.random.seed(seed)
    # Note: WebShop environment has its own seed setting


def main():
    # Configuration
    SEED = 456
    NUM_EPISODES = 50

    print("\n" + "="*80)
    print("  EXPERIMENT #28: Full System Multi-Seed Validation (Seed 456)")
    print("="*80)
    print(f"  Purpose: TNNLS multi-seed robustness validation")
    print(f"  Seed: {SEED}")
    print(f"  Episodes: {NUM_EPISODES}")
    print(f"  Expected Success Rate: 85-90%")
    print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80 + "\n")

    # Set seed
    set_seed(SEED)

    # Load config
    config_path = project_root / 'config' / 'config.yaml'
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    # Initialize environment (seed set via set_seed() above)
    env = WebShopWrapper(config)

    # Initialize ALL components (Full System)
    llm_planner = LLMPlanner(config)
    rl_policy = EmbeddingBasedRLPolicy(config)
    semantic_mapper = SemanticMapper(config)
    example_manager = FewShotExampleManager(config)
    feedback_analyzer = RLFeedbackAnalyzer(window_size=10)
    prompt_optimizer = AdaptivePromptOptimizer(initial_strategy="conservative")
    action_formatter = RealWebShopActionFormatter(env)
    subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)

    # Results storage
    results = []
    successful_episodes = 0

    # Run episodes
    for episode in range(1, NUM_EPISODES + 1):
        print(f"\n{'='*60}")
        print(f"Episode {episode}/{NUM_EPISODES}")
        print(f"{'='*60}")

        # Reset environment
        obs, info = env.reset()
        instruction = info.get('instruction', 'Find and purchase a product')
        print(f"Instruction: {instruction}")

        # Get few-shot examples
        few_shot_examples = example_manager.select_examples(instruction, k=3)
        few_shot_text = example_manager.format_for_prompt(few_shot_examples)

        # Get RL feedback
        rl_feedback = feedback_analyzer.analyze()
        rl_suggestions = feedback_analyzer.generate_llm_suggestions(rl_feedback)

        # Generate subgoals
        subgoals = llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=str(obs)[:1000],
            available_actions=['search', 'click', 'add_to_cart', 'checkout', 'back'],
            context=few_shot_text
        )
        print(f"✓ Generated {len(subgoals)} subgoals")

        # Reset subgoal controller
        subgoal_controller.reset(subgoals)

        # Execute episode
        trajectory = []
        total_reward = 0
        rl_usage_count = 0
        max_steps = config['environment'].get('max_steps', 100)
        done = False
        truncated = False

        while not (done or truncated) and len(trajectory) < max_steps:
            # Get current subgoal
            current_subgoal = subgoal_controller.get_current_subgoal()
            if current_subgoal is None:
                current_subgoal = {
                    'subgoal': 'Complete checkout and purchase',
                    'action_type': 'checkout',
                    'priority': 10,
                    'reasoning': 'Fallback to complete transaction'
                }

            # Get available actions from environment
            available_actions = env.get_available_actions()

            # RL prediction
            rl_action, rl_confidence = rl_policy.predict_action(
                state=str(obs)[:500],
                subgoal=current_subgoal,
                fallback_action='search'
            )

            # Decide: RL or Semantic Mapper?
            if rl_confidence > 0.6:
                # Use RL action
                action = rl_action
                used_rl = True
                rl_usage_count += 1
            else:
                # Use Semantic Mapper
                action, semantic_conf = semantic_mapper.map_subgoal_to_action(
                    subgoal=current_subgoal,
                    current_page='search_results',
                    available_actions=available_actions,
                    context={'instruction': instruction}
                )
                used_rl = False

            # Format action for Real WebShop
            formatted_action = action_formatter.format_action(
                abstract_action=action,
                subgoal=current_subgoal,
                current_obs=str(obs)[:500],
                context={'instruction': instruction}
            )

            # Execute action
            obs, reward, done, truncated, info = env.step(formatted_action)
            total_reward += reward

            # Update subgoal controller
            subgoal_advanced = subgoal_controller.update(
                observation=str(obs),
                reward=reward,
                done=done,
                action=formatted_action
            )

            # Record step
            trajectory.append({
                'subgoal': current_subgoal,
                'action': action,
                'reward': reward,
                'used_rl': used_rl,
                'rl_confidence': rl_confidence,
                'state': obs
            })

        # Episode complete
        success = total_reward >= 1.0
        if success:
            successful_episodes += 1

        # Learn from trajectory
        rl_policy.learn_from_trajectory(trajectory, total_reward)

        # Record episode result
        episode_result = {
            'episode': episode,
            'instruction': instruction,
            'success': success,
            'reward': total_reward,
            'steps': len(trajectory),
            'rl_usage_rate': rl_usage_count / len(trajectory) if len(trajectory) > 0 else 0,
            'rl_avg_confidence': np.mean([s['rl_confidence'] for s in trajectory]) if len(trajectory) > 0 else 0,
            'seed': SEED
        }
        results.append(episode_result)

        # Add to example manager
        example_manager.add_example(episode_result)
        feedback_analyzer.add_episode(episode_result)

        # Print result
        status_icon = "✓ SUCCESS" if success else "✗ FAIL"
        print(f"\n{status_icon} | Reward: {total_reward:.2f} | Steps: {len(trajectory)} | "
              f"RL Usage: {rl_usage_count}/{len(trajectory)} ({episode_result['rl_usage_rate']*100:.1f}%)")
        print(f"Running Success Rate: {successful_episodes}/{episode} = {successful_episodes/episode*100:.1f}%")

    # Final summary
    print("\n" + "="*80)
    print("  EXPERIMENT #27 COMPLETE")
    print("="*80)
    success_rate = successful_episodes / NUM_EPISODES * 100
    avg_reward = np.mean([r['reward'] for r in results])
    avg_steps = np.mean([r['steps'] for r in results])
    avg_rl_usage = np.mean([r['rl_usage_rate'] for r in results]) * 100

    print(f"\n  Final Results (Seed {SEED}):")
    print(f"  ✓ Success Rate: {successful_episodes}/{NUM_EPISODES} = {success_rate:.1f}%")
    print(f"  ✓ Average Reward: {avg_reward:.3f}")
    print(f"  ✓ Average Steps: {avg_steps:.1f}")
    print(f"  ✓ RL Usage: {avg_rl_usage:.1f}%")
    print(f"\n  End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80 + "\n")

    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_file = project_root / 'experiments' / 'results' / f'exp28_full_system_seed456_{timestamp}.json'
    results_file.parent.mkdir(parents=True, exist_ok=True)

    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump({
            'experiment': 'exp28_full_system_seed456',
            'seed': SEED,
            'num_episodes': NUM_EPISODES,
            'success_rate': success_rate,
            'avg_reward': avg_reward,
            'avg_steps': avg_steps,
            'avg_rl_usage': avg_rl_usage,
            'episodes': results,
            'timestamp': timestamp
        }, f, indent=2, ensure_ascii=False)

    print(f"✓ Results saved to: {results_file}")

    return success_rate


if __name__ == "__main__":
    success_rate = main()
    print(f"\n🎯 Final Success Rate: {success_rate:.1f}%")

    # Expected: 85-90% (similar to Exp#15 Seed42: 88%)
    if success_rate >= 85:
        print("✅ SUCCESS: Performance is robust across seeds!")
    elif success_rate >= 75:
        print("⚠️  WARNING: Slightly lower than expected")
    else:
        print("❌ ERROR: Significant seed dependency detected")

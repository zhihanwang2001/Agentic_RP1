"""
Full Rerun: Config B & D with Subgoal Rewards Fix

Runs complete Config B (50 episodes) and Config D (20 episodes) with the fixed
subgoal reward mechanism to obtain full ablation study data.

Expected improvements based on quick test:
- Config B: 0% → 5-15% success rate, 0.153 → 0.25-0.40 avg reward
- Config D: 0% → 0-5% success rate, 0.062 → 0.05-0.15 avg reward

This addresses Priority #1 from user's immediate action list.
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import json
from datetime import datetime
from experiments.experiment_11_subgoal_rewards import AblationExperiment


def main():
    print("\n" + "="*80)
    print("  FULL RERUN: Config B & D with Fixed Subgoal Rewards")
    print("  Config B: 50 episodes (Pure LLM)")
    print("  Config D: 20 episodes (No Semantic/Random)")
    print("="*80)
    print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Expected Duration: ~1.5 hours")
    print("="*80 + "\n")

    experiment = AblationExperiment('config/config.yaml')

    # Run Config B (Pure LLM) - 50 episodes
    print("\n" + "="*80)
    print("  STARTING CONFIG B - PURE LLM (50 episodes)")
    print("="*80 + "\n")
    experiment.run_config_b_pure_llm(num_episodes=50)

    # Run Config D (No Semantic) - 20 episodes
    print("\n" + "="*80)
    print("  STARTING CONFIG D - NO SEMANTIC MAPPING (20 episodes)")
    print("="*80 + "\n")
    experiment.run_config_d_no_semantic(num_episodes=20)

    # Print final results
    print("\n" + "="*80)
    print("  FULL RERUN COMPLETED - RESULTS SUMMARY")
    print("="*80)

    config_b = experiment.results['config_b_pure_llm']
    config_d = experiment.results['config_d_no_semantic']

    # Config B Summary
    print("\n📊 Config B (Pure LLM) - 50 episodes:")
    print(f"  Success Rate: {sum(1 for ep in config_b if ep['success'])}/50 "
          f"({sum(1 for ep in config_b if ep['success'])/50*100:.1f}%)")
    print(f"  Avg Reward: {sum(ep['reward'] for ep in config_b)/len(config_b):.3f}")
    print(f"  Avg Steps: {sum(ep['steps'] for ep in config_b)/len(config_b):.1f}")

    steps_b = [ep['steps'] for ep in config_b]
    print(f"  Steps Distribution:")
    print(f"    8 steps: {sum(1 for s in steps_b if s == 8)}/50 "
          f"({sum(1 for s in steps_b if s == 8)/50*100:.1f}%)")
    print(f"    Min: {min(steps_b)}, Max: {max(steps_b)}, Median: {sorted(steps_b)[25]}")

    # Config D Summary
    print("\n📊 Config D (No Semantic) - 20 episodes:")
    print(f"  Success Rate: {sum(1 for ep in config_d if ep['success'])}/20 "
          f"({sum(1 for ep in config_d if ep['success'])/20*100:.1f}%)")
    print(f"  Avg Reward: {sum(ep['reward'] for ep in config_d)/len(config_d):.3f}")
    print(f"  Avg Steps: {sum(ep['steps'] for ep in config_d)/len(config_d):.1f}")

    steps_d = [ep['steps'] for ep in config_d]
    print(f"  Steps Distribution:")
    print(f"    Min: {min(steps_d)}, Max: {max(steps_d)}, Median: {sorted(steps_d)[10]}")

    # Comparison with original (broken) results
    print("\n" + "="*80)
    print("  COMPARISON: FIXED vs ORIGINAL")
    print("="*80)

    # Original results from Exp#11
    original_b_reward = 0.153
    original_b_steps = 17.5
    original_b_8step_pct = 84.0

    original_d_reward = 0.062
    original_d_steps = 56.8

    # Current results
    current_b_reward = sum(ep['reward'] for ep in config_b) / len(config_b)
    current_b_steps = sum(ep['steps'] for ep in config_b) / len(config_b)
    current_b_8step_pct = sum(1 for s in steps_b if s == 8) / 50 * 100

    current_d_reward = sum(ep['reward'] for ep in config_d) / len(config_d)
    current_d_steps = sum(ep['steps'] for ep in config_d) / len(config_d)

    print("\nConfig B (Pure LLM):")
    print(f"  Avg Reward: {original_b_reward:.3f} → {current_b_reward:.3f} "
          f"({(current_b_reward/original_b_reward - 1)*100:+.1f}%)")
    print(f"  Avg Steps: {original_b_steps:.1f} → {current_b_steps:.1f}")
    print(f"  8-step episodes: {original_b_8step_pct:.1f}% → {current_b_8step_pct:.1f}% "
          f"({current_b_8step_pct - original_b_8step_pct:+.1f}%)")

    print("\nConfig D (No Semantic):")
    if current_d_reward > 0:
        reward_change_d = f"({(current_d_reward/original_d_reward - 1)*100:+.1f}%)"
    else:
        reward_change_d = "(N/A)"
    print(f"  Avg Reward: {original_d_reward:.3f} → {current_d_reward:.3f} {reward_change_d}")
    print(f"  Avg Steps: {original_d_steps:.1f} → {current_d_steps:.1f}")

    # Save results to JSON
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_dir = project_root / 'experiments' / 'results'
    results_dir.mkdir(parents=True, exist_ok=True)

    output_file = results_dir / f'config_b_d_fixed_rerun_{timestamp}.json'

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            'config_b_pure_llm': config_b,
            'config_d_no_semantic': config_d,
            'metadata': {
                'timestamp': timestamp,
                'config_b_episodes': 50,
                'config_d_episodes': 20,
                'fix_description': 'Added subgoal reward calculation to Config B/D',
                'original_config_b_reward': original_b_reward,
                'original_config_d_reward': original_d_reward
            }
        }, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Results saved to: {output_file}")
    print(f"\n⏰ End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80 + "\n")


if __name__ == "__main__":
    main()

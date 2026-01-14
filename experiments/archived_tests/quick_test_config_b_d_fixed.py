"""
Quick Test: Verify Config B/D Fixes

Tests the fixed Config B and D with subgoal rewards to verify they no longer
terminate after exactly 8 steps.

Expected improvement:
- Config B: 0% → 20-40% success rate
- Config D: 0% → 5-15% success rate
- Steps should vary (not all 8 steps)
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from experiments.experiment_11_subgoal_rewards import AblationExperiment

def main():
    print("\n" + "="*80)
    print("  QUICK TEST: Config B & D with Subgoal Rewards Fix")
    print("  Testing 3 episodes per configuration")
    print("="*80 + "\n")

    experiment = AblationExperiment('config/config.yaml')

    # Test Config B (Pure LLM) - 3 episodes
    print("\n🔧 Testing Config B (Pure LLM with fixed subgoal rewards)...")
    experiment.run_config_b_pure_llm(num_episodes=3)

    # Test Config D (No Semantic) - 3 episodes
    print("\n🔧 Testing Config D (No Semantic with fixed subgoal rewards)...")
    experiment.run_config_d_no_semantic(num_episodes=3)

    # Print results
    print("\n" + "="*80)
    print("  QUICK TEST RESULTS")
    print("="*80)

    config_b = experiment.results['config_b_pure_llm']
    config_d = experiment.results['config_d_no_semantic']

    print("\nConfig B (Pure LLM):")
    print(f"  Episodes: {len(config_b)}")
    print(f"  Steps: {[ep['steps'] for ep in config_b]}")
    rewards_b = [round(ep['reward'], 2) for ep in config_b]
    print(f"  Rewards: {rewards_b}")
    print(f"  Successes: {sum(1 for ep in config_b if ep['success'])}/{len(config_b)}")

    print("\nConfig D (No Semantic):")
    print(f"  Episodes: {len(config_d)}")
    print(f"  Steps: {[ep['steps'] for ep in config_d]}")
    rewards_d = [round(ep['reward'], 2) for ep in config_d]
    print(f"  Rewards: {rewards_d}")
    print(f"  Successes: {sum(1 for ep in config_d if ep['success'])}/{len(config_d)}")

    # Check if fix worked
    config_b_steps = [ep['steps'] for ep in config_b]
    all_8_steps_b = all(s == 8 for s in config_b_steps)

    config_d_steps = [ep['steps'] for ep in config_d]
    all_8_steps_d = all(s == 8 for s in config_d_steps)

    print("\n" + "="*80)
    print("  FIX VALIDATION")
    print("="*80)

    if all_8_steps_b:
        print("❌ Config B: Still terminating at 8 steps - fix may not be working")
    else:
        print("✅ Config B: Steps vary - fix is working!")

    if all_8_steps_d:
        print("❌ Config D: Still terminating at 8 steps - fix may not be working")
    else:
        print("✅ Config D: Steps vary - fix is working!")

    avg_reward_b = sum(ep['reward'] for ep in config_b) / len(config_b)
    avg_reward_d = sum(ep['reward'] for ep in config_d) / len(config_d)

    print(f"\nConfig B avg reward: {avg_reward_b:.2f} (vs 0.15 before fix)")
    print(f"Config D avg reward: {avg_reward_d:.2f} (vs 0.06 before fix)")

    if avg_reward_b > 0.30 or avg_reward_d > 0.15:
        print("\n🎉 SUCCESS: Reward significantly improved!")
    else:
        print("\n⚠️  Partial improvement, may need further investigation")

if __name__ == "__main__":
    main()

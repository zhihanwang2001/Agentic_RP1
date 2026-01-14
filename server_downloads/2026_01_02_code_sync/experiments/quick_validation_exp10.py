"""
Quick Validation for Experiment 10 - SubgoalController Fix
Run 3 episodes per config to validate the fix
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from experiment_10_ablation_study import AblationExperiment

def main():
    print("\n" + "="*80)
    print("  QUICK VALIDATION: Experiment 10 with SubgoalController Fix")
    print("  Running 3 episodes per config (12 total)")
    print("="*80 + "\n")

    config_path = project_root / 'config' / 'config.yaml'
    experiment = AblationExperiment(str(config_path))

    # Run 3 episodes per config
    experiment.run_config_a_full_system(num_episodes=3)
    experiment.run_config_b_pure_llm(num_episodes=3)
    experiment.run_config_c_pure_rl(num_episodes=3)
    experiment.run_config_d_no_semantic(num_episodes=3)

    # Print comparison
    experiment.print_final_comparison()

    print("\n✅ Quick Validation Completed!")
    print("   Total Episodes: 12 (4 configs × 3 episodes)\n")

if __name__ == "__main__":
    main()

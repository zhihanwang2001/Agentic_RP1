"""
Experiment #31: Multi-seed Validation - Full System (seed=123)

This is a wrapper for experiment_30_multiseed.py with seed=123
"""

import sys
from experiment_30_multiseed import MultiSeedExperiment
# Note: SubgoalController import is handled in experiment_30_multiseed.py

def main():
    config_path = 'config/config.yaml'
    seed = 123

    print(f"\n{'='*80}")
    print(f"Starting Experiment #31 with seed={seed}")
    print(f"{'='*80}\n")

    experiment = MultiSeedExperiment(config_path, seed=seed)
    experiment.run_experiment(num_episodes=100)

    print("\n✓ Experiment #31 completed!")


if __name__ == '__main__':
    main()

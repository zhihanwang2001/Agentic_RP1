"""
Experiment #32: Multi-seed Validation - Full System (seed=456)

This is a wrapper for experiment_30_multiseed.py with seed=456
"""

import sys
from experiment_30_multiseed import MultiSeedExperiment
# Note: SubgoalController import is handled in experiment_30_multiseed.py

def main():
    config_path = 'config/config.yaml'
    seed = 456

    print(f"\n{'='*80}")
    print(f"Starting Experiment #32 with seed={seed}")
    print(f"{'='*80}\n")

    experiment = MultiSeedExperiment(config_path, seed=seed)
    experiment.run_experiment(num_episodes=100)

    print("\n✓ Experiment #32 completed!")


if __name__ == '__main__':
    main()

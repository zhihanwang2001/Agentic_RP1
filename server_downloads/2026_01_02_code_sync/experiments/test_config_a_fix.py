#!/usr/bin/env python3
"""Quick validation test for Config A fix - Bypass Semantic Mapper"""

import sys
sys.path.append('/hy-tmp/hierarchical_rl_sb3')

from experiments.experiment_10_ablation_study import AblationStudy
import yaml

# Load config
with open('config/config.yaml', 'r') as f:
    config = yaml.safe_load(f)

# Run ablation study with only Config A, 5 episodes
study = AblationStudy(config)

print('='*80)
print('QUICK VALIDATION TEST: Config A with Semantic Mapper Bypassed')
print('Testing 5 episodes to validate the fix')
print('='*80)

# Run only Config A with 5 episodes
study.run_config_a(num_episodes=5)

print('\n' + '='*80)
print('VALIDATION TEST COMPLETED')
print('='*80)

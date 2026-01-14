#!/usr/bin/env python3
"""Quick 3-episode diagnostic test with Exp#11's loop detection"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from experiments.experiment_11_subgoal_rewards import SubgoalRewardsExperiment

if __name__ == '__main__':
    print("=" * 80)
    print("DIAGNOSTIC TEST: 3 Episodes with Exp#11 Loop Detection")
    print("=" * 80)
    
    exp = SubgoalRewardsExperiment(config_path='config/config.yaml')
    
    # Only run Config A with 3 episodes for quick test
    exp.config['experiment']['num_episodes'] = 3
    exp.config['experiment']['configs'] = ['config_a']
    
    print("\nRunning 3 episodes of Config A...")
    print("Expected: NOT all timeout, NOT all 0.600 reward\n")
    
    try:
        exp.run()
        print("\n" + "=" * 80)
        print("DIAGNOSTIC TEST COMPLETED")
        print("=" * 80)
    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        import traceback
        traceback.print_exc()

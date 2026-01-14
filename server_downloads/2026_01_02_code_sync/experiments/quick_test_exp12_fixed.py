#!/usr/bin/env python3
"""
Quick 3-episode test to verify Exp#12 loop detection fix
"""
import sys
sys.path.insert(0, '/hy-tmp/hierarchical_rl_sb3')

from experiments.experiment_12_fewshot_validation import FewShotValidationExperiment

if __name__ == '__main__':
    print("\n" + "="*80)
    print("QUICK TEST: Exp#12 with Fixed Loop Detection (3 episodes)")
    print("="*80)
    
    exp = FewShotValidationExperiment()
    
    # Override to run only 3 episodes for quick test
    original_episodes = exp.config['experiment']['num_episodes_per_config']
    exp.config['experiment']['num_episodes_per_config'] = 3
    
    print(f"\nRunning {3} episodes per config (reduced from {original_episodes} for testing)...")
    
    results = exp.run()
    
    print("\n" + "="*80)
    print("QUICK TEST RESULTS:")
    print("="*80)
    
    for config_name, config_results in results.items():
        print(f"\n{config_name}:")
        
        success_count = sum(1 for r in config_results if r['success'])
        total_eps = len(config_results)
        avg_reward = sum(r['reward'] for r in config_results) / total_eps
        avg_steps = sum(r['steps'] for r in config_results) / total_eps
        avg_rl_usage = sum(r['rl_usage'] for r in config_results) / total_eps
        avg_loops = sum(r['loop_detected'] for r in config_results) / total_eps
        
        print(f"  Success Rate: {success_count}/{total_eps} ({success_count/total_eps*100:.1f}%)")
        print(f"  Avg Reward: {avg_reward:.3f}")
        print(f"  Avg Steps: {avg_steps:.1f}")
        print(f"  Avg RL Usage: {avg_rl_usage*100:.1f}%")
        print(f"  Avg Loops: {avg_loops:.1f}")
        
        # Check if all episodes timeout (the bug symptom)
        all_timeout = all(r['steps'] == 100 for r in config_results)
        all_same_reward = len(set(r['reward'] for r in config_results)) == 1
        
        if all_timeout and all_same_reward:
            print("\n  ❌ WARNING: All episodes timeout with same reward - loop bug may still exist!")
        else:
            print("\n  ✅ GOOD: Episodes show variation - loop detection appears to be working!")
    
    print("\n" + "="*80)

"""
Experiment #13: Config B - Pure LLM Baseline (50 episodes)

目的: 验证RL policy的贡献度
配置: LLM Planning + Semantic Mapping (NO RL Policy)
Episodes: 50
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from experiment_11_subgoal_rewards import AblationExperiment

def main():
    config_path = 'config/config.yaml'
    experiment = AblationExperiment(config_path)
    
    print("\n" + "="*70)
    print("  EXPERIMENT #13: CONFIG B - PURE LLM BASELINE")
    print("  Validate RL Policy Contribution")
    print("="*70 + "\n")
    
    # Run Config B with 50 episodes
    experiment.run_config_b_pure_llm(num_episodes=50)
    
    # Save results
    import json
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f'experiments/results/exp13_config_b_pure_llm_{timestamp}.json'
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(experiment.results, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Results saved to: {output_file}")
    print("\n" + "="*70)
    print("  EXPERIMENT #13 COMPLETED!")
    print("="*70 + "\n")

if __name__ == '__main__':
    main()

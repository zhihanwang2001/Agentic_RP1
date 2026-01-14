"""
Experiment #14: Config C - No Few-shot from Scratch (50 episodes)

目的: 验证Few-shot learning在early stage的作用
配置: Full system但从episode 1开始就没有few-shot examples
Episodes: 50
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Same structure as Exp#12 Config A2 but starting from episode 1
from experiment_12_fewshot_validation import FewShotExperiment

def main():
    config_path = 'config/config.yaml'
    experiment = FewShotExperiment(config_path)
    
    print("\n" + "="*70)
    print("  EXPERIMENT #14: CONFIG C - NO FEW-SHOT FROM SCRATCH")
    print("  Validate Few-shot Learning Contribution at Early Stage")
    print("="*70 + "\n")
    
    # Run config without few-shot from episode 1
    experiment.run_config(
        num_episodes=50,
        use_fewshot=False,
        config_name='config_c_no_fewshot_from_scratch'
    )
    
    # Save results
    import json
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f'experiments/results/exp14_config_c_no_fewshot_{timestamp}.json'
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(experiment.results, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Results saved to: {output_file}")
    print("\n" + "="*70)
    print("  EXPERIMENT #14 COMPLETED!")
    print("="*70 + "\n")

if __name__ == '__main__':
    main()

"""
Analyze Config A Successful Episodes - Extract Success Patterns

Priority #2 from user's immediate action list:
"分析Config A的24个成功episodes，提取成功模式，用作Few-shot examples"

Objectives:
1. Load Config A results from Experiment #11
2. Extract 24 successful episodes
3. Analyze common patterns:
   - Subgoal sequences
   - Action patterns
   - Step counts
   - Reward distributions
4. Identify top examples for Few-shot learning
5. Generate analysis report

Config A Results (from EXPERIMENT_11_PROGRESS_REPORT.md):
- Success Rate: 48% (24/50)
- Avg Reward: 1.40
- Avg Steps: 48.1
- RL Usage: 60.9%
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import json
import numpy as np
from collections import Counter
from datetime import datetime
from typing import List, Dict, Any


def load_config_a_results():
    """Load Config A results from Experiment #11"""
    results_dir = project_root / 'experiments' / 'results'

    # Find the latest exp11 results file
    exp11_files = sorted(results_dir.glob('exp11_subgoal_rewards_*.json'), reverse=True)

    if not exp11_files:
        print("❌ No Experiment #11 results found!")
        return None

    results_file = exp11_files[0]
    print(f"📂 Loading results from: {results_file.name}")

    with open(results_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    return data.get('config_a_full_system', [])


def analyze_success_patterns(successful_episodes: List[Dict[str, Any]]):
    """Analyze patterns in successful episodes"""

    print("\n" + "="*80)
    print("  SUCCESS PATTERN ANALYSIS")
    print("="*80)

    # 1. Basic statistics
    total_successes = len(successful_episodes)
    avg_reward = np.mean([ep['reward'] for ep in successful_episodes])
    avg_steps = np.mean([ep['steps'] for ep in successful_episodes])
    avg_rl_usage = np.mean([ep['rl_usage'] for ep in successful_episodes])

    print(f"\n📊 Overall Statistics:")
    print(f"  Total Successes: {total_successes}")
    print(f"  Avg Reward: {avg_reward:.3f}")
    print(f"  Avg Steps: {avg_steps:.1f}")
    print(f"  Avg RL Usage: {avg_rl_usage:.1%}")

    # 2. Step distribution
    steps = [ep['steps'] for ep in successful_episodes]
    print(f"\n📈 Step Distribution:")
    print(f"  Min: {min(steps)}, Max: {max(steps)}, Median: {np.median(steps):.0f}")
    print(f"  Std Dev: {np.std(steps):.1f}")

    # Categorize by step count
    short_episodes = [ep for ep in successful_episodes if ep['steps'] <= 20]
    medium_episodes = [ep for ep in successful_episodes if 20 < ep['steps'] <= 50]
    long_episodes = [ep for ep in successful_episodes if ep['steps'] > 50]

    print(f"\n  Step Categories:")
    print(f"    Short (≤20 steps): {len(short_episodes)} episodes")
    print(f"    Medium (21-50 steps): {len(medium_episodes)} episodes")
    print(f"    Long (>50 steps): {len(long_episodes)} episodes")

    # 3. Reward distribution
    env_rewards = [ep.get('env_reward', 0) for ep in successful_episodes]
    subgoal_rewards = [ep.get('subgoal_reward', 0) for ep in successful_episodes]

    print(f"\n💰 Reward Breakdown:")
    print(f"  Avg Env Reward: {np.mean(env_rewards):.3f}")
    print(f"  Avg Subgoal Reward: {np.mean(subgoal_rewards):.3f}")
    print(f"  Subgoal/Total Ratio: {np.mean(subgoal_rewards)/np.mean([ep['reward'] for ep in successful_episodes]):.1%}")

    # 4. RL usage patterns
    high_rl_episodes = [ep for ep in successful_episodes if ep['rl_usage'] > 0.8]
    medium_rl_episodes = [ep for ep in successful_episodes if 0.5 <= ep['rl_usage'] <= 0.8]
    low_rl_episodes = [ep for ep in successful_episodes if ep['rl_usage'] < 0.5]

    print(f"\n🤖 RL Usage Patterns:")
    print(f"  High RL (>80%): {len(high_rl_episodes)} episodes")
    print(f"  Medium RL (50-80%): {len(medium_rl_episodes)} episodes")
    print(f"  Low RL (<50%): {len(low_rl_episodes)} episodes")

    return {
        'short_episodes': short_episodes,
        'medium_episodes': medium_episodes,
        'long_episodes': long_episodes,
        'high_rl_episodes': high_rl_episodes,
        'medium_rl_episodes': medium_rl_episodes,
        'low_rl_episodes': low_rl_episodes
    }


def select_fewshot_examples(successful_episodes: List[Dict[str, Any]],
                           patterns: Dict[str, List[Dict]]) -> List[Dict[str, Any]]:
    """Select best examples for Few-shot learning"""

    print("\n" + "="*80)
    print("  FEW-SHOT EXAMPLE SELECTION")
    print("="*80)

    selected_examples = []

    # Strategy 1: Select top performers by reward
    top_reward_episodes = sorted(successful_episodes, key=lambda x: x['reward'], reverse=True)[:5]
    print(f"\n🏆 Top 5 by Reward:")
    for i, ep in enumerate(top_reward_episodes, 1):
        print(f"  {i}. Episode #{ep['episode']}: Reward={ep['reward']:.2f}, Steps={ep['steps']}, RL={ep['rl_usage']:.1%}")
    selected_examples.extend(top_reward_episodes)

    # Strategy 2: Select most efficient (high reward, low steps)
    efficiency_scores = [(ep['reward'] / ep['steps'], ep) for ep in successful_episodes]
    top_efficient = sorted(efficiency_scores, key=lambda x: x[0], reverse=True)[:3]
    print(f"\n⚡ Top 3 Most Efficient:")
    for i, (score, ep) in enumerate(top_efficient, 1):
        print(f"  {i}. Episode #{ep['episode']}: Efficiency={score:.3f}, Reward={ep['reward']:.2f}, Steps={ep['steps']}")
    selected_examples.extend([ep for _, ep in top_efficient])

    # Strategy 3: Representative from each category
    print(f"\n📂 Representative Examples from Each Category:")

    if patterns['short_episodes']:
        best_short = max(patterns['short_episodes'], key=lambda x: x['reward'])
        print(f"  Short: Episode #{best_short['episode']} (Reward={best_short['reward']:.2f}, Steps={best_short['steps']})")
        selected_examples.append(best_short)

    if patterns['medium_episodes']:
        best_medium = max(patterns['medium_episodes'], key=lambda x: x['reward'])
        print(f"  Medium: Episode #{best_medium['episode']} (Reward={best_medium['reward']:.2f}, Steps={best_medium['steps']})")
        selected_examples.append(best_medium)

    if patterns['long_episodes']:
        best_long = max(patterns['long_episodes'], key=lambda x: x['reward'])
        print(f"  Long: Episode #{best_long['episode']} (Reward={best_long['reward']:.2f}, Steps={best_long['steps']})")
        selected_examples.append(best_long)

    # Strategy 4: High RL usage examples (demonstrate co-evolution)
    if patterns['high_rl_episodes']:
        best_high_rl = max(patterns['high_rl_episodes'], key=lambda x: x['reward'])
        print(f"  High RL: Episode #{best_high_rl['episode']} (RL={best_high_rl['rl_usage']:.1%}, Reward={best_high_rl['reward']:.2f})")
        selected_examples.append(best_high_rl)

    # Remove duplicates while preserving order
    seen_episodes = set()
    unique_examples = []
    for ep in selected_examples:
        if ep['episode'] not in seen_episodes:
            unique_examples.append(ep)
            seen_episodes.add(ep['episode'])

    print(f"\n✅ Selected {len(unique_examples)} unique Few-shot examples")

    return unique_examples


def generate_analysis_report(successful_episodes: List[Dict[str, Any]],
                             patterns: Dict[str, List[Dict]],
                             fewshot_examples: List[Dict[str, Any]]):
    """Generate comprehensive analysis report"""

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_file = project_root / f'CONFIG_A_SUCCESS_ANALYSIS_{timestamp}.md'

    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("# Config A Success Episode Analysis\n\n")
        f.write(f"**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Total Successful Episodes**: {len(successful_episodes)}/50 (48%)\n")
        f.write(f"**Source**: Experiment #11 - Subgoal-Level Reward Mechanism\n\n")
        f.write("---\n\n")

        # Overall statistics
        f.write("## 📊 Overall Success Statistics\n\n")
        f.write("```\n")
        f.write(f"Total Successes: {len(successful_episodes)}\n")
        f.write(f"Avg Reward: {np.mean([ep['reward'] for ep in successful_episodes]):.3f}\n")
        f.write(f"Avg Steps: {np.mean([ep['steps'] for ep in successful_episodes]):.1f}\n")
        f.write(f"Avg RL Usage: {np.mean([ep['rl_usage'] for ep in successful_episodes]):.1%}\n")
        f.write("```\n\n")

        # Step distribution
        steps = [ep['steps'] for ep in successful_episodes]
        f.write("## 📈 Step Distribution\n\n")
        f.write(f"- **Min**: {min(steps)} steps\n")
        f.write(f"- **Max**: {max(steps)} steps\n")
        f.write(f"- **Median**: {np.median(steps):.0f} steps\n")
        f.write(f"- **Std Dev**: {np.std(steps):.1f}\n\n")

        f.write("### Categories\n\n")
        f.write(f"- **Short (≤20 steps)**: {len(patterns['short_episodes'])} episodes\n")
        f.write(f"- **Medium (21-50 steps)**: {len(patterns['medium_episodes'])} episodes\n")
        f.write(f"- **Long (>50 steps)**: {len(patterns['long_episodes'])} episodes\n\n")

        # Reward analysis
        env_rewards = [ep.get('env_reward', 0) for ep in successful_episodes]
        subgoal_rewards = [ep.get('subgoal_reward', 0) for ep in successful_episodes]

        f.write("## 💰 Reward Analysis\n\n")
        f.write(f"- **Avg Environment Reward**: {np.mean(env_rewards):.3f}\n")
        f.write(f"- **Avg Subgoal Reward**: {np.mean(subgoal_rewards):.3f}\n")
        f.write(f"- **Subgoal/Total Ratio**: {np.mean(subgoal_rewards)/np.mean([ep['reward'] for ep in successful_episodes]):.1%}\n\n")

        # RL usage patterns
        f.write("## 🤖 RL Usage Patterns\n\n")
        f.write(f"- **High RL (>80%)**: {len(patterns['high_rl_episodes'])} episodes\n")
        f.write(f"- **Medium RL (50-80%)**: {len(patterns['medium_rl_episodes'])} episodes\n")
        f.write(f"- **Low RL (<50%)**: {len(patterns['low_rl_episodes'])} episodes\n\n")

        # Few-shot examples
        f.write("## 🎯 Selected Few-Shot Examples\n\n")
        f.write(f"**Total Selected**: {len(fewshot_examples)} episodes\n\n")

        for i, ep in enumerate(fewshot_examples, 1):
            f.write(f"### Example {i}: Episode #{ep['episode']}\n\n")
            f.write(f"- **Reward**: {ep['reward']:.3f}\n")
            f.write(f"- **Steps**: {ep['steps']}\n")
            f.write(f"- **RL Usage**: {ep['rl_usage']:.1%}\n")
            f.write(f"- **Efficiency**: {ep['reward']/ep['steps']:.3f} (reward/step)\n\n")

        # Recommendations
        f.write("## 💡 Recommendations for Few-Shot Learning\n\n")
        f.write("1. **Use diverse examples**: Include short, medium, and long episodes\n")
        f.write("2. **Prioritize high-reward examples**: Top performers demonstrate optimal strategies\n")
        f.write("3. **Include high RL usage examples**: Show co-evolution success\n")
        f.write("4. **Balance efficiency**: Mix efficient (high reward/step) and thorough (more steps) examples\n\n")

        f.write("---\n\n")
        f.write(f"**Report Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Next Step**: Integrate selected examples into FewShotExampleManager\n")

    print(f"\n✅ Analysis report saved to: {report_file.name}")
    return report_file


def main():
    print("\n" + "="*80)
    print("  CONFIG A SUCCESS EPISODE ANALYSIS")
    print("  Experiment #11: Extract Patterns from 24 Successful Episodes")
    print("="*80 + "\n")

    # Load Config A results
    config_a_results = load_config_a_results()

    if not config_a_results:
        print("❌ Failed to load Config A results")
        return

    print(f"✅ Loaded {len(config_a_results)} Config A episodes")

    # Filter successful episodes
    successful_episodes = [ep for ep in config_a_results if ep.get('success', False)]
    failed_episodes = [ep for ep in config_a_results if not ep.get('success', False)]

    print(f"  Successes: {len(successful_episodes)}")
    print(f"  Failures: {len(failed_episodes)}")
    print(f"  Success Rate: {len(successful_episodes)/len(config_a_results):.1%}")

    if len(successful_episodes) == 0:
        print("\n❌ No successful episodes found!")
        return

    # Analyze patterns
    patterns = analyze_success_patterns(successful_episodes)

    # Select Few-shot examples
    fewshot_examples = select_fewshot_examples(successful_episodes, patterns)

    # Generate report
    report_file = generate_analysis_report(successful_episodes, patterns, fewshot_examples)

    # Save Few-shot examples to JSON
    fewshot_file = project_root / 'experiments' / 'fewshot_examples_from_config_a.json'
    with open(fewshot_file, 'w', encoding='utf-8') as f:
        json.dump({
            'metadata': {
                'source': 'Experiment #11 Config A',
                'total_successes': len(successful_episodes),
                'selected_count': len(fewshot_examples),
                'selection_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            'examples': fewshot_examples
        }, f, indent=2, ensure_ascii=False)

    print(f"✅ Few-shot examples saved to: {fewshot_file.name}")

    print("\n" + "="*80)
    print("  ANALYSIS COMPLETE")
    print("="*80)
    print(f"\n📄 Reports Generated:")
    print(f"  1. {report_file.name}")
    print(f"  2. fewshot_examples_from_config_a.json")
    print(f"\n📊 Summary:")
    print(f"  - Analyzed {len(successful_episodes)} successful episodes")
    print(f"  - Selected {len(fewshot_examples)} Few-shot examples")
    print(f"  - Identified success patterns across step categories and RL usage")
    print(f"\n🎯 Next Step: Integrate examples into FewShotExampleManager for future experiments\n")


if __name__ == "__main__":
    main()

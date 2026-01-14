"""
Learning Curve Analysis Script

生成学习曲线可视化,解释长期训练的性能变化:
- 为什么Exp#18 (200 eps)的成功率(58.5%)低于Exp#12 (100 eps, 89%)?
- RL policy是否真的在学习?
- 是否存在过拟合或灾难性遗忘?

输出:
1. 学习曲线图 (success rate over episodes)
2. 奖励曲线图 (reward over episodes)
3. RL使用率曲线 (RL usage over episodes)
4. 统计分析报告

用于论文的Discussion section
"""

import json
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Dict, List, Tuple
import pandas as pd
from scipy.ndimage import uniform_filter1d  # For moving average


class LearningCurveAnalyzer:
    """学习曲线分析器"""

    def __init__(self, results_dir: str = 'experiments/results'):
        """
        初始化分析器

        Args:
            results_dir: 实验结果目录
        """
        self.results_dir = Path(results_dir)
        self.server_results_dir = Path('server_downloads/experiments/results')

    def load_experiment(self, filename: str) -> List[Dict]:
        """
        加载实验数据

        Args:
            filename: JSON文件名

        Returns:
            episodes列表
        """
        # Try local first
        filepath = self.results_dir / filename
        if not filepath.exists():
            # Try server downloads
            filepath = self.server_results_dir / filename

        if not filepath.exists():
            raise FileNotFoundError(f"File not found: {filename}")

        with open(filepath, 'r') as f:
            data = json.load(f)

        # Extract episodes
        if isinstance(data, dict):
            all_episodes = []
            for key, episodes in data.items():
                if isinstance(episodes, list):
                    all_episodes.extend(episodes)
        elif isinstance(data, list):
            all_episodes = data
        else:
            raise ValueError(f"Unexpected data format in {filename}")

        return all_episodes

    def compute_moving_average(
        self,
        values: List[float],
        window_size: int = 20
    ) -> Tuple[List[float], List[float]]:
        """
        计算移动平均

        Args:
            values: 原始值列表
            window_size: 窗口大小

        Returns:
            (smoothed_values, x_indices)
        """
        smoothed = uniform_filter1d(values, size=window_size, mode='nearest')
        x = list(range(len(smoothed)))

        return smoothed, x

    def plot_learning_curves(
        self,
        experiments: Dict[str, List[Dict]],
        output_path: str
    ):
        """
        绘制所有实验的学习曲线

        Args:
            experiments: 实验数据字典 {exp_id: episodes}
            output_path: 输出文件路径
        """
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))

        # Colors for different experiments
        colors = {
            'Exp12': '#1f77b4',
            'Exp18': '#ff7f0e',
            'Exp19': '#2ca02c',
            'Exp20': '#d62728',
            'Exp15': '#9467bd'
        }

        window_size = 20

        # Plot 1: Success Rate Over Time
        ax1 = axes[0, 0]
        for exp_id, episodes in experiments.items():
            success_values = [1 if ep.get('success', False) else 0 for ep in episodes]
            smoothed, x = self.compute_moving_average(success_values, window_size)

            ax1.plot(x, np.array(smoothed) * 100, label=exp_id,
                    color=colors.get(exp_id, 'gray'), linewidth=2, alpha=0.8)

        ax1.set_xlabel('Episode', fontsize=12)
        ax1.set_ylabel('Success Rate (%) - 20-ep MA', fontsize=12)
        ax1.set_title('Learning Curve: Success Rate Over Episodes', fontsize=14, fontweight='bold')
        ax1.legend(fontsize=10)
        ax1.grid(True, alpha=0.3)

        # Plot 2: Average Reward Over Time
        ax2 = axes[0, 1]
        for exp_id, episodes in experiments.items():
            reward_values = [ep.get('reward', 0) for ep in episodes]
            smoothed, x = self.compute_moving_average(reward_values, window_size)

            ax2.plot(x, smoothed, label=exp_id,
                    color=colors.get(exp_id, 'gray'), linewidth=2, alpha=0.8)

        ax2.set_xlabel('Episode', fontsize=12)
        ax2.set_ylabel('Average Reward - 20-ep MA', fontsize=12)
        ax2.set_title('Learning Curve: Reward Over Episodes', fontsize=14, fontweight='bold')
        ax2.legend(fontsize=10)
        ax2.grid(True, alpha=0.3)

        # Plot 3: RL Usage Over Time
        ax3 = axes[1, 0]
        for exp_id, episodes in experiments.items():
            rl_usage_values = [ep.get('rl_usage', 0) for ep in episodes]
            smoothed, x = self.compute_moving_average(rl_usage_values, window_size)

            ax3.plot(x, smoothed, label=exp_id,
                    color=colors.get(exp_id, 'gray'), linewidth=2, alpha=0.8)

        ax3.set_xlabel('Episode', fontsize=12)
        ax3.set_ylabel('RL Usage (%) - 20-ep MA', fontsize=12)
        ax3.set_title('RL Policy Utilization Over Episodes', fontsize=14, fontweight='bold')
        ax3.legend(fontsize=10)
        ax3.grid(True, alpha=0.3)

        # Plot 4: Steps Per Episode Over Time
        ax4 = axes[1, 1]
        for exp_id, episodes in experiments.items():
            steps_values = [ep.get('steps', 0) for ep in episodes]
            smoothed, x = self.compute_moving_average(steps_values, window_size)

            ax4.plot(x, smoothed, label=exp_id,
                    color=colors.get(exp_id, 'gray'), linewidth=2, alpha=0.8)

        ax4.set_xlabel('Episode', fontsize=12)
        ax4.set_ylabel('Steps Per Episode - 20-ep MA', fontsize=12)
        ax4.set_title('Efficiency: Steps Over Episodes', fontsize=14, fontweight='bold')
        ax4.legend(fontsize=10)
        ax4.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        print(f"✓ Learning curves saved to: {output_path}")

    def analyze_performance_degradation(
        self,
        episodes: List[Dict],
        exp_id: str
    ) -> Dict:
        """
        分析性能下降原因

        Args:
            episodes: Episode列表
            exp_id: 实验ID

        Returns:
            分析结果字典
        """
        total = len(episodes)

        # 分成前半和后半
        mid = total // 2
        first_half = episodes[:mid]
        second_half = episodes[mid:]

        # 统计
        first_success = sum(1 for ep in first_half if ep.get('success', False))
        second_success = sum(1 for ep in second_half if ep.get('success', False))

        first_rate = first_success / len(first_half) * 100 if first_half else 0
        second_rate = second_success / len(second_half) * 100 if second_half else 0

        # 奖励
        first_reward = np.mean([ep.get('reward', 0) for ep in first_half])
        second_reward = np.mean([ep.get('reward', 0) for ep in second_half])

        # RL使用率
        first_rl = np.mean([ep.get('rl_usage', 0) for ep in first_half])
        second_rl = np.mean([ep.get('rl_usage', 0) for ep in second_half])

        # 趋势分析
        degradation = first_rate - second_rate
        if degradation > 10:
            trend = "Significant degradation (>10%)"
        elif degradation > 5:
            trend = "Moderate degradation (5-10%)"
        elif degradation < -10:
            trend = "Significant improvement (>10%)"
        elif degradation < -5:
            trend = "Moderate improvement (5-10%)"
        else:
            trend = "Stable performance (<5% change)"

        return {
            'exp_id': exp_id,
            'total_episodes': total,
            'first_half': {
                'episodes': len(first_half),
                'success_rate': first_rate,
                'avg_reward': first_reward,
                'avg_rl_usage': first_rl
            },
            'second_half': {
                'episodes': len(second_half),
                'success_rate': second_rate,
                'avg_reward': second_reward,
                'avg_rl_usage': second_rl
            },
            'degradation': degradation,
            'trend': trend
        }

    def generate_markdown_report(
        self,
        analyses: Dict[str, Dict]
    ) -> str:
        """
        生成Markdown分析报告

        Args:
            analyses: 所有实验的分析结果

        Returns:
            Markdown报告字符串
        """
        report = "# Learning Curve Analysis Report\n\n"
        report += f"**Generated**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        report += "---\n\n"

        report += "## Performance Over Time Analysis\n\n"

        for exp_id in sorted(analyses.keys()):
            analysis = analyses[exp_id]

            report += f"### {exp_id}\n\n"

            report += f"**Overall**: {analysis['total_episodes']} episodes\n\n"

            # First half
            fh = analysis['first_half']
            report += f"**First Half** (episodes 1-{fh['episodes']}):\n"
            report += f"- Success Rate: {fh['success_rate']:.1f}%\n"
            report += f"- Avg Reward: {fh['avg_reward']:.3f}\n"
            report += f"- Avg RL Usage: {fh['avg_rl_usage']:.1f}%\n\n"

            # Second half
            sh = analysis['second_half']
            report += f"**Second Half** (episodes {fh['episodes']+1}-{analysis['total_episodes']}):\n"
            report += f"- Success Rate: {sh['success_rate']:.1f}%\n"
            report += f"- Avg Reward: {sh['avg_reward']:.3f}\n"
            report += f"- Avg RL Usage: {sh['avg_rl_usage']:.1f}%\n\n"

            # Trend
            report += f"**Trend**: {analysis['trend']}\n"
            report += f"- Performance Change: {-analysis['degradation']:.1f}% "
            report += f"({'improvement' if analysis['degradation'] < 0 else 'degradation'})\n\n"

            # Interpretation
            if analysis['degradation'] > 10:
                report += "**Interpretation**: Significant performance degradation suggests:\n"
                report += "- Possible task difficulty increase over time\n"
                report += "- Potential overfitting to early task distribution\n"
                report += "- Need for continuous exploration strategies\n\n"
            elif analysis['degradation'] < -10:
                report += "**Interpretation**: Significant improvement suggests:\n"
                report += "- Effective learning and policy improvement\n"
                report += "- Good generalization to new tasks\n"
                report += "- Successful RL integration\n\n"
            else:
                report += "**Interpretation**: Stable performance suggests:\n"
                report += "- Consistent task difficulty\n"
                report += "- Robust policy learning\n"
                report += "- Good architectural design\n\n"

            report += "---\n\n"

        return report


def main():
    """Main execution"""
    print("\n" + "="*80)
    print("  LEARNING CURVE ANALYSIS")
    print("="*80 + "\n")

    analyzer = LearningCurveAnalyzer()

    # Load experiments
    experiments_to_load = {
        'Exp12': 'exp12_fewshot_validation_20251227_111534.json',
        'Exp15': 'exp15_extended_config_a_20251227_104540.json',
        'Exp18': 'exp18_long_term_learning_20251227_184730.json',
        'Exp19': 'exp19_multi_seed_validation_20251227_182228.json',
        'Exp20': 'exp20_fewshot_stages_20251228_151729.json',
    }

    experiments = {}
    print("Loading experiments...\n")
    for exp_id, filename in experiments_to_load.items():
        try:
            episodes = analyzer.load_experiment(filename)
            experiments[exp_id] = episodes
            print(f"✓ Loaded {exp_id}: {len(episodes)} episodes")
        except Exception as e:
            print(f"⚠️ Could not load {exp_id}: {e}")

    print("\n" + "─"*80 + "\n")

    # Plot learning curves
    print("Generating learning curves...\n")
    analyzer.plot_learning_curves(
        experiments,
        'visualizations/learning_curves.pdf'
    )

    print("\n" + "─"*80 + "\n")

    # Analyze performance degradation
    print("Analyzing performance trends...\n")
    analyses = {}
    for exp_id, episodes in experiments.items():
        analysis = analyzer.analyze_performance_degradation(episodes, exp_id)
        analyses[exp_id] = analysis
        print(f"✓ Analyzed {exp_id}: {analysis['trend']}")

    print("\n" + "─"*80 + "\n")

    # Generate report
    print("Generating analysis report...\n")
    markdown_report = analyzer.generate_markdown_report(analyses)
    with open('experiments/results/LEARNING_CURVE_ANALYSIS.md', 'w') as f:
        f.write(markdown_report)
    print("✓ Report saved: experiments/results/LEARNING_CURVE_ANALYSIS.md")

    print("\n" + "="*80)
    print("  Analysis Complete!")
    print("="*80)
    print("\nGenerated files:")
    print("  1. visualizations/learning_curves.pdf")
    print("  2. experiments/results/LEARNING_CURVE_ANALYSIS.md")
    print("\nUse these in your paper's Discussion section!")


if __name__ == '__main__':
    main()

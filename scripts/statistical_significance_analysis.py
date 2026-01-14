"""
Statistical Significance Analysis for All Experiments

为所有主要实验结果添加:
1. 95%置信区间 (Confidence Intervals)
2. t-test显著性检验 (t-statistics and p-values)
3. Effect size (Cohen's d)
4. 成功率的二项分布检验

输出:
- 完整的统计报告 (Markdown格式)
- LaTeX表格 (可直接用于论文)
- 图表 (置信区间可视化)

用于论文的Results section和supplementary materials
"""

import json
import numpy as np
from scipy import stats
from scipy.stats import t as t_dist
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Dict, List, Tuple
import pandas as pd


class StatisticalAnalyzer:
    """统计显著性分析器"""

    def __init__(self, results_dir: str = 'experiments/results'):
        """
        初始化分析器

        Args:
            results_dir: 实验结果目录
        """
        self.results_dir = Path(results_dir)
        self.experiments = {}

    def load_experiment_data(self, exp_id: str, filename: str):
        """
        加载实验数据

        Args:
            exp_id: 实验ID (e.g., 'Exp12')
            filename: JSON文件名
        """
        filepath = self.results_dir / filename

        with open(filepath, 'r') as f:
            data = json.load(f)

        # 提取episodes
        if isinstance(data, dict):
            # 处理嵌套结构
            all_episodes = []
            for key, episodes in data.items():
                if isinstance(episodes, list):
                    all_episodes.extend(episodes)
        elif isinstance(data, list):
            all_episodes = data
        else:
            raise ValueError(f"Unexpected data format in {filename}")

        self.experiments[exp_id] = {
            'episodes': all_episodes,
            'filename': filename
        }

        print(f"✓ Loaded {exp_id}: {len(all_episodes)} episodes from {filename}")

    def compute_confidence_interval(
        self,
        data: List[float],
        confidence: float = 0.95
    ) -> Tuple[float, float, float]:
        """
        计算置信区间

        Args:
            data: 数据点列表
            confidence: 置信水平 (default: 0.95)

        Returns:
            (mean, ci_lower, ci_upper)
        """
        n = len(data)
        mean = np.mean(data)
        std_err = stats.sem(data)  # Standard error of the mean

        # t分布的临界值
        df = n - 1
        t_critical = t_dist.ppf((1 + confidence) / 2, df)

        # 置信区间
        margin = t_critical * std_err
        ci_lower = mean - margin
        ci_upper = mean + margin

        return mean, ci_lower, ci_upper

    def perform_ttest(
        self,
        group1: List[float],
        group2: List[float]
    ) -> Dict:
        """
        执行t-test

        Args:
            group1: 第一组数据
            group2: 第二组数据

        Returns:
            统计结果字典
        """
        # Independent samples t-test
        t_stat, p_value = stats.ttest_ind(group1, group2)

        # Effect size (Cohen's d)
        mean1 = np.mean(group1)
        mean2 = np.mean(group2)
        std1 = np.std(group1, ddof=1)
        std2 = np.std(group2, ddof=1)

        pooled_std = np.sqrt(((len(group1) - 1) * std1**2 +
                              (len(group2) - 1) * std2**2) /
                             (len(group1) + len(group2) - 2))

        cohens_d = (mean1 - mean2) / pooled_std if pooled_std > 0 else 0

        return {
            't_statistic': t_stat,
            'p_value': p_value,
            'cohens_d': cohens_d,
            'df': len(group1) + len(group2) - 2,
            'mean1': mean1,
            'mean2': mean2,
            'significant': p_value < 0.05
        }

    def binomial_test_success_rate(
        self,
        success_count: int,
        total: int,
        null_hypothesis: float = 0.5
    ) -> Dict:
        """
        二项分布检验 (用于成功率)

        Args:
            success_count: 成功次数
            total: 总次数
            null_hypothesis: 零假设成功率 (default: 0.5, 即随机)

        Returns:
            统计结果字典
        """
        p_value = stats.binom_test(success_count, total, null_hypothesis, alternative='greater')

        success_rate = success_count / total

        # Wilson score interval (更准确的置信区间)
        from statsmodels.stats.proportion import proportion_confint
        ci_lower, ci_upper = proportion_confint(success_count, total, alpha=0.05, method='wilson')

        return {
            'success_rate': success_rate,
            'success_count': success_count,
            'total': total,
            'p_value': p_value,
            'ci_lower': ci_lower,
            'ci_upper': ci_upper,
            'significant_vs_random': p_value < 0.05
        }

    def analyze_experiment(self, exp_id: str) -> Dict:
        """
        分析单个实验

        Args:
            exp_id: 实验ID

        Returns:
            统计分析结果
        """
        episodes = self.experiments[exp_id]['episodes']

        # 提取数据
        success_list = [1 if ep.get('success', False) else 0 for ep in episodes]
        reward_list = [ep.get('reward', 0) for ep in episodes]
        steps_list = [ep.get('steps', 0) for ep in episodes]

        # 成功率统计
        success_stats = self.binomial_test_success_rate(
            success_count=sum(success_list),
            total=len(success_list)
        )

        # 奖励统计
        reward_mean, reward_ci_lower, reward_ci_upper = self.compute_confidence_interval(reward_list)

        # 步数统计
        steps_mean, steps_ci_lower, steps_ci_upper = self.compute_confidence_interval(steps_list)

        return {
            'exp_id': exp_id,
            'total_episodes': len(episodes),
            'success': success_stats,
            'reward': {
                'mean': reward_mean,
                'ci_lower': reward_ci_lower,
                'ci_upper': reward_ci_upper,
                'std': np.std(reward_list, ddof=1),
                'median': np.median(reward_list)
            },
            'steps': {
                'mean': steps_mean,
                'ci_lower': steps_ci_lower,
                'ci_upper': steps_ci_upper,
                'std': np.std(steps_list, ddof=1),
                'median': np.median(steps_list)
            }
        }

    def compare_experiments(self, exp_id1: str, exp_id2: str) -> Dict:
        """
        比较两个实验

        Args:
            exp_id1: 第一个实验ID
            exp_id2: 第二个实验ID

        Returns:
            比较结果
        """
        eps1 = self.experiments[exp_id1]['episodes']
        eps2 = self.experiments[exp_id2]['episodes']

        # 提取数据
        rewards1 = [ep.get('reward', 0) for ep in eps1]
        rewards2 = [ep.get('reward', 0) for ep in eps2]

        success1 = [1 if ep.get('success', False) else 0 for ep in eps1]
        success2 = [1 if ep.get('success', False) else 0 for ep in eps2]

        # t-test on rewards
        reward_test = self.perform_ttest(rewards1, rewards2)

        # t-test on success (as binary)
        success_test = self.perform_ttest(success1, success2)

        return {
            'exp1': exp_id1,
            'exp2': exp_id2,
            'reward_comparison': reward_test,
            'success_comparison': success_test
        }

    def generate_latex_table(self, analyses: Dict[str, Dict]) -> str:
        """
        生成LaTeX表格

        Args:
            analyses: 所有实验的分析结果

        Returns:
            LaTeX表格字符串
        """
        latex = r"""\begin{table}[t]
\centering
\caption{Experimental Results with Statistical Significance}
\label{tab:results_with_stats}
\begin{tabular}{lcccc}
\toprule
\textbf{Experiment} & \textbf{Episodes} & \textbf{Success Rate} & \textbf{Avg Reward} & \textbf{p-value} \\
\midrule
"""

        for exp_id in sorted(analyses.keys()):
            analysis = analyses[exp_id]

            success_rate = analysis['success']['success_rate'] * 100
            ci_lower = analysis['success']['ci_lower'] * 100
            ci_upper = analysis['success']['ci_upper'] * 100

            reward_mean = analysis['reward']['mean']
            reward_ci_lower = analysis['reward']['ci_lower']
            reward_ci_upper = analysis['reward']['ci_upper']

            p_value = analysis['success']['p_value']
            p_str = f"{p_value:.4f}" if p_value >= 0.0001 else "<0.0001"

            latex += f"{exp_id} & "
            latex += f"{analysis['total_episodes']} & "
            latex += f"{success_rate:.1f}\\% ({ci_lower:.1f}, {ci_upper:.1f}) & "
            latex += f"{reward_mean:.2f} ({reward_ci_lower:.2f}, {reward_ci_upper:.2f}) & "
            latex += f"{p_str} \\\\\n"

        latex += r"""\bottomrule
\end{tabular}
\end{table}
"""

        return latex

    def plot_confidence_intervals(self, analyses: Dict[str, Dict], output_path: str):
        """
        绘制置信区间图

        Args:
            analyses: 所有实验的分析结果
            output_path: 输出文件路径
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        experiments = sorted(analyses.keys())
        x_pos = np.arange(len(experiments))

        # Success Rate plot
        success_rates = [analyses[exp]['success']['success_rate'] * 100 for exp in experiments]
        success_ci_lower = [analyses[exp]['success']['ci_lower'] * 100 for exp in experiments]
        success_ci_upper = [analyses[exp]['success']['ci_upper'] * 100 for exp in experiments]

        yerr_lower = [success_rates[i] - success_ci_lower[i] for i in range(len(experiments))]
        yerr_upper = [success_ci_upper[i] - success_rates[i] for i in range(len(experiments))]

        ax1.bar(x_pos, success_rates, yerr=[yerr_lower, yerr_upper],
                capsize=5, color='skyblue', edgecolor='black', alpha=0.7)
        ax1.set_xticks(x_pos)
        ax1.set_xticklabels(experiments, rotation=45, ha='right')
        ax1.set_ylabel('Success Rate (%)')
        ax1.set_title('Success Rate with 95% Confidence Intervals')
        ax1.grid(axis='y', alpha=0.3)

        # Reward plot
        rewards = [analyses[exp]['reward']['mean'] for exp in experiments]
        reward_ci_lower = [analyses[exp]['reward']['ci_lower'] for exp in experiments]
        reward_ci_upper = [analyses[exp]['reward']['ci_upper'] for exp in experiments]

        yerr_lower = [rewards[i] - reward_ci_lower[i] for i in range(len(experiments))]
        yerr_upper = [reward_ci_upper[i] - rewards[i] for i in range(len(experiments))]

        ax2.bar(x_pos, rewards, yerr=[yerr_lower, yerr_upper],
                capsize=5, color='lightcoral', edgecolor='black', alpha=0.7)
        ax2.set_xticks(x_pos)
        ax2.set_xticklabels(experiments, rotation=45, ha='right')
        ax2.set_ylabel('Average Reward')
        ax2.set_title('Average Reward with 95% Confidence Intervals')
        ax2.grid(axis='y', alpha=0.3)

        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        print(f"✓ Plot saved to: {output_path}")

    def generate_markdown_report(self, analyses: Dict[str, Dict], comparisons: List[Dict]) -> str:
        """
        生成Markdown统计报告

        Args:
            analyses: 所有实验的分析结果
            comparisons: 实验对比结果

        Returns:
            Markdown报告字符串
        """
        report = "# Statistical Significance Analysis Report\n\n"
        report += f"**Generated**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        report += "---\n\n"

        report += "## Individual Experiment Statistics\n\n"

        for exp_id in sorted(analyses.keys()):
            analysis = analyses[exp_id]

            report += f"### {exp_id}\n\n"
            report += f"**Episodes**: {analysis['total_episodes']}\n\n"

            # Success Rate
            s = analysis['success']
            report += f"**Success Rate**:\n"
            report += f"- Rate: {s['success_rate']*100:.1f}% ({s['success_count']}/{s['total']})\n"
            report += f"- 95% CI: [{s['ci_lower']*100:.1f}%, {s['ci_upper']*100:.1f}%]\n"
            report += f"- p-value (vs random 50%): {s['p_value']:.6f}\n"
            report += f"- Significant: {'✓ YES' if s['significant_vs_random'] else '✗ NO'}\n\n"

            # Reward
            r = analysis['reward']
            report += f"**Reward**:\n"
            report += f"- Mean: {r['mean']:.3f}\n"
            report += f"- 95% CI: [{r['ci_lower']:.3f}, {r['ci_upper']:.3f}]\n"
            report += f"- Std Dev: {r['std']:.3f}\n"
            report += f"- Median: {r['median']:.3f}\n\n"

            # Steps
            st = analysis['steps']
            report += f"**Steps**:\n"
            report += f"- Mean: {st['mean']:.1f}\n"
            report += f"- 95% CI: [{st['ci_lower']:.1f}, {st['ci_upper']:.1f}]\n"
            report += f"- Std Dev: {st['std']:.1f}\n"
            report += f"- Median: {st['median']:.1f}\n\n"

            report += "---\n\n"

        report += "## Pairwise Comparisons (t-tests)\n\n"

        for comp in comparisons:
            exp1 = comp['exp1']
            exp2 = comp['exp2']

            report += f"### {exp1} vs {exp2}\n\n"

            # Reward comparison
            rc = comp['reward_comparison']
            report += f"**Reward Comparison**:\n"
            report += f"- {exp1} mean: {rc['mean1']:.3f}\n"
            report += f"- {exp2} mean: {rc['mean2']:.3f}\n"
            report += f"- Difference: {rc['mean1'] - rc['mean2']:.3f}\n"
            report += f"- t({rc['df']}) = {rc['t_statistic']:.2f}, p = {rc['p_value']:.6f}\n"
            report += f"- Cohen's d: {rc['cohens_d']:.3f}\n"
            report += f"- Significant: {'✓ YES' if rc['significant'] else '✗ NO'}\n\n"

            # Success comparison
            sc = comp['success_comparison']
            report += f"**Success Rate Comparison**:\n"
            report += f"- {exp1} mean: {sc['mean1']*100:.1f}%\n"
            report += f"- {exp2} mean: {sc['mean2']*100:.1f}%\n"
            report += f"- Difference: {(sc['mean1'] - sc['mean2'])*100:.1f}%\n"
            report += f"- t({sc['df']}) = {sc['t_statistic']:.2f}, p = {sc['p_value']:.6f}\n"
            report += f"- Cohen's d: {sc['cohens_d']:.3f}\n"
            report += f"- Significant: {'✓ YES' if sc['significant'] else '✗ NO'}\n\n"

            report += "---\n\n"

        return report


def main():
    """Main execution"""
    print("\n" + "="*80)
    print("  STATISTICAL SIGNIFICANCE ANALYSIS")
    print("="*80 + "\n")

    analyzer = StatisticalAnalyzer()

    # Load all available experiments
    experiments_to_load = {
        'Exp11': 'exp11_subgoal_rewards_20251226_160136.json',
        'Exp12': 'exp12_fewshot_validation_20251227_111534.json',
        'Exp13': 'exp13_config_b_pure_llm_20251227_115110.json',
        'Exp15': 'exp15_extended_config_a_20251227_104540.json',
    }

    # Load server results
    server_results_dir = Path('server_downloads/experiments/results')
    if server_results_dir.exists():
        experiments_to_load.update({
            'Exp18': '../server_downloads/experiments/results/exp18_long_term_learning_20251227_184730.json',
            'Exp19': '../server_downloads/experiments/results/exp19_multi_seed_validation_20251227_182228.json',
            'Exp20': '../server_downloads/experiments/results/exp20_fewshot_stages_20251228_151729.json',
        })

    # Load experiments
    for exp_id, filename in experiments_to_load.items():
        try:
            analyzer.load_experiment_data(exp_id, filename)
        except Exception as e:
            print(f"⚠️ Could not load {exp_id}: {e}")

    print("\n" + "─"*80 + "\n")

    # Analyze each experiment
    print("Analyzing individual experiments...\n")
    analyses = {}
    for exp_id in analyzer.experiments.keys():
        analyses[exp_id] = analyzer.analyze_experiment(exp_id)
        print(f"✓ Analyzed {exp_id}")

    print("\n" + "─"*80 + "\n")

    # Perform pairwise comparisons
    print("Performing pairwise comparisons...\n")
    comparisons = []

    # Key comparisons for the paper
    comparison_pairs = [
        ('Exp12', 'Exp11'),  # Few-shot vs Baseline
        ('Exp12', 'Exp13'),  # Full System vs Pure LLM
        ('Exp20', 'Exp18'),  # Staged few-shot vs Long-term
        ('Exp15', 'Exp12'),  # Extended vs Standard
    ]

    for exp1, exp2 in comparison_pairs:
        if exp1 in analyzer.experiments and exp2 in analyzer.experiments:
            comp = analyzer.compare_experiments(exp1, exp2)
            comparisons.append(comp)
            print(f"✓ Compared {exp1} vs {exp2}")

    print("\n" + "─"*80 + "\n")

    # Generate outputs
    print("Generating outputs...\n")

    # Markdown report
    markdown_report = analyzer.generate_markdown_report(analyses, comparisons)
    with open('experiments/results/STATISTICAL_ANALYSIS_REPORT.md', 'w') as f:
        f.write(markdown_report)
    print("✓ Markdown report saved: experiments/results/STATISTICAL_ANALYSIS_REPORT.md")

    # LaTeX table
    latex_table = analyzer.generate_latex_table(analyses)
    with open('paper/tables/results_with_stats.tex', 'w') as f:
        f.write(latex_table)
    print("✓ LaTeX table saved: paper/tables/results_with_stats.tex")

    # Plot
    analyzer.plot_confidence_intervals(analyses, 'visualizations/confidence_intervals.pdf')
    print("✓ Plot saved: visualizations/confidence_intervals.pdf")

    print("\n" + "="*80)
    print("  Statistical Analysis Complete!")
    print("="*80)
    print("\nGenerated files:")
    print("  1. experiments/results/STATISTICAL_ANALYSIS_REPORT.md")
    print("  2. paper/tables/results_with_stats.tex")
    print("  3. visualizations/confidence_intervals.pdf")
    print("\nUse these in your paper's Results section!")


if __name__ == '__main__':
    main()

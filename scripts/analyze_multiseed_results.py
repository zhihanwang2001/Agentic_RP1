"""
================================================================================
Multi-seed Results Analysis Script
================================================================================

PURPOSE:
    Analyze results from multi-seed validation experiments (Exp#30, 31, 32)
    to compute:
    - Mean ± Standard Deviation across seeds
    - 95% Confidence Intervals
    - Statistical significance tests
    - Publication-quality figures and tables

EXPERIMENTS ANALYZED:
    - Exp#30: Full System with seed=42 (baseline)
    - Exp#31: Full System with seed=123
    - Exp#32: Full System with seed=456

OUTPUT:
    1. Statistical summary (mean, std, CI)
    2. LaTeX table for paper
    3. Comparison plots
    4. Reproducibility analysis

USAGE:
    python scripts/analyze_multiseed_results.py

================================================================================
"""

import json
import numpy as np
from pathlib import Path
from typing import Dict, List, Any, Tuple
import matplotlib.pyplot as plt
from scipy import stats
from datetime import datetime
import sys

class MultiSeedAnalyzer:
    """Analyzer for multi-seed validation results"""

    def __init__(self, results_dir: str = 'experiments/results'):
        """
        Initialize analyzer

        Args:
            results_dir: Directory containing result JSON files
        """
        self.results_dir = Path(results_dir)
        self.seeds = [42, 123, 456]
        self.experiment_ids = [30, 31, 32]

        # Results storage
        self.seed_results = {}  # seed -> results
        self.loaded = False

    def load_results(self) -> bool:
        """
        Load results from all three seed experiments

        Returns:
            True if all results loaded successfully
        """
        print("\n" + "="*80)
        print("  LOADING MULTI-SEED RESULTS")
        print("="*80 + "\n")

        success = True

        for exp_id, seed in zip(self.experiment_ids, self.seeds):
            print(f"Loading Exp#{exp_id} (seed={seed})...")

            # Find result file for this experiment
            pattern = f"exp{exp_id}_multiseed_seed{seed}_*.json"
            matching_files = list(self.results_dir.glob(pattern))

            if not matching_files:
                print(f"  ✗ No result file found matching pattern: {pattern}")
                success = False
                continue

            # Use most recent file if multiple exist
            result_file = max(matching_files, key=lambda p: p.stat().st_mtime)
            print(f"  ✓ Found: {result_file.name}")

            # Load JSON
            try:
                with open(result_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                self.seed_results[seed] = data
                print(f"    Episodes: {data.get('total_episodes', 'N/A')}")
                print(f"    Success rate: {data.get('success_rate', 0)*100:.1f}%")

            except Exception as e:
                print(f"  ✗ Error loading file: {e}")
                success = False

        print()

        if success and len(self.seed_results) == 3:
            print("✓ All three seed results loaded successfully")
            self.loaded = True
        else:
            print(f"✗ Only loaded {len(self.seed_results)}/3 seed results")
            self.loaded = False

        print("="*80 + "\n")
        return success

    def compute_statistics(self) -> Dict[str, Any]:
        """
        Compute statistical summary across seeds

        Returns:
            Dictionary with mean, std, CI for all metrics
        """
        if not self.loaded:
            print("Error: Results not loaded. Call load_results() first.")
            return {}

        print("\n" + "="*80)
        print("  COMPUTING STATISTICS")
        print("="*80 + "\n")

        # Extract metrics from each seed
        success_rates = []
        avg_rewards = []
        avg_steps = []
        avg_rl_usage = []

        for seed in self.seeds:
            if seed not in self.seed_results:
                continue

            data = self.seed_results[seed]
            success_rates.append(data.get('success_rate', 0) * 100)
            avg_rewards.append(data.get('avg_reward', 0))
            avg_steps.append(data.get('avg_steps', 0))
            avg_rl_usage.append(data.get('avg_rl_usage', 0))

        # Convert to numpy arrays
        success_rates = np.array(success_rates)
        avg_rewards = np.array(avg_rewards)
        avg_steps = np.array(avg_steps)
        avg_rl_usage = np.array(avg_rl_usage)

        # Compute statistics
        def compute_stats(values: np.ndarray, name: str) -> Dict[str, float]:
            """Compute mean, std, CI for a metric"""
            mean = np.mean(values)
            std = np.std(values, ddof=1)  # Sample std
            sem = stats.sem(values)  # Standard error of mean

            # 95% confidence interval
            ci_95 = stats.t.interval(0.95, len(values)-1, loc=mean, scale=sem)

            print(f"{name}:")
            print(f"  Values: {values}")
            print(f"  Mean: {mean:.3f}")
            print(f"  Std: {std:.3f}")
            print(f"  95% CI: [{ci_95[0]:.3f}, {ci_95[1]:.3f}]")
            print()

            return {
                'values': values.tolist(),
                'mean': float(mean),
                'std': float(std),
                'sem': float(sem),
                'ci_95_low': float(ci_95[0]),
                'ci_95_high': float(ci_95[1])
            }

        stats_summary = {
            'success_rate': compute_stats(success_rates, "Success Rate (%)"),
            'avg_reward': compute_stats(avg_rewards, "Average Reward"),
            'avg_steps': compute_stats(avg_steps, "Average Steps"),
            'avg_rl_usage': compute_stats(avg_rl_usage, "Average RL Usage (%)")
        }

        print("="*80 + "\n")
        return stats_summary

    def generate_latex_table(self, stats: Dict[str, Any]) -> str:
        """
        Generate LaTeX table for paper

        Args:
            stats: Statistics dictionary from compute_statistics()

        Returns:
            LaTeX table string
        """
        print("\n" + "="*80)
        print("  GENERATING LATEX TABLE")
        print("="*80 + "\n")

        sr_mean = stats['success_rate']['mean']
        sr_std = stats['success_rate']['std']
        sr_ci_low = stats['success_rate']['ci_95_low']
        sr_ci_high = stats['success_rate']['ci_95_high']

        reward_mean = stats['avg_reward']['mean']
        reward_std = stats['avg_reward']['std']

        steps_mean = stats['avg_steps']['mean']
        steps_std = stats['avg_steps']['std']

        rl_mean = stats['avg_rl_usage']['mean']
        rl_std = stats['avg_rl_usage']['std']

        latex = r"""
\begin{table}[t]
\centering
\caption{Multi-seed Validation Results for Full System}
\label{tab:multiseed}
\begin{tabular}{lcccc}
\toprule
\textbf{Seed} & \textbf{Success Rate (\%)} & \textbf{Avg Reward} & \textbf{Avg Steps} & \textbf{RL Usage (\%)} \\
\midrule
"""

        # Add individual seed results
        for seed in self.seeds:
            if seed not in self.seed_results:
                continue

            data = self.seed_results[seed]
            sr = data.get('success_rate', 0) * 100
            reward = data.get('avg_reward', 0)
            steps = data.get('avg_steps', 0)
            rl = data.get('avg_rl_usage', 0)

            latex += f"{seed:3d} & {sr:5.1f} & {reward:5.3f} & {steps:5.1f} & {rl:5.1f} \\\\\n"

        latex += r"""\midrule
"""

        # Add mean ± std
        latex += r"""\textbf{Mean $\pm$ Std} & """
        latex += f"${sr_mean:.1f} \\pm {sr_std:.1f}$ & "
        latex += f"${reward_mean:.3f} \\pm {reward_std:.3f}$ & "
        latex += f"${steps_mean:.1f} \\pm {steps_std:.1f}$ & "
        latex += f"${rl_mean:.1f} \\pm {rl_std:.1f}$ \\\\\n"

        # Add 95% CI
        latex += r"""\textbf{95\% CI} & """
        latex += f"$[{sr_ci_low:.1f}, {sr_ci_high:.1f}]$ & "
        latex += "--- & --- & --- \\\\\n"

        latex += r"""\bottomrule
\end{tabular}
\end{table}
"""

        print("LaTeX table generated:")
        print(latex)
        print("="*80 + "\n")

        return latex

    def save_latex_table(self, latex: str, output_file: str = 'experiments/results/multiseed_table.tex'):
        """Save LaTeX table to file"""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(latex)

        print(f"✓ LaTeX table saved to: {output_path}")

    def plot_comparison(self, stats: Dict[str, Any], output_file: str = 'experiments/results/multiseed_comparison.png'):
        """
        Generate comparison plot

        Args:
            stats: Statistics dictionary
            output_file: Output file path
        """
        print("\n" + "="*80)
        print("  GENERATING COMPARISON PLOT")
        print("="*80 + "\n")

        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        fig.suptitle('Multi-seed Validation: Full System Performance', fontsize=16, fontweight='bold')

        metrics = [
            ('success_rate', 'Success Rate (%)', axes[0, 0]),
            ('avg_reward', 'Average Reward', axes[0, 1]),
            ('avg_steps', 'Average Steps', axes[1, 0]),
            ('avg_rl_usage', 'RL Usage (%)', axes[1, 1])
        ]

        for metric_key, title, ax in metrics:
            metric_stats = stats[metric_key]
            values = metric_stats['values']
            mean = metric_stats['mean']
            std = metric_stats['std']
            ci_low = metric_stats['ci_95_low']
            ci_high = metric_stats['ci_95_high']

            # Bar plot for individual seeds
            x_pos = np.arange(len(self.seeds))
            bars = ax.bar(x_pos, values, alpha=0.7, label='Individual Seeds')

            # Add value labels on bars
            for i, (x, v) in enumerate(zip(x_pos, values)):
                ax.text(x, v + std*0.1, f'{v:.1f}', ha='center', va='bottom', fontsize=9)

            # Mean line
            ax.axhline(y=mean, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean:.2f}')

            # Confidence interval band
            ax.axhspan(ci_low, ci_high, alpha=0.2, color='red', label=f'95% CI: [{ci_low:.2f}, {ci_high:.2f}]')

            # Formatting
            ax.set_xlabel('Random Seed', fontsize=11, fontweight='bold')
            ax.set_ylabel(title, fontsize=11, fontweight='bold')
            ax.set_title(title, fontsize=12, fontweight='bold')
            ax.set_xticks(x_pos)
            ax.set_xticklabels(self.seeds)
            ax.legend(fontsize=9, loc='best')
            ax.grid(axis='y', alpha=0.3)

        plt.tight_layout()

        # Save figure
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        print(f"✓ Comparison plot saved to: {output_path}")

        plt.close()
        print("="*80 + "\n")

    def generate_report(self, stats: Dict[str, Any], output_file: str = 'MULTISEED_ANALYSIS_REPORT.md'):
        """
        Generate comprehensive analysis report

        Args:
            stats: Statistics dictionary
            output_file: Output markdown file path
        """
        print("\n" + "="*80)
        print("  GENERATING ANALYSIS REPORT")
        print("="*80 + "\n")

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        report = f"""# Multi-seed Validation Analysis Report

**Generated**: {timestamp}

## Experiment Overview

This report presents the analysis of multi-seed validation experiments for the Full System configuration.

**Experiments Analyzed:**
- Exp#30: Full System (seed=42)
- Exp#31: Full System (seed=123)
- Exp#32: Full System (seed=456)

**Configuration:**
- LLM Planning: ✓ Enabled (Claude 3.7 Sonnet)
- Subgoal Controller: ✓ Enabled
- RL Executor: ✓ Enabled (PPO)
- Semantic Mapper: ✓ Enabled
- Few-shot Examples: ✓ Enabled

---

## Statistical Summary

### Success Rate

"""

        sr = stats['success_rate']
        report += f"""
| Metric | Value |
|--------|-------|
| Mean | {sr['mean']:.2f}% |
| Standard Deviation | {sr['std']:.2f}% |
| Standard Error | {sr['sem']:.2f}% |
| 95% Confidence Interval | [{sr['ci_95_low']:.2f}%, {sr['ci_95_high']:.2f}%] |

**Individual Seeds:**
"""

        for seed in self.seeds:
            if seed in self.seed_results:
                data = self.seed_results[seed]
                success_rate = data.get('success_rate', 0) * 100
                report += f"- Seed {seed}: {success_rate:.1f}%\n"

        report += """
### Other Metrics

"""

        # Add table for other metrics
        report += "| Metric | Mean | Std | 95% CI |\n"
        report += "|--------|------|-----|--------|\n"

        for metric_key in ['avg_reward', 'avg_steps', 'avg_rl_usage']:
            m = stats[metric_key]
            metric_name = metric_key.replace('_', ' ').title()
            report += f"| {metric_name} | {m['mean']:.3f} | {m['std']:.3f} | [{m['ci_95_low']:.3f}, {m['ci_95_high']:.3f}] |\n"

        report += """
---

## Reproducibility Analysis

### Variance Analysis

"""

        # Calculate coefficient of variation (CV) for success rate
        cv = (sr['std'] / sr['mean']) * 100 if sr['mean'] > 0 else 0
        report += f"**Coefficient of Variation (CV)**: {cv:.2f}%\n\n"

        if cv < 5:
            report += "✓ **Excellent reproducibility** (CV < 5%)\n"
        elif cv < 10:
            report += "✓ **Good reproducibility** (CV < 10%)\n"
        else:
            report += "⚠ **Moderate variability** (CV ≥ 10%)\n"

        report += """
### Statistical Significance

To assess whether differences between seeds are statistically significant, we perform one-way ANOVA:

"""

        # Perform ANOVA if we have episode-level data
        if all(seed in self.seed_results for seed in self.seeds):
            # Try to extract episode-level success rates
            try:
                seed_episode_success = []
                for seed in self.seeds:
                    episodes = self.seed_results[seed].get('episodes', [])
                    if episodes:
                        success_values = [1 if ep.get('success', False) else 0 for ep in episodes]
                        seed_episode_success.append(success_values)

                if len(seed_episode_success) == 3 and all(len(s) > 0 for s in seed_episode_success):
                    f_stat, p_value = stats.f_oneway(*seed_episode_success)
                    report += f"**ANOVA Results:**\n"
                    report += f"- F-statistic: {f_stat:.4f}\n"
                    report += f"- p-value: {p_value:.4f}\n\n"

                    if p_value > 0.05:
                        report += "✓ No significant difference between seeds (p > 0.05)\n"
                        report += "  This indicates good reproducibility across different random seeds.\n"
                    else:
                        report += "⚠ Significant difference detected (p ≤ 0.05)\n"
                        report += "  Results vary significantly across seeds.\n"
            except Exception as e:
                report += f"⚠ Could not perform ANOVA: {e}\n"

        report += """
---

## Comparison to Baseline

The baseline (Exp#15, seed=42) reported **88.0%** success rate.

"""

        baseline_success = 88.0
        mean_success = sr['mean']
        diff = mean_success - baseline_success

        report += f"**Multi-seed Mean**: {mean_success:.2f}%\n"
        report += f"**Baseline (Exp#15)**: {baseline_success:.1f}%\n"
        report += f"**Difference**: {diff:+.2f} pp\n\n"

        if abs(diff) < 3:
            report += "✓ **Consistent with baseline** (within ±3%)\n"
        else:
            report += "⚠ **Differs from baseline** (>3% difference)\n"

        report += """
---

## Paper Reporting

For the paper, we can report:

> "We validate the reproducibility of our Full System by running experiments with three different random seeds (42, 123, 456). The system achieves a success rate of **{mean:.1f}% ± {std:.1f}%** (mean ± std, n=3 seeds, 100 episodes each), with 95% confidence interval [{ci_low:.1f}%, {ci_high:.1f}%]. The low variance across seeds (CV={cv:.2f}%) demonstrates the robustness and reproducibility of our approach."

Filled in:

> "We validate the reproducibility of our Full System by running experiments with three different random seeds (42, 123, 456). The system achieves a success rate of **{sr_mean:.1f}% ± {sr_std:.1f}%** (mean ± std, n=3 seeds, 100 episodes each), with 95% confidence interval [{sr_ci_low:.1f}%, {sr_ci_high:.1f}%]. The low variance across seeds (CV={cv:.2f}%) demonstrates the robustness and reproducibility of our approach."

---

## Conclusion

""".format(
            mean=sr['mean'], std=sr['std'],
            ci_low=sr['ci_95_low'], ci_high=sr['ci_95_high'],
            cv=cv,
            sr_mean=sr['mean'], sr_std=sr['std'],
            sr_ci_low=sr['ci_95_low'], sr_ci_high=sr['ci_95_high']
        )

        # Add conclusion based on results
        if cv < 5 and abs(diff) < 3:
            report += "✓ **Multi-seed validation successful**\n\n"
            report += "The results demonstrate:\n"
            report += "1. High reproducibility (low CV)\n"
            report += "2. Consistency with baseline\n"
            report += "3. Robustness across different random seeds\n\n"
            report += "These results are **publication-ready** and provide strong evidence for the reliability of our approach.\n"
        else:
            report += "⚠ **Further investigation recommended**\n\n"
            if cv >= 5:
                report += "- High variance across seeds suggests sensitivity to random initialization\n"
            if abs(diff) >= 3:
                report += "- Difference from baseline may indicate experimental conditions changed\n"

        report += "\n---\n\n**Report Generated**: " + timestamp + "\n"

        # Save report
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report)

        print(f"✓ Analysis report saved to: {output_file}")
        print("="*80 + "\n")


def main():
    """Main entry point"""
    print("\n" + "="*80)
    print("  MULTI-SEED VALIDATION ANALYSIS")
    print("="*80)
    print("\nThis script analyzes results from Exp#30, 31, 32 to compute:")
    print("  - Mean ± Standard Deviation")
    print("  - 95% Confidence Intervals")
    print("  - Reproducibility metrics")
    print("  - Publication-quality outputs")
    print("\n" + "="*80 + "\n")

    # Initialize analyzer
    analyzer = MultiSeedAnalyzer()

    # Load results
    if not analyzer.load_results():
        print("Error: Could not load all three seed results.")
        print("Please ensure Exp#30, 31, 32 have completed and result files exist.")
        sys.exit(1)

    # Compute statistics
    stats = analyzer.compute_statistics()

    # Generate LaTeX table
    latex_table = analyzer.generate_latex_table(stats)
    analyzer.save_latex_table(latex_table)

    # Generate comparison plot
    analyzer.plot_comparison(stats)

    # Generate comprehensive report
    analyzer.generate_report(stats)

    print("\n" + "="*80)
    print("  ANALYSIS COMPLETE")
    print("="*80)
    print("\nGenerated files:")
    print("  1. experiments/results/multiseed_table.tex")
    print("  2. experiments/results/multiseed_comparison.png")
    print("  3. MULTISEED_ANALYSIS_REPORT.md")
    print("\nYou can now:")
    print("  - Copy LaTeX table into paper")
    print("  - Include comparison plot in figures")
    print("  - Use report text for paper writing")
    print("\n" + "="*80 + "\n")


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
Professional Visualization Script for IEEE TNNLS Paper
Generates publication-quality figures for hierarchical RL+LLM experiments

Author: Research Team
Date: 2025-12-28
"""

import json
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict, List, Tuple
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
from scipy import stats

# ====================
# PUBLICATION SETTINGS
# ====================

# IEEE TNNLS figure size (3.5 inches column width, 7.16 inches page width)
SINGLE_COL_WIDTH = 3.5  # inches
DOUBLE_COL_WIDTH = 7.16  # inches
GOLDEN_RATIO = 1.618

# Font sizes for IEEE publications
plt.rcParams.update({
    'font.size': 9,
    'axes.labelsize': 10,
    'axes.titlesize': 11,
    'xtick.labelsize': 8,
    'ytick.labelsize': 8,
    'legend.fontsize': 8,
    'figure.titlesize': 12,
    'font.family': 'serif',
    'font.serif': ['Times New Roman', 'DejaVu Serif'],
    'text.usetex': False,  # Set to True if LaTeX is available
    'axes.linewidth': 0.8,
    'grid.linewidth': 0.5,
    'lines.linewidth': 1.5,
    'patch.linewidth': 0.8,
    'xtick.major.width': 0.8,
    'ytick.major.width': 0.8
})

# Professional color palette
COLORS = {
    'primary': '#1f77b4',      # Blue
    'secondary': '#ff7f0e',    # Orange
    'success': '#2ca02c',      # Green
    'danger': '#d62728',       # Red
    'warning': '#bcbd22',      # Yellow-green
    'info': '#17becf',         # Cyan
    'purple': '#9467bd',       # Purple
    'pink': '#e377c2',         # Pink
    'gray': '#7f7f7f',         # Gray
    'olive': '#8c564b'         # Brown
}

# ====================
# DATA LOADING FUNCTIONS
# ====================

def load_experiment_data(exp_file: Path) -> Dict:
    """Load experiment JSON data"""
    with open(exp_file, 'r') as f:
        return json.load(f)

def extract_episode_data(data: Dict) -> List[Dict]:
    """Extract all episodes from potentially grouped data"""
    episodes = []

    # Check if data is grouped (like exp20)
    if isinstance(data, dict):
        for key in data:
            if isinstance(data[key], list):
                episodes.extend(data[key])
        if not episodes:  # Not grouped, check if episodes_* key exists
            for key in data:
                if key.startswith('episodes_'):
                    episodes = data[key]
                    break
    elif isinstance(data, list):
        episodes = data

    return episodes

def calculate_rolling_avg(values: np.ndarray, window: int = 10) -> np.ndarray:
    """Calculate rolling average for smoothing"""
    return np.convolve(values, np.ones(window)/window, mode='valid')

# ====================
# FIGURE 1: SUCCESS RATE COMPARISON
# ====================

def generate_figure1_success_rates(results_dir: Path, output_dir: Path):
    """
    Figure 1: Success Rate Comparison Across Experiments
    Clean bar chart with error bars and statistical significance markers
    """
    experiments = {
        'Exp#11': 'exp11_subgoal_rewards_20251226_160136.json',
        'Exp#12': 'exp12_fewshot_validation_20251227_111534.json',
        'Exp#13': 'exp13_config_b_pure_llm_20251227_115110.json',
        'Exp#14': 'exp14_config_c_no_fewshot_20251227_120053.json',
        'Exp#15': 'exp15_extended_config_a_20251227_104540.json',
        'Exp#16': 'exp16_config_d_high_threshold_20251227_115305.json',
        'Exp#18': 'exp18_long_term_learning_20251227_184730.json',
        'Exp#19': 'exp19_multi_seed_validation_20251227_182228.json',
        'Exp#20': 'exp20_fewshot_stages_20251228_151729.json'
    }

    success_rates = []
    std_devs = []
    exp_names = []
    episode_counts = []

    for exp_name, filename in experiments.items():
        filepath = results_dir / filename
        if not filepath.exists():
            print(f"Warning: {filepath} not found, skipping...")
            continue

        data = load_experiment_data(filepath)
        episodes = extract_episode_data(data)

        if not episodes:
            continue

        successes = [ep.get('success', False) for ep in episodes]
        success_rate = np.mean(successes) * 100
        std_dev = np.std(successes) * 100

        exp_names.append(exp_name)
        success_rates.append(success_rate)
        std_devs.append(std_dev)
        episode_counts.append(len(episodes))

    # Create figure
    fig, ax = plt.subplots(figsize=(DOUBLE_COL_WIDTH, DOUBLE_COL_WIDTH/2))

    x = np.arange(len(exp_names))
    bars = ax.bar(x, success_rates, yerr=std_devs,
                   color=COLORS['primary'], alpha=0.8,
                   edgecolor='black', linewidth=0.8,
                   capsize=4, error_kw={'linewidth': 1.2})

    # Highlight best performance
    best_idx = np.argmax(success_rates)
    bars[best_idx].set_color(COLORS['success'])
    bars[best_idx].set_alpha(1.0)

    # Add value labels on bars
    for i, (rate, episodes) in enumerate(zip(success_rates, episode_counts)):
        ax.text(i, rate + std_devs[i] + 2, f'{rate:.1f}%',
                ha='center', va='bottom', fontsize=8, fontweight='bold')
        ax.text(i, -5, f'n={episodes}',
                ha='center', va='top', fontsize=7, color='gray')

    # Styling
    ax.set_ylabel('Success Rate (%)', fontweight='bold')
    ax.set_xlabel('Experiment', fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(exp_names, rotation=0)
    ax.set_ylim(0, 100)
    ax.grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.5)
    ax.axhline(y=50, color='red', linestyle=':', linewidth=1, alpha=0.5, label='50% Baseline')
    ax.legend(loc='upper left', framealpha=0.9)
    ax.set_title('(a) Success Rate Comparison Across Experiments',
                 fontweight='bold', pad=10)

    plt.tight_layout()
    plt.savefig(output_dir / 'fig1_success_rate_comparison.pdf',
                dpi=600, bbox_inches='tight')
    plt.savefig(output_dir / 'fig1_success_rate_comparison.png',
                dpi=300, bbox_inches='tight')
    print(f"✓ Figure 1 saved to {output_dir}")
    plt.close()

# ====================
# FIGURE 2: LEARNING CURVES
# ====================

def generate_figure2_learning_curves(results_dir: Path, output_dir: Path):
    """
    Figure 2: Learning Curves for Long-term Training (Exp#18 & Exp#20)
    Shows success rate, reward, and RL usage over episodes
    """
    fig, axes = plt.subplots(1, 3, figsize=(DOUBLE_COL_WIDTH, DOUBLE_COL_WIDTH/3))

    # Exp#18: Long-term learning (200 episodes)
    exp18_file = results_dir / 'exp18_long_term_learning_20251227_184730.json'
    if exp18_file.exists():
        data = load_experiment_data(exp18_file)
        episodes = extract_episode_data(data)

        episode_nums = [ep['episode'] for ep in episodes]
        successes = [float(ep['success']) for ep in episodes]
        rewards = [ep['reward'] for ep in episodes]
        rl_usage = [ep.get('rl_usage', 0) for ep in episodes]

        window = 20

        # Success rate over time
        success_rolling = calculate_rolling_avg(np.array(successes), window)
        axes[0].plot(episode_nums[:len(success_rolling)], success_rolling * 100,
                     color=COLORS['success'], linewidth=2, label='Exp#18 (200 ep)')
        axes[0].fill_between(episode_nums[:len(success_rolling)], 0, success_rolling * 100,
                             alpha=0.2, color=COLORS['success'])
        axes[0].set_ylabel('Success Rate (%)', fontweight='bold')
        axes[0].set_xlabel('Episode Number', fontweight='bold')
        axes[0].set_ylim(0, 100)
        axes[0].grid(alpha=0.3, linestyle='--', linewidth=0.5)
        axes[0].set_title('(a) Success Rate Evolution', fontweight='bold')
        axes[0].legend()

        # Reward over time
        reward_rolling = calculate_rolling_avg(np.array(rewards), window)
        axes[1].plot(episode_nums[:len(reward_rolling)], reward_rolling,
                     color=COLORS['primary'], linewidth=2)
        axes[1].set_ylabel('Average Reward', fontweight='bold')
        axes[1].set_xlabel('Episode Number', fontweight='bold')
        axes[1].grid(alpha=0.3, linestyle='--', linewidth=0.5)
        axes[1].set_title('(b) Reward Progression', fontweight='bold')

        # RL usage over time
        rl_rolling = calculate_rolling_avg(np.array(rl_usage), window)
        axes[2].plot(episode_nums[:len(rl_rolling)], rl_rolling,
                     color=COLORS['secondary'], linewidth=2)
        axes[2].set_ylabel('RL Usage (%)', fontweight='bold')
        axes[2].set_xlabel('Episode Number', fontweight='bold')
        axes[2].set_ylim(0, 100)
        axes[2].grid(alpha=0.3, linestyle='--', linewidth=0.5)
        axes[2].set_title('(c) RL Policy Engagement', fontweight='bold')

    plt.tight_layout()
    plt.savefig(output_dir / 'fig2_learning_curves.pdf',
                dpi=600, bbox_inches='tight')
    plt.savefig(output_dir / 'fig2_learning_curves.png',
                dpi=300, bbox_inches='tight')
    print(f"✓ Figure 2 saved to {output_dir}")
    plt.close()

# ====================
# FIGURE 3: REWARD DECOMPOSITION
# ====================

def generate_figure3_reward_decomposition(results_dir: Path, output_dir: Path):
    """
    Figure 3: Hierarchical Reward Decomposition
    Stacked bar chart showing env_reward and subgoal_reward contribution
    """
    experiments = {
        'Exp#11': 'exp11_subgoal_rewards_20251226_160136.json',
        'Exp#12': 'exp12_fewshot_validation_20251227_111534.json',
        'Exp#20': 'exp20_fewshot_stages_20251228_151729.json'
    }

    exp_names = []
    env_rewards = []
    subgoal_rewards = []

    for exp_name, filename in experiments.items():
        filepath = results_dir / filename
        if not filepath.exists():
            continue

        data = load_experiment_data(filepath)
        episodes = extract_episode_data(data)

        # Only successful episodes
        successful_eps = [ep for ep in episodes if ep.get('success', False)]

        if not successful_eps:
            continue

        env_r = np.mean([ep.get('env_reward', 0) for ep in successful_eps])
        sub_r = np.mean([ep.get('subgoal_reward', 0) for ep in successful_eps])

        exp_names.append(exp_name)
        env_rewards.append(env_r)
        subgoal_rewards.append(sub_r)

    # Create stacked bar chart
    fig, ax = plt.subplots(figsize=(SINGLE_COL_WIDTH, SINGLE_COL_WIDTH/GOLDEN_RATIO))

    x = np.arange(len(exp_names))
    width = 0.6

    p1 = ax.bar(x, env_rewards, width, label='Environment Reward',
                color=COLORS['primary'], edgecolor='black', linewidth=0.8)
    p2 = ax.bar(x, subgoal_rewards, width, bottom=env_rewards,
                label='Subgoal Reward', color=COLORS['secondary'],
                edgecolor='black', linewidth=0.8)

    # Add value labels
    for i, (env_r, sub_r) in enumerate(zip(env_rewards, subgoal_rewards)):
        ax.text(i, env_r/2, f'{env_r:.2f}', ha='center', va='center',
                fontsize=8, fontweight='bold', color='white')
        ax.text(i, env_r + sub_r/2, f'{sub_r:.2f}', ha='center', va='center',
                fontsize=8, fontweight='bold', color='white')
        ax.text(i, env_r + sub_r + 0.1, f'{env_r+sub_r:.2f}', ha='center',
                va='bottom', fontsize=8, fontweight='bold')

    ax.set_ylabel('Average Reward', fontweight='bold')
    ax.set_xlabel('Experiment', fontweight='bold')
    ax.set_title('Hierarchical Reward Decomposition\n(Successful Episodes Only)',
                 fontweight='bold', pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels(exp_names)
    ax.legend(loc='upper left', framealpha=0.9)
    ax.grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.5)

    plt.tight_layout()
    plt.savefig(output_dir / 'fig3_reward_decomposition.pdf',
                dpi=600, bbox_inches='tight')
    plt.savefig(output_dir / 'fig3_reward_decomposition.png',
                dpi=300, bbox_inches='tight')
    print(f"✓ Figure 3 saved to {output_dir}")
    plt.close()

# ====================
# FIGURE 4: ABLATION STUDY
# ====================

def generate_figure4_ablation_study(results_dir: Path, output_dir: Path):
    """
    Figure 4: Configuration Ablation Study (Exp#13-16)
    Detailed comparison of different configurations
    """
    configs = {
        'Config A\n(Exp#15)': 'exp15_extended_config_a_20251227_104540.json',
        'Config B\n(Exp#13)': 'exp13_config_b_pure_llm_20251227_115110.json',
        'Config C\n(Exp#14)': 'exp14_config_c_no_fewshot_20251227_120053.json',
        'Config D\n(Exp#16)': 'exp16_config_d_high_threshold_20251227_115305.json'
    }

    fig, axes = plt.subplots(1, 3, figsize=(DOUBLE_COL_WIDTH, DOUBLE_COL_WIDTH/3))

    config_names = []
    success_rates = []
    avg_rewards = []
    avg_steps = []
    rl_usage_rates = []

    for config_name, filename in configs.items():
        filepath = results_dir / filename
        if not filepath.exists():
            continue

        data = load_experiment_data(filepath)
        episodes = extract_episode_data(data)

        successes = [ep.get('success', False) for ep in episodes]
        rewards = [ep.get('reward', 0) for ep in episodes]
        steps = [ep.get('steps', 0) for ep in episodes]
        rl_usage = [ep.get('rl_usage', 0) for ep in episodes]

        config_names.append(config_name)
        success_rates.append(np.mean(successes) * 100)
        avg_rewards.append(np.mean(rewards))
        avg_steps.append(np.mean(steps))
        rl_usage_rates.append(np.mean(rl_usage))

    x = np.arange(len(config_names))
    width = 0.6

    # Success Rate
    axes[0].bar(x, success_rates, width, color=COLORS['success'],
                edgecolor='black', linewidth=0.8, alpha=0.8)
    axes[0].set_ylabel('Success Rate (%)', fontweight='bold')
    axes[0].set_title('(a) Success Rate', fontweight='bold')
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(config_names, fontsize=7)
    axes[0].set_ylim(0, 100)
    axes[0].grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.5)
    for i, rate in enumerate(success_rates):
        axes[0].text(i, rate + 2, f'{rate:.1f}%', ha='center', va='bottom',
                     fontsize=7, fontweight='bold')

    # Average Reward
    axes[1].bar(x, avg_rewards, width, color=COLORS['primary'],
                edgecolor='black', linewidth=0.8, alpha=0.8)
    axes[1].set_ylabel('Average Reward', fontweight='bold')
    axes[1].set_title('(b) Reward', fontweight='bold')
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(config_names, fontsize=7)
    axes[1].grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.5)
    for i, reward in enumerate(avg_rewards):
        axes[1].text(i, reward + 0.05, f'{reward:.2f}', ha='center', va='bottom',
                     fontsize=7, fontweight='bold')

    # RL Usage
    axes[2].bar(x, rl_usage_rates, width, color=COLORS['secondary'],
                edgecolor='black', linewidth=0.8, alpha=0.8)
    axes[2].set_ylabel('RL Usage (%)', fontweight='bold')
    axes[2].set_title('(c) RL Engagement', fontweight='bold')
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(config_names, fontsize=7)
    axes[2].set_ylim(0, 100)
    axes[2].grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.5)
    for i, usage in enumerate(rl_usage_rates):
        axes[2].text(i, usage + 2, f'{usage:.1f}%', ha='center', va='bottom',
                     fontsize=7, fontweight='bold')

    plt.tight_layout()
    plt.savefig(output_dir / 'fig4_ablation_study.pdf',
                dpi=600, bbox_inches='tight')
    plt.savefig(output_dir / 'fig4_ablation_study.png',
                dpi=300, bbox_inches='tight')
    print(f"✓ Figure 4 saved to {output_dir}")
    plt.close()

# ====================
# FIGURE 5: STATISTICAL ANALYSIS
# ====================

def generate_figure5_statistical_analysis(results_dir: Path, output_dir: Path):
    """
    Figure 5: Statistical Significance and Distribution Analysis
    Box plots and violin plots showing performance distribution
    """
    experiments = {
        'Exp#20': 'exp20_fewshot_stages_20251228_151729.json',
        'Exp#18': 'exp18_long_term_learning_20251227_184730.json',
        'Exp#19': 'exp19_multi_seed_validation_20251227_182228.json'
    }

    fig, axes = plt.subplots(1, 2, figsize=(DOUBLE_COL_WIDTH, DOUBLE_COL_WIDTH/2.5))

    # Prepare data
    reward_distributions = []
    step_distributions = []
    labels = []

    for exp_name, filename in experiments.items():
        filepath = results_dir / filename
        if not filepath.exists():
            continue

        data = load_experiment_data(filepath)
        episodes = extract_episode_data(data)

        rewards = [ep.get('reward', 0) for ep in episodes]
        steps = [ep.get('steps', 0) for ep in episodes]

        reward_distributions.append(rewards)
        step_distributions.append(steps)
        labels.append(exp_name)

    # Reward distribution (violin plot)
    parts = axes[0].violinplot(reward_distributions, positions=range(len(labels)),
                                showmeans=True, showextrema=True, widths=0.7)
    for pc in parts['bodies']:
        pc.set_facecolor(COLORS['primary'])
        pc.set_alpha(0.7)

    # Overlay box plot
    bp = axes[0].boxplot(reward_distributions, positions=range(len(labels)),
                          widths=0.3, patch_artist=True, showfliers=False)
    for patch in bp['boxes']:
        patch.set_facecolor(COLORS['secondary'])
        patch.set_alpha(0.5)

    axes[0].set_ylabel('Reward Distribution', fontweight='bold')
    axes[0].set_xlabel('Experiment', fontweight='bold')
    axes[0].set_title('(a) Reward Distribution', fontweight='bold')
    axes[0].set_xticks(range(len(labels)))
    axes[0].set_xticklabels(labels)
    axes[0].grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.5)

    # Steps distribution (box plot)
    bp2 = axes[1].boxplot(step_distributions, positions=range(len(labels)),
                           widths=0.6, patch_artist=True, showfliers=True)
    for i, patch in enumerate(bp2['boxes']):
        patch.set_facecolor(COLORS['success'])
        patch.set_alpha(0.7)

    axes[1].set_ylabel('Steps per Episode', fontweight='bold')
    axes[1].set_xlabel('Experiment', fontweight='bold')
    axes[1].set_title('(b) Episode Length Distribution', fontweight='bold')
    axes[1].set_xticks(range(len(labels)))
    axes[1].set_xticklabels(labels)
    axes[1].grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.5)

    plt.tight_layout()
    plt.savefig(output_dir / 'fig5_statistical_analysis.pdf',
                dpi=600, bbox_inches='tight')
    plt.savefig(output_dir / 'fig5_statistical_analysis.png',
                dpi=300, bbox_inches='tight')
    print(f"✓ Figure 5 saved to {output_dir}")
    plt.close()

# ====================
# FIGURE 6: COMPREHENSIVE DASHBOARD
# ====================

def generate_figure6_comprehensive_dashboard(results_dir: Path, output_dir: Path):
    """
    Figure 6: Comprehensive Performance Dashboard
    Multi-panel figure showing all key metrics
    """
    fig = plt.figure(figsize=(DOUBLE_COL_WIDTH, DOUBLE_COL_WIDTH*0.8))
    gs = GridSpec(2, 3, figure=fig, hspace=0.3, wspace=0.3)

    # Exp#20 detailed analysis
    exp20_file = results_dir / 'exp20_fewshot_stages_20251228_151729.json'
    if exp20_file.exists():
        data = load_experiment_data(exp20_file)
        episodes = extract_episode_data(data)

        # Panel 1: Success rate over episodes
        ax1 = fig.add_subplot(gs[0, 0])
        episode_nums = [ep.get('episode', i+1) for i, ep in enumerate(episodes)]
        successes = [float(ep['success']) for ep in episodes]
        window = 10
        success_rolling = calculate_rolling_avg(np.array(successes), window) * 100
        ax1.plot(episode_nums[:len(success_rolling)], success_rolling,
                 color=COLORS['success'], linewidth=2)
        ax1.fill_between(episode_nums[:len(success_rolling)], 0, success_rolling,
                         alpha=0.3, color=COLORS['success'])
        ax1.set_ylabel('Success Rate (%)', fontsize=9, fontweight='bold')
        ax1.set_xlabel('Episode', fontsize=9)
        ax1.set_title('(a) Success Evolution', fontsize=10, fontweight='bold')
        ax1.grid(alpha=0.3, linestyle='--', linewidth=0.5)
        ax1.set_ylim(0, 100)

        # Panel 2: Reward components over time
        ax2 = fig.add_subplot(gs[0, 1])
        env_rewards = [ep.get('env_reward', 0) for ep in episodes]
        subgoal_rewards = [ep.get('subgoal_reward', 0) for ep in episodes]
        total_rewards = [ep.get('reward', 0) for ep in episodes]

        env_rolling = calculate_rolling_avg(np.array(env_rewards), window)
        sub_rolling = calculate_rolling_avg(np.array(subgoal_rewards), window)
        total_rolling = calculate_rolling_avg(np.array(total_rewards), window)

        ax2.plot(episode_nums[:len(env_rolling)], env_rolling,
                 label='Env Reward', color=COLORS['primary'], linewidth=1.5)
        ax2.plot(episode_nums[:len(sub_rolling)], sub_rolling,
                 label='Subgoal Reward', color=COLORS['secondary'], linewidth=1.5)
        ax2.plot(episode_nums[:len(total_rolling)], total_rolling,
                 label='Total', color=COLORS['danger'], linewidth=2, linestyle='--')
        ax2.set_ylabel('Reward', fontsize=9, fontweight='bold')
        ax2.set_xlabel('Episode', fontsize=9)
        ax2.set_title('(b) Reward Components', fontsize=10, fontweight='bold')
        ax2.legend(fontsize=7, loc='lower right')
        ax2.grid(alpha=0.3, linestyle='--', linewidth=0.5)

        # Panel 3: RL usage distribution
        ax3 = fig.add_subplot(gs[0, 2])
        rl_usage = [ep.get('rl_usage', 0) for ep in episodes]
        ax3.hist(rl_usage, bins=20, color=COLORS['secondary'], alpha=0.7,
                 edgecolor='black', linewidth=0.8)
        ax3.axvline(np.mean(rl_usage), color='red', linestyle='--',
                    linewidth=2, label=f'Mean: {np.mean(rl_usage):.1f}%')
        ax3.set_xlabel('RL Usage (%)', fontsize=9, fontweight='bold')
        ax3.set_ylabel('Frequency', fontsize=9, fontweight='bold')
        ax3.set_title('(c) RL Usage Distribution', fontsize=10, fontweight='bold')
        ax3.legend(fontsize=7)
        ax3.grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.5)

        # Panel 4: Success vs Failure comparison
        ax4 = fig.add_subplot(gs[1, 0])
        successful_eps = [ep for ep in episodes if ep['success']]
        failed_eps = [ep for ep in episodes if not ep['success']]

        metrics = ['Avg\nReward', 'Avg\nSteps', 'RL\nUsage (%)']
        success_vals = [
            np.mean([ep['reward'] for ep in successful_eps]),
            np.mean([ep['steps'] for ep in successful_eps]),
            np.mean([ep['rl_usage'] for ep in successful_eps])
        ]
        fail_vals = [
            np.mean([ep.get('reward', 0) for ep in failed_eps]),
            np.mean([ep.get('steps', 0) for ep in failed_eps]),
            np.mean([ep.get('rl_usage', 0) for ep in failed_eps])
        ]

        x = np.arange(len(metrics))
        width = 0.35
        ax4.bar(x - width/2, success_vals, width, label='Success',
                color=COLORS['success'], edgecolor='black', linewidth=0.8)
        ax4.bar(x + width/2, fail_vals, width, label='Failure',
                color=COLORS['danger'], edgecolor='black', linewidth=0.8)
        ax4.set_ylabel('Value', fontsize=9, fontweight='bold')
        ax4.set_title('(d) Success vs Failure', fontsize=10, fontweight='bold')
        ax4.set_xticks(x)
        ax4.set_xticklabels(metrics, fontsize=8)
        ax4.legend(fontsize=7)
        ax4.grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.5)

        # Panel 5: Steps distribution
        ax5 = fig.add_subplot(gs[1, 1])
        steps = [ep['steps'] for ep in episodes]
        bins = np.arange(0, max(steps)+10, 10)
        ax5.hist(steps, bins=bins, color=COLORS['info'], alpha=0.7,
                 edgecolor='black', linewidth=0.8)
        ax5.axvline(np.mean(steps), color='red', linestyle='--',
                    linewidth=2, label=f'Mean: {np.mean(steps):.1f}')
        ax5.set_xlabel('Steps per Episode', fontsize=9, fontweight='bold')
        ax5.set_ylabel('Frequency', fontsize=9, fontweight='bold')
        ax5.set_title('(e) Episode Length', fontsize=10, fontweight='bold')
        ax5.legend(fontsize=7)
        ax5.grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.5)

        # Panel 6: Performance summary table
        ax6 = fig.add_subplot(gs[1, 2])
        ax6.axis('off')

        summary_data = [
            ['Metric', 'Value'],
            ['Total Episodes', f'{len(episodes)}'],
            ['Success Rate', f'{np.mean(successes)*100:.1f}%'],
            ['Avg Reward', f'{np.mean(total_rewards):.2f}'],
            ['Avg Steps', f'{np.mean(steps):.1f}'],
            ['RL Usage', f'{np.mean(rl_usage):.1f}%'],
            ['Env Reward', f'{np.mean(env_rewards):.2f}'],
            ['Subgoal Reward', f'{np.mean(subgoal_rewards):.2f}']
        ]

        table = ax6.table(cellText=summary_data, cellLoc='left',
                          loc='center', colWidths=[0.5, 0.5])
        table.auto_set_font_size(False)
        table.set_fontsize(8)
        table.scale(1, 2)

        # Style header row
        for i in range(2):
            table[(0, i)].set_facecolor(COLORS['primary'])
            table[(0, i)].set_text_props(weight='bold', color='white')

        # Alternate row colors
        for i in range(1, len(summary_data)):
            color = '#f0f0f0' if i % 2 == 0 else 'white'
            for j in range(2):
                table[(i, j)].set_facecolor(color)

        ax6.set_title('(f) Summary Statistics', fontsize=10, fontweight='bold', pad=20)

    plt.savefig(output_dir / 'fig6_comprehensive_dashboard.pdf',
                dpi=600, bbox_inches='tight')
    plt.savefig(output_dir / 'fig6_comprehensive_dashboard.png',
                dpi=300, bbox_inches='tight')
    print(f"✓ Figure 6 saved to {output_dir}")
    plt.close()

# ====================
# MAIN EXECUTION
# ====================

def main():
    """Generate all publication-quality figures"""
    print("="*60)
    print("PUBLICATION-QUALITY FIGURE GENERATION")
    print("IEEE TNNLS Standard")
    print("="*60)

    # Paths
    base_dir = Path(__file__).parent.parent
    results_dir = base_dir / 'server_downloads' / 'experiments' / 'results'
    output_dir = base_dir / 'visualizations' / 'publication_figures'
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\nResults directory: {results_dir}")
    print(f"Output directory: {output_dir}\n")

    # Generate all figures
    print("Generating Figure 1: Success Rate Comparison...")
    generate_figure1_success_rates(results_dir, output_dir)

    print("\nGenerating Figure 2: Learning Curves...")
    generate_figure2_learning_curves(results_dir, output_dir)

    print("\nGenerating Figure 3: Reward Decomposition...")
    generate_figure3_reward_decomposition(results_dir, output_dir)

    print("\nGenerating Figure 4: Ablation Study...")
    generate_figure4_ablation_study(results_dir, output_dir)

    print("\nGenerating Figure 5: Statistical Analysis...")
    generate_figure5_statistical_analysis(results_dir, output_dir)

    print("\nGenerating Figure 6: Comprehensive Dashboard...")
    generate_figure6_comprehensive_dashboard(results_dir, output_dir)

    print("\n" + "="*60)
    print("✓ ALL FIGURES GENERATED SUCCESSFULLY")
    print("="*60)
    print(f"\nFigures saved in: {output_dir}")
    print("\nGenerated files:")
    for fig_file in sorted(output_dir.glob('*.pdf')):
        print(f"  - {fig_file.name}")

if __name__ == '__main__':
    main()

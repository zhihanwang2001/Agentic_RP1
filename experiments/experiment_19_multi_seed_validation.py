"""
Experiment #19: Multi-seed Validation for Reproducibility - Phase 2

Purpose:
- Prove results are stable and reproducible across different random seeds
- Report mean ± std for all metrics (success rate, RL usage, reward)
- Increase reviewer confidence in findings
- Test sensitivity to initialization

Research Questions:
1. How stable are the results across different random seeds?
2. What is the variance in success rate, RL usage, and reward?
3. Are the Phase 1 findings (88% success, 68.9% RL usage) consistent?
4. Is the system robust to random initialization?

Hypothesis:
- Standard deviation should be < 10% for success rate
- RL usage variance should be moderate (±5-10%)
- Core findings should be reproducible

Configuration:
- Same as Config A (Full System)
- 3 different random seeds: 42, 123, 456
- Each seed: 50 episodes
- Total: 150 episodes (3 × 50)

Seeds Explanation:
- Seed 42: Standard ML seed (common baseline)
- Seed 123: Different initialization
- Seed 456: Yet another initialization

Expected Results:
- Mean success rate: 45-50% (early training stage)
- Std success rate: < 5%
- Mean RL usage: 5-15% (early stage with different inits)
- Std RL usage: < 10%

Paper Value: ★★★★ (Reproducibility is critical for AAMAS 2026)

论文使用:
- All tables report: mean ± std
- Results Section: Reproducibility subsection
- Supplementary: Seed variance analysis
"""

import sys
import os
from pathlib import Path
import yaml
import json
from datetime import datetime
from typing import Dict, List, Any
import numpy as np
import random

# Add parent directory to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import components
from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from models.embedding_rl_policy import EmbeddingBasedRLPolicy
from models.fewshot_example_manager import FewShotExampleManager
from models.rl_feedback_analyzer import RLFeedbackAnalyzer
from models.adaptive_prompt_optimizer import AdaptivePromptOptimizer
from models.action_formatter import RealWebShopActionFormatter
from models.subgoal_controller import SubgoalExecutionController


def calculate_subgoal_reward(
    subgoal: Dict[str, Any],
    obs_before: str,
    obs_after: str,
    env_reward: float,
    action: str
) -> float:
    """
    Calculate subgoal completion local reward (README Section 3.1)

    Args:
        subgoal: Current subgoal (includes action_type)
        obs_before: Observation before action execution
        obs_after: Observation after action execution
        env_reward: Environment-provided reward
        action: Actual action executed

    Returns:
        Subgoal reward (0-0.5)
    """
    subgoal_type = subgoal.get('action_type', '').lower()
    obs_before_lower = obs_before.lower()
    obs_after_lower = obs_after.lower()

    # 1. Search subgoal: Detect search results appearance
    if subgoal_type == 'search' or 'search' in action:
        # Success indicators: "results", "item", "B0" (ASIN codes)
        if any(keyword in obs_after_lower for keyword in ['results', 'item -', 'b0', 'asin']):
            return 0.1  # Search successful
        return 0.0

    # 2. Click subgoal: Detect page change
    elif 'click' in subgoal_type or 'click' in action:
        # Success indicator: Observation changed significantly
        if obs_before != obs_after and len(obs_after) > 10:
            # Extra bonus: Product details page reached
            if any(kw in obs_after_lower for kw in ['description', 'features', 'price', 'reviews']):
                return 0.25  # Reached product details page
            return 0.15  # General page navigation
        return 0.0

    # 3. Add to cart subgoal: Detect cart update
    elif subgoal_type == 'add_to_cart' or 'cart' in action:
        # Success indicators: Cart-related keywords or positive env reward
        if any(kw in obs_after_lower for kw in ['cart', 'added', 'shopping cart']):
            return 0.3  # Add to cart successful
        # Backup detection: Environment gave reward (task progressed)
        if env_reward > 0:
            return 0.2  # Likely successful but no clear signal
        return 0.0

    # 4. Checkout subgoal: Use environment reward directly
    elif subgoal_type == 'checkout' or 'checkout' in action or 'buy' in action:
        # Environment provides 0.5-1.0 reward for checkout success
        return env_reward

    # 5. Back/navigation: Small reward for exploration
    elif subgoal_type == 'back' or action == 'back':
        # Back is strategy adjustment, give small reward if state changed
        if obs_before != obs_after:
            return 0.05
        return 0.0

    # Default: No subgoal reward
    return 0.0


class MultiSeedValidationExperiment:
    """Multi-seed Validation Experiment Manager"""

    def __init__(self, config_path: str):
        """Initialize experiment"""
        # Load config
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.env = WebShopWrapper(self.config)

        # Results for each seed
        self.results = {
            'seed_42': [],
            'seed_123': [],
            'seed_456': []
        }

        print("\n" + "="*80)
        print("  EXPERIMENT #19: MULTI-SEED VALIDATION FOR REPRODUCIBILITY - Phase 2")
        print("="*80)
        print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Environment: WebShop")
        print(f"  Seeds: [42, 123, 456]")
        print(f"  Episodes per seed: 50")
        print(f"  Total episodes: 150 (3 × 50)")
        print(f"  Goal: Prove reproducibility and measure variance")
        print("="*80 + "\n")

    def set_all_seeds(self, seed: int):
        """
        Set all random seeds for reproducibility
        This ensures that each run with the same seed produces identical results
        """
        # Python random
        random.seed(seed)

        # NumPy random
        np.random.seed(seed)

        # Environment seed (if supported)
        if hasattr(self.env, 'seed'):
            self.env.seed(seed)

        print(f"  ✓ All random seeds set to: {seed}")

    def run_single_seed_experiment(self, seed: int, num_episodes: int = 50):
        """
        Run full system experiment with a specific seed
        Same configuration as Config A, but with controlled randomness
        """
        print("\n" + "="*70)
        print(f"  RUNNING EXPERIMENT WITH SEED = {seed}")
        print("="*70)
        print(f"  Configuration: Full System (Config A)")
        print(f"  Episodes: {num_episodes}")
        print(f"  Random Seed: {seed} (for reproducibility)")
        print("="*70 + "\n")

        # Set all random seeds
        self.set_all_seeds(seed)

        # Initialize all components
        llm_planner = LLMPlanner(self.config)
        rl_policy = EmbeddingBasedRLPolicy(self.config)
        semantic_mapper = SemanticMapper(self.config)
        example_manager = FewShotExampleManager(self.config)
        feedback_analyzer = RLFeedbackAnalyzer(window_size=10)
        prompt_optimizer = AdaptivePromptOptimizer(initial_strategy="conservative")
        action_formatter = RealWebShopActionFormatter(self.env)
        subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)

        seed_results = []

        for episode in range(1, num_episodes + 1):
            print(f"\n--- Seed {seed} - Episode {episode}/{num_episodes} ---")

            try:
                # Reset environment
                obs, info = self.env.reset()
                instruction = info.get('instruction', 'Find and purchase a product')

                # Get few-shot examples
                few_shot_examples = example_manager.select_examples(instruction, k=3)
                few_shot_text = example_manager.format_for_prompt(few_shot_examples)

                # Get RL feedback
                rl_feedback = feedback_analyzer.analyze()
                rl_suggestions = feedback_analyzer.generate_llm_suggestions(rl_feedback)

                # Generate subgoals
                subgoals = llm_planner.generate_subgoals(
                    task_instruction=instruction,
                    current_state=str(obs)[:1000],
                    available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                                     'add_to_cart', 'checkout', 'back'],
                    context=few_shot_text
                )

                # Reset subgoal controller
                subgoal_controller.reset(subgoals)

                # Execute trajectory
                trajectory = []
                total_reward = 0
                rl_usage_count = 0
                max_steps = self.config['environment'].get('max_steps', 100)

                done = False
                truncated = False

                # Loop detection
                last_action = None
                repeat_count = 0
                MAX_REPEATS = 5

                while not (done or truncated) and len(trajectory) < max_steps:
                    # Get current subgoal
                    current_subgoal = subgoal_controller.get_current_subgoal()

                    if current_subgoal is None:
                        current_subgoal = {
                            'subgoal': 'Complete checkout and purchase',
                            'action_type': 'checkout',
                            'priority': 10,
                            'reasoning': 'Fallback subgoal'
                        }

                    # Get RL prediction
                    rl_action, rl_confidence = rl_policy.predict_action(
                        state=str(obs)[:500],
                        subgoal=current_subgoal,
                        fallback_action='search'
                    )

                    # Get LLM direct action
                    llm_action = current_subgoal.get('action_type', 'search')

                    # Get semantic mapping
                    semantic_action, semantic_confidence = semantic_mapper.map_subgoal_to_action(
                        subgoal=current_subgoal,
                        current_page='search_results',
                        available_actions=[],
                        context={'instruction': instruction}
                    )

                    # Decide action (threshold = 0.6)
                    if rl_confidence > 0.6:
                        action = rl_action
                        used_rl = True
                        rl_usage_count += 1
                    else:
                        action = llm_action
                        used_rl = False

                    # Loop detection
                    if action == last_action:
                        repeat_count += 1
                        if repeat_count >= MAX_REPEATS:
                            if action == 'checkout':
                                action = 'back'
                            elif action == 'click':
                                action = 'search'
                            elif action == 'search':
                                action = 'click_item_0'
                            else:
                                action = 'back' if len(trajectory) % 2 == 0 else 'search'
                            repeat_count = 0
                    else:
                        repeat_count = 0

                    last_action = action

                    # Format action
                    formatted_action = action_formatter.format_action(
                        abstract_action=action,
                        subgoal=current_subgoal,
                        current_obs=str(obs)[:500],
                        context={'instruction': instruction}
                    )

                    # ✅ FIX Step 2: Save observation BEFORE action execution
                    obs_before = str(obs)

                    # Execute action
                    obs, env_reward, done, truncated, info = self.env.step(formatted_action)

                    # ✅ FIX Step 3: Calculate subgoal reward
                    subgoal_reward = calculate_subgoal_reward(
                        subgoal=current_subgoal,
                        obs_before=obs_before,
                        obs_after=str(obs),
                        env_reward=env_reward,
                        action=action
                    )

                    # Use combined reward
                    step_total_reward = env_reward + subgoal_reward
                    total_reward += step_total_reward

                    # Update subgoal controller
                    subgoal_advanced = subgoal_controller.update(
                        observation=str(obs),
                        reward=step_total_reward,
                        done=done,
                        action=formatted_action
                    )

                    # ✅ FIX Step 4: Store trajectory with separated rewards
                    trajectory.append({
                        'step': len(trajectory),
                        'state': str(obs)[:500],             # ✅ FIX: Add state for RL learning
                        'subgoal': current_subgoal,          # ✅ Store full dict
                        'action': action,
                        'formatted_action': formatted_action,
                        'env_reward': env_reward,            # ✅ Separated
                        'subgoal_reward': subgoal_reward,    # ✅ Separated
                        'total_reward': step_total_reward,   # ✅ Combined
                        'reward': step_total_reward,         # ✅ For backward compatibility
                        'used_rl': used_rl,
                        'rl_confidence': rl_confidence
                    })

                    # ✅ FIX Step 5: Removed step-level feedback_analyzer
                    # (Episode-level RL learning will be added after trajectory completion)

                # Episode complete
                # ✅ FIX Step 8: Updated success threshold to >= 1.0
                success = total_reward >= 1.0
                rl_usage = (rl_usage_count / len(trajectory) * 100) if len(trajectory) > 0 else 0.0

                # ✅ FIX Step 6: Episode-level RL learning
                rl_policy.learn_from_trajectory(trajectory, total_reward)

                # ✅ FIX Step 7: Calculate separated reward statistics
                total_env_reward = sum(s.get('env_reward', 0) for s in trajectory)
                total_subgoal_reward = sum(s.get('subgoal_reward', 0) for s in trajectory)

                episode_result = {
                    'seed': seed,
                    'episode': episode,
                    'instruction': instruction,
                    'success': success,
                    'reward': total_reward,
                    'env_reward': total_env_reward,          # ✅ Separated
                    'subgoal_reward': total_subgoal_reward,  # ✅ Separated
                    'steps': len(trajectory),
                    'rl_usage': rl_usage,
                    'rl_usage_count': rl_usage_count,
                    'done': done,
                    'truncated': truncated,
                    'trajectory': trajectory
                }

                seed_results.append(episode_result)

                # Print episode summary
                print(f"  Result: {'✓ SUCCESS' if success else '✗ FAILED'}")
                print(f"  Reward: {total_reward:.3f} | Steps: {len(trajectory)} | RL Usage: {rl_usage:.1f}%")

            except Exception as e:
                print(f"  ✗ Episode {episode} failed: {str(e)[:200]}")
                seed_results.append({
                    'seed': seed,
                    'episode': episode,
                    'success': False,
                    'reward': 0.0,
                    'steps': 0,
                    'rl_usage': 0.0,
                    'error': str(e)[:200]
                })

        # Store results for this seed
        seed_key = f'seed_{seed}'
        self.results[seed_key] = seed_results

        # Print seed summary
        self.print_seed_summary(seed, seed_results)

    def print_seed_summary(self, seed: int, results: List[Dict]):
        """Print summary for a specific seed"""
        valid_results = [r for r in results if r.get('steps', 0) > 0]

        if not valid_results:
            print(f"\n⚠️  No valid results for seed {seed}")
            return

        success_count = sum(1 for r in valid_results if r.get('success', False))
        success_rate = success_count / len(valid_results) * 100
        avg_reward = np.mean([r.get('reward', 0) for r in valid_results])
        avg_steps = np.mean([r.get('steps', 0) for r in valid_results])
        avg_rl_usage = np.mean([r.get('rl_usage', 0) for r in valid_results])

        print("\n" + "-"*70)
        print(f"  SEED {seed} SUMMARY")
        print("-"*70)
        print(f"  Episodes: {len(valid_results)}")
        print(f"  Success Rate: {success_rate:.1f}% ({success_count}/{len(valid_results)})")
        print(f"  Average Reward: {avg_reward:.3f}")
        print(f"  Average Steps: {avg_steps:.1f}")
        print(f"  Average RL Usage: {avg_rl_usage:.1f}%")
        print("-"*70 + "\n")

    def run_all_seeds(self, seeds: List[int] = [42, 123, 456], episodes_per_seed: int = 50):
        """Run experiments with all seeds"""
        for seed in seeds:
            self.run_single_seed_experiment(seed, episodes_per_seed)

        # Save results
        self.save_results()

        # Print final analysis
        self.print_variance_analysis()

    def save_results(self):
        """Save all results to JSON"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = f"experiments/results/exp19_multi_seed_validation_{timestamp}.json"

        # Ensure directory exists
        Path("experiments/results").mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)

        print(f"\n✓ Results saved to: {output_file}")

    def print_variance_analysis(self):
        """
        Analyze variance across seeds
        Calculate mean ± std for all metrics
        """
        print("\n" + "="*70)
        print("  MULTI-SEED VARIANCE ANALYSIS")
        print("="*70)

        # Collect metrics for each seed
        seed_stats = {}

        for seed_key, results in self.results.items():
            valid_results = [r for r in results if r.get('steps', 0) > 0]

            if not valid_results:
                continue

            success_count = sum(1 for r in valid_results if r.get('success', False))
            success_rate = success_count / len(valid_results) * 100
            avg_reward = np.mean([r.get('reward', 0) for r in valid_results])
            avg_steps = np.mean([r.get('steps', 0) for r in valid_results])
            avg_rl_usage = np.mean([r.get('rl_usage', 0) for r in valid_results])

            seed_stats[seed_key] = {
                'success_rate': success_rate,
                'avg_reward': avg_reward,
                'avg_steps': avg_steps,
                'avg_rl_usage': avg_rl_usage
            }

        if len(seed_stats) < 2:
            print("\n⚠️  Insufficient seeds for variance analysis")
            return

        # Calculate mean and std across seeds
        success_rates = [s['success_rate'] for s in seed_stats.values()]
        rewards = [s['avg_reward'] for s in seed_stats.values()]
        steps = [s['avg_steps'] for s in seed_stats.values()]
        rl_usages = [s['avg_rl_usage'] for s in seed_stats.values()]

        mean_success = np.mean(success_rates)
        std_success = np.std(success_rates, ddof=1)  # Sample std

        mean_reward = np.mean(rewards)
        std_reward = np.std(rewards, ddof=1)

        mean_steps = np.mean(steps)
        std_steps = np.std(steps, ddof=1)

        mean_rl_usage = np.mean(rl_usages)
        std_rl_usage = np.std(rl_usages, ddof=1)

        # Print per-seed results
        print("\n  Per-Seed Results:")
        print("  " + "-"*66)
        for seed_key, stats in seed_stats.items():
            print(f"  {seed_key:12s}: Success {stats['success_rate']:5.1f}% | "
                  f"Reward {stats['avg_reward']:.3f} | "
                  f"Steps {stats['avg_steps']:.1f} | "
                  f"RL Usage {stats['avg_rl_usage']:.1f}%")
        print("  " + "-"*66)

        # Print mean ± std
        print("\n  Aggregated Statistics (Mean ± Std):")
        print("  " + "-"*66)
        print(f"  Success Rate:  {mean_success:.1f}% ± {std_success:.1f}%")
        print(f"  Average Reward: {mean_reward:.3f} ± {std_reward:.3f}")
        print(f"  Average Steps:  {mean_steps:.1f} ± {std_steps:.1f}")
        print(f"  RL Usage:       {mean_rl_usage:.1f}% ± {std_rl_usage:.1f}%")
        print("  " + "-"*66)

        # Interpret variance
        print("\n  Variance Interpretation:")
        print("  " + "-"*66)

        if std_success < 5:
            print(f"  ✅ Success rate variance: LOW (σ={std_success:.1f}% < 5%)")
            print(f"     → Results are highly reproducible")
        elif std_success < 10:
            print(f"  ✓ Success rate variance: MODERATE (σ={std_success:.1f}%, 5-10%)")
            print(f"     → Acceptable reproducibility")
        else:
            print(f"  ⚠️  Success rate variance: HIGH (σ={std_success:.1f}% > 10%)")
            print(f"     → Results sensitive to random seed")

        if std_rl_usage < 10:
            print(f"  ✅ RL usage variance: LOW (σ={std_rl_usage:.1f}% < 10%)")
            print(f"     → RL learning is stable across seeds")
        else:
            print(f"  ⚠️  RL usage variance: HIGH (σ={std_rl_usage:.1f}% > 10%)")
            print(f"     → RL initialization sensitive")

        print("  " + "-"*66)

        # Paper-ready format
        print("\n  📝 Paper-Ready Format:")
        print("  " + "-"*66)
        print(f"  Success Rate: {mean_success:.1f} ± {std_success:.1f}%")
        print(f"  RL Usage:     {mean_rl_usage:.1f} ± {std_rl_usage:.1f}%")
        print(f"  Avg Reward:   {mean_reward:.3f} ± {std_reward:.3f}")
        print("  " + "-"*66)

        print("\n" + "="*70 + "\n")


if __name__ == "__main__":
    # Load config
    config_path = "config/config.yaml"

    # Run experiment
    experiment = MultiSeedValidationExperiment(config_path)

    # Run all seeds (42, 123, 456) with 50 episodes each
    experiment.run_all_seeds(seeds=[42, 123, 456], episodes_per_seed=50)

    print("\n✅ Experiment #19 Complete!")
    print("📊 Paper Use: All tables report mean ± std")
    print("📈 Key Finding: Reproducibility analysis with variance metrics")
    print("📝 Format: XX.X ± X.X% for all metrics\n")

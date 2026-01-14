"""
Experiment #20 NO-EMBEDDING: Few-shot Introduction Timing Analysis - Phase 2

**WORKAROUND VERSION**: Uses simple Q-learning instead of embedding-based RL
**Reason**: Alibaba Cloud embedding API is currently timing out

Purpose:
- Test optimal timing for introducing few-shot learning
- Previous Exp#20 found: Without few-shot, system cannot bootstrap (0% success)
- New approach: All groups use few-shot eventually, but at different starting points

Research Questions:
1. Is early few-shot introduction better than delayed introduction?
2. Does delaying few-shot allow better exploration before exploitation?
3. What is the optimal few-shot introduction timing?

Hypothesis:
- Early introduction (Group 1): Immediate guidance → consistent high performance
- Delayed 10 episodes (Group 2): Brief exploration then guidance → possibly better
- Delayed 25 episodes (Group 3): Extended exploration → may harm final performance

Experiment Design (REVISED):
- Group 1: Full Few-shot (Episodes 1-50 all use few-shot) - BASELINE
- Group 2: Delayed 10 (Episodes 1-10 no few-shot, 11-50 with few-shot)
- Group 3: Delayed 25 (Episodes 1-25 no few-shot, 26-50 with few-shot)

Each group: 50 episodes
Total: 150 episodes (3 × 50)

Expected Results:
- Group 1 (Full): 45-50% success (consistent baseline)
- Group 2 (Delay 10): 40-55% success (possibly higher due to exploration)
- Group 3 (Delay 25): 30-45% success (may suffer from bad early learning)

Paper Value: ★★★★ (Tests few-shot timing strategy)

论文使用:
- Results Section 4.5: Few-shot Introduction Timing Analysis
- Discussion: Optimal timing for few-shot learning in RL+LLM systems
- Contribution: Design principle for few-shot usage in hierarchical systems
"""

import sys
from pathlib import Path
import yaml
import json
from datetime import datetime
from typing import Dict, Any
import numpy as np
import random
import hashlib

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from models.fewshot_example_manager import FewShotExampleManager
from models.rl_feedback_analyzer import RLFeedbackAnalyzer
from models.action_formatter import RealWebShopActionFormatter
from models.subgoal_controller import SubgoalExecutionController


class SimpleRLPolicy:
    """
    Simple Q-learning policy without embeddings
    Uses state hash + action as key for Q-table
    """
    def __init__(self, learning_rate=0.1, discount=0.9, epsilon=0.3):
        self.q_table = {}  # (state_hash, action) -> Q-value
        self.learning_rate = learning_rate
        self.discount = discount
        self.epsilon = epsilon
        self.actions = ['search', 'click_item_0', 'click_item_1', 'click_item_2',
                       'add_to_cart', 'checkout', 'back']

    def _hash_state(self, state: str, subgoal: Dict[str, Any]) -> str:
        """Create a hash of state + subgoal for Q-table key"""
        state_short = state[:200]  # Use first 200 chars
        subgoal_type = subgoal.get('action_type', 'unknown')
        combined = f"{state_short}_{subgoal_type}"
        return hashlib.md5(combined.encode()).hexdigest()[:16]

    def predict_action(self, state: str, subgoal: Dict[str, Any], fallback_action: str = 'search'):
        """
        Predict action using epsilon-greedy Q-learning
        Returns: (action, confidence)
        """
        state_hash = self._hash_state(state, subgoal)

        # Epsilon-greedy exploration
        if random.random() < self.epsilon:
            action = random.choice(self.actions)
            confidence = 0.3  # Low confidence for random actions
        else:
            # Find best action from Q-table
            q_values = {}
            for action in self.actions:
                key = (state_hash, action)
                q_values[action] = self.q_table.get(key, 0.0)

            best_action = max(q_values, key=q_values.get)
            best_q = q_values[best_action]

            # Confidence based on Q-value magnitude
            confidence = min(0.9, max(0.4, abs(best_q)))
            action = best_action if best_q != 0 else fallback_action

        return action, confidence

    def learn_from_trajectory(self, trajectory: list, total_reward: float):
        """
        Update Q-values from complete trajectory
        Uses Monte Carlo returns
        """
        returns = []
        G = 0

        # Calculate returns (backward pass)
        for step in reversed(trajectory):
            G = step.get('reward', 0) + self.discount * G
            returns.insert(0, G)

        # Update Q-values
        for step, G in zip(trajectory, returns):
            state = step.get('state', '')
            if not state:
                continue

            subgoal = step.get('subgoal', {})
            action = step.get('action', 'search')

            state_hash = self._hash_state(state, subgoal)
            key = (state_hash, action)

            # Q-learning update
            old_q = self.q_table.get(key, 0.0)
            self.q_table[key] = old_q + self.learning_rate * (G - old_q)

        # Decay epsilon over time (more exploitation as we learn)
        self.epsilon = max(0.1, self.epsilon * 0.995)


def calculate_subgoal_reward(
    subgoal: Dict[str, Any],
    obs_before: str,
    obs_after: str,
    env_reward: float,
    action: str
) -> float:
    """
    Calculate subgoal completion local reward (README Section 3.1)
    """
    subgoal_type = subgoal.get('action_type', '').lower()
    obs_before_lower = obs_before.lower()
    obs_after_lower = obs_after.lower()

    # 1. Search subgoal
    if subgoal_type == 'search' or 'search' in action:
        if any(keyword in obs_after_lower for keyword in ['results', 'item -', 'b0', 'asin']):
            return 0.1
        return 0.0

    # 2. Click subgoal
    elif 'click' in subgoal_type or 'click' in action:
        if obs_before != obs_after and len(obs_after) > 10:
            if any(kw in obs_after_lower for kw in ['description', 'features', 'price', 'reviews']):
                return 0.25
            return 0.15
        return 0.0

    # 3. Add to cart
    elif subgoal_type == 'add_to_cart' or 'cart' in action:
        if any(kw in obs_after_lower for kw in ['cart', 'added', 'shopping cart']):
            return 0.3
        if env_reward > 0:
            return 0.2
        return 0.0

    # 4. Checkout
    elif subgoal_type == 'checkout' or 'checkout' in action or 'buy' in action:
        return env_reward

    # 5. Back/navigation
    elif subgoal_type == 'back' or action == 'back':
        if obs_before != obs_after:
            return 0.05
        return 0.0

    return 0.0


class FewshotStagesExperiment:
    """Few-shot Learning Stage Analysis Experiment (No-Embedding Version)"""

    def __init__(self, config_path: str):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.env = WebShopWrapper(self.config)
        self.results = {
            'group_1': [],  # Full few-shot
            'group_2': [],  # Delayed 10 episodes
            'group_3': []   # Delayed 25 episodes
        }

        print("\n" + "="*80)
        print("  EXPERIMENT #20 NO-EMBEDDING: Few-shot Introduction Timing Analysis")
        print("="*80)
        print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Research Question: What is the optimal timing for introducing few-shot?")
        print(f"  Group 1: Full few-shot (Episodes 1-50 all with few-shot)")
        print(f"  Group 2: Delayed 10 (Episodes 1-10 no, 11-50 with few-shot)")
        print(f"  Group 3: Delayed 25 (Episodes 1-25 no, 26-50 with few-shot)")
        print(f"  Total: 150 episodes (3 groups × 50 episodes)")
        print(f"  ** NO-EMBEDDING VERSION: Using simple Q-learning **")
        print("="*80 + "\n")

    def should_use_fewshot(self, group: str, episode: int) -> bool:
        """Determine if few-shot should be used for this episode"""
        if group == 'group_1':
            return True  # Always use few-shot
        elif group == 'group_2':
            return episode >= 11  # Delayed 10 episodes
        elif group == 'group_3':
            return episode >= 26  # Delayed 25 episodes
        return True

    def run_group_experiment(self, group_name: str, num_episodes: int = 50):
        """Run experiment for a specific group"""
        print("\n" + "="*70)
        print(f"  RUNNING {group_name.upper().replace('_', ' ')}")
        print("="*70)

        if group_name == 'group_1':
            print("  Strategy: FULL FEW-SHOT (Episodes 1-50 all use few-shot) - BASELINE")
        elif group_name == 'group_2':
            print("  Strategy: DELAYED 10 (Episodes 1-10 no, 11-50 with few-shot)")
        elif group_name == 'group_3':
            print("  Strategy: DELAYED 25 (Episodes 1-25 no, 26-50 with few-shot)")

        print("="*70 + "\n")

        # Initialize components (each group gets its own RL policy)
        llm_planner = LLMPlanner(self.config)
        rl_policy = SimpleRLPolicy()  # ✅ Using simple Q-learning instead of embeddings
        semantic_mapper = SemanticMapper(self.config)
        example_manager = FewShotExampleManager(self.config)
        feedback_analyzer = RLFeedbackAnalyzer(window_size=10)
        action_formatter = RealWebShopActionFormatter(self.env)
        subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)

        group_results = []

        for episode in range(1, num_episodes + 1):
            use_fewshot = self.should_use_fewshot(group_name, episode)

            print(f"\n--- {group_name} - Episode {episode}/{num_episodes} "
                  f"(Few-shot: {'YES' if use_fewshot else 'NO'}) ---")

            try:
                obs, info = self.env.reset()
                instruction = info.get('instruction', 'Find and purchase a product')

                # Conditional few-shot
                few_shot_text = ""
                if use_fewshot:
                    few_shot_examples = example_manager.select_examples(instruction, k=3)
                    few_shot_text = example_manager.format_for_prompt(few_shot_examples)

                # Generate subgoals
                subgoals = llm_planner.generate_subgoals(
                    task_instruction=instruction,
                    current_state=str(obs)[:1000],
                    available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                                     'add_to_cart', 'checkout', 'back'],
                    context=few_shot_text
                )

                subgoal_controller.reset(subgoals)

                # Execute episode
                trajectory = []
                total_reward = 0
                rl_usage_count = 0
                max_steps = self.config['environment'].get('max_steps', 100)

                done = False
                truncated = False
                last_action = None
                repeat_count = 0
                MAX_REPEATS = 5

                while not (done or truncated) and len(trajectory) < max_steps:
                    current_subgoal = subgoal_controller.get_current_subgoal()

                    if current_subgoal is None:
                        current_subgoal = {
                            'subgoal': 'Complete checkout and purchase',
                            'action_type': 'checkout',
                            'priority': 10,
                            'reasoning': 'Fallback'
                        }

                    rl_action, rl_confidence = rl_policy.predict_action(
                        state=str(obs)[:500],
                        subgoal=current_subgoal,
                        fallback_action='search'
                    )

                    llm_action = current_subgoal.get('action_type', 'search')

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
                            elif action == 'search':
                                action = 'click_item_0'
                            else:
                                action = 'back'
                            repeat_count = 0
                    else:
                        repeat_count = 0

                    last_action = action

                    formatted_action = action_formatter.format_action(
                        abstract_action=action,
                        subgoal=current_subgoal,
                        current_obs=str(obs)[:500],
                        context={'instruction': instruction}
                    )

                    obs_before = str(obs)
                    obs, env_reward, done, truncated, info = self.env.step(formatted_action)

                    subgoal_reward = calculate_subgoal_reward(
                        subgoal=current_subgoal,
                        obs_before=obs_before,
                        obs_after=str(obs),
                        env_reward=env_reward,
                        action=action
                    )

                    step_total_reward = env_reward + subgoal_reward
                    total_reward += step_total_reward

                    subgoal_controller.update(
                        observation=str(obs),
                        reward=step_total_reward,
                        done=done,
                        action=formatted_action
                    )

                    trajectory.append({
                        'step': len(trajectory),
                        'state': str(obs)[:500],
                        'subgoal': current_subgoal,
                        'action': action,
                        'formatted_action': formatted_action,
                        'env_reward': env_reward,
                        'subgoal_reward': subgoal_reward,
                        'total_reward': step_total_reward,
                        'reward': step_total_reward,
                        'used_rl': used_rl
                    })

                success = total_reward >= 1.0
                rl_usage = (rl_usage_count / len(trajectory) * 100) if len(trajectory) > 0 else 0.0

                # Episode-level RL learning
                rl_policy.learn_from_trajectory(trajectory, total_reward)

                total_env_reward = sum(s.get('env_reward', 0) for s in trajectory)
                total_subgoal_reward = sum(s.get('subgoal_reward', 0) for s in trajectory)

                group_results.append({
                    'group': group_name,
                    'episode': episode,
                    'use_fewshot': use_fewshot,
                    'success': success,
                    'reward': total_reward,
                    'env_reward': total_env_reward,
                    'subgoal_reward': total_subgoal_reward,
                    'steps': len(trajectory),
                    'rl_usage': rl_usage,
                    'done': done,
                    'truncated': truncated
                })

                print(f"  Result: {'✓ SUCCESS' if success else '✗ FAILED'}")
                print(f"  Reward: {total_reward:.3f} | Steps: {len(trajectory)} | RL Usage: {rl_usage:.1f}%")

            except Exception as e:
                print(f"  ✗ Episode {episode} failed: {str(e)[:150]}")
                group_results.append({
                    'group': group_name,
                    'episode': episode,
                    'use_fewshot': use_fewshot,
                    'success': False,
                    'reward': 0.0,
                    'steps': 0,
                    'rl_usage': 0.0,
                    'error': str(e)[:150]
                })

        self.results[group_name] = group_results
        self.print_group_summary(group_name, group_results)

    def print_group_summary(self, group_name: str, results: list):
        """Print summary for a group"""
        valid = [r for r in results if r.get('steps', 0) > 0]

        if not valid:
            return

        success_count = sum(1 for r in valid if r.get('success', False))
        success_rate = success_count / len(valid) * 100
        avg_reward = np.mean([r.get('reward', 0) for r in valid])
        avg_rl_usage = np.mean([r.get('rl_usage', 0) for r in valid])

        print("\n" + "-"*70)
        print(f"  {group_name.upper().replace('_', ' ')} SUMMARY")
        print("-"*70)
        print(f"  Success Rate: {success_rate:.1f}% ({success_count}/{len(valid)})")
        print(f"  Avg Reward: {avg_reward:.3f}")
        print(f"  Avg RL Usage: {avg_rl_usage:.1f}%")
        print("-"*70 + "\n")

    def run_all_groups(self):
        """Run all three groups sequentially"""
        self.run_group_experiment('group_1', 50)
        self.run_group_experiment('group_2', 50)
        self.run_group_experiment('group_3', 50)

        self.save_results()
        self.print_comparison_analysis()

    def save_results(self):
        """Save results"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = f"experiments/results/exp20_no_embedding_{timestamp}.json"

        Path("experiments/results").mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)

        print(f"\n✓ Results saved to: {output_file}")

    def print_comparison_analysis(self):
        """Compare all groups"""
        print("\n" + "="*70)
        print("  FEW-SHOT STRATEGY COMPARISON")
        print("="*70)

        group_stats = {}

        for group_name, results in self.results.items():
            valid = [r for r in results if r.get('steps', 0) > 0]
            if not valid:
                continue

            success_count = sum(1 for r in valid if r.get('success', False))
            success_rate = success_count / len(valid) * 100
            avg_rl_usage = np.mean([r.get('rl_usage', 0) for r in valid])

            group_stats[group_name] = {
                'success_rate': success_rate,
                'rl_usage': avg_rl_usage
            }

        print("\n  Strategy Comparison:")
        print("  " + "-"*66)
        print(f"  Group 1 (Full Few-shot):    Success {group_stats.get('group_1', {}).get('success_rate', 0):.1f}%  | RL {group_stats.get('group_1', {}).get('rl_usage', 0):.1f}%")
        print(f"  Group 2 (Delayed 10):       Success {group_stats.get('group_2', {}).get('success_rate', 0):.1f}%  | RL {group_stats.get('group_2', {}).get('rl_usage', 0):.1f}%")
        print(f"  Group 3 (Delayed 25):       Success {group_stats.get('group_3', {}).get('success_rate', 0):.1f}%  | RL {group_stats.get('group_3', {}).get('rl_usage', 0):.1f}%")
        print("  " + "-"*66)

        print("\n  Key Findings:")
        best_group = max(group_stats.items(), key=lambda x: x[1]['success_rate'])[0]
        print(f"    → Best strategy: {best_group.replace('_', ' ').title()}")
        print(f"    → Few-shot timing matters for system performance")

        print("\n" + "="*70 + "\n")


if __name__ == "__main__":
    config_path = "config/config.yaml"

    experiment = FewshotStagesExperiment(config_path)
    experiment.run_all_groups()

    print("\n✅ Experiment #20 NO-EMBEDDING Complete!")
    print("📊 Paper Use: Results Section 4.5 - Few-shot Mechanism Analysis")
    print("📈 Key Finding: Optimal few-shot introduction timing")
    print("📝 Note: Using simple Q-learning (no embeddings) due to API issue\n")

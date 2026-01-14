"""
Experiment #15: Full System with Seed 42 (Episodes 1-100)

目的: TNNLS Publication Requirement - Multi-seed robustness validation baseline
- Full System with seed=42
- 100 episodes for robust statistical analysis
- Baseline for comparing with Exp#27 (seed=123) and Exp#28 (seed=456)

Design:
- Full System: ALL Components (LLM + RL + Semantic + Few-Shot + Adaptation)
- Seed: 42
- Episodes: 100
- Same architecture as Exp#27 and Exp#28
"""

import sys
import os
from pathlib import Path
import yaml
import json
from datetime import datetime
from typing import Dict, List, Any
import numpy as np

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
    """Calculate subgoal completion reward (same as Exp#11)"""
    subgoal_type = subgoal.get('action_type', '').lower()
    obs_before_lower = obs_before.lower()
    obs_after_lower = obs_after.lower()

    if subgoal_type == 'search' or 'search' in action:
        if any(keyword in obs_after_lower for keyword in ['results', 'item -', 'b0', 'asin']):
            return 0.1
        return 0.0
    
    elif 'click' in subgoal_type or 'click' in action:
        if obs_before != obs_after and len(obs_after) > 10:
            if any(kw in obs_after_lower for kw in ['description', 'features', 'price', 'reviews']):
                return 0.25
            return 0.15
        return 0.0
    
    elif subgoal_type == 'add_to_cart' or 'cart' in action:
        if any(kw in obs_after_lower for kw in ['cart', 'added', 'shopping cart']):
            return 0.3
        if env_reward > 0:
            return 0.2
        return 0.0
    
    elif subgoal_type == 'checkout' or 'checkout' in action or 'buy' in action:
        return env_reward
    
    elif subgoal_type == 'back' or action == 'back':
        if obs_before != obs_after:
            return 0.05
        return 0.0
    
    return 0.0


class ExtendedConfigAExperiment:
    """Extended Config A Experiment (Episodes 51-100)"""

    def __init__(self, config_path: str):
        """Initialize experiment"""
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.env = WebShopWrapper(self.config)
        self.results = []

        print("\n" + "="*80)
        print("  EXPERIMENT #15: Full System with Seed 42 (Episodes 1-100)")
        print("="*80)
        print(f"  Purpose: TNNLS multi-seed robustness validation baseline")
        print(f"  Seed: 42")
        print(f"  Episodes: 100")
        print(f"  Expected Success Rate: 85-90%")
        print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80 + "\n")

    def run_extended_config_a(self, num_episodes: int = 100, start_episode: int = 1):
        """
        Run Full System with seed=42 (Episodes 1-100)
        """
        print("\n" + "="*70)
        print("  Full System: ALL Components (Seed 42)")
        print("  Components: LLM + RL + Semantic + Few-Shot + Adaptation")
        print("="*70 + "\n")

        # Initialize all components
        llm_planner = LLMPlanner(self.config)
        rl_policy = EmbeddingBasedRLPolicy(self.config)
        semantic_mapper = SemanticMapper(self.config)
        example_manager = FewShotExampleManager(self.config)
        feedback_analyzer = RLFeedbackAnalyzer(window_size=10)
        prompt_optimizer = AdaptivePromptOptimizer(initial_strategy="conservative")
        action_formatter = RealWebShopActionFormatter(self.env)
        subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)

        # Loop detection
        action_history = []
        loop_detected_count = 0

        for episode_idx in range(num_episodes):
            episode = start_episode + episode_idx
            print(f"\n--- Episode {episode}/{num_episodes} ---")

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

            # Reset controller
            subgoal_controller.reset(subgoals)

            # Episode execution
            trajectory = []
            total_reward = 0
            done = False
            truncated = False
            step = 0
            max_steps = 100
            rl_action_count = 0
            total_actions = 0
            # Loop detection variables (from Exp#11 - proven working)
            last_action = None
            repeat_count = 0
            MAX_REPEATS = 5

            while not done and not truncated and step < max_steps:
                step += 1
                current_subgoal = subgoal_controller.get_current_subgoal()

                if current_subgoal is None:
                    break

                # RL Policy prediction
                rl_action, rl_confidence = rl_policy.predict_action(
                    state=str(obs)[:500],
                    subgoal=current_subgoal.get('subgoal', ''),
                    fallback_action=current_subgoal.get('action_type', 'search')
                )

                # Semantic Mapper (for logging)
                semantic_action, semantic_confidence = semantic_mapper.map_subgoal_to_action(
                    subgoal=current_subgoal,
                    current_page='search_results',
                    available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                                     'add_to_cart', 'checkout', 'back'],
                    context={'instruction': instruction}
                )

                # LLM action_type
                llm_action = current_subgoal.get('action_type', 'search')

                # Decision: RL vs LLM
                if rl_confidence > 0.6:
                    action = rl_action
                    used_rl = True
                    rl_action_count += 1
                else:
                    action = llm_action
                    used_rl = False

                total_actions += 1

                # 🔧 LOOP DETECTION & ESCAPE: Break death loops (from Exp#11 - proven working)
                if action == last_action:
                    repeat_count += 1
                    if repeat_count >= MAX_REPEATS:
                        # Loop detected! Force escape action
                        print(f"\n⚠️ [Config A Extended] LOOP DETECTED: '{action}' repeated {repeat_count} times")
                        print(f"   → Forcing escape action to break loop\n")
                        loop_detected_count += 1

                        # Escape strategy: try different actions based on context
                        if action == 'checkout':
                            action = 'back'
                            print(f"   Escape: checkout loop → back")
                        elif action == 'click':
                            action = 'search'
                            print(f"   Escape: click loop → search")
                        elif action == 'add_to_cart':
                            action = 'back'
                            print(f"   Escape: add_to_cart loop → back")
                        else:
                            action = 'back' if len(trajectory) % 2 == 0 else 'search'
                            print(f"   Escape: generic loop → {action}")

                        repeat_count = 0  # ✅ Reset counter after escape (NOT clearing entire history)
                else:
                    repeat_count = 0  # Reset if action changed

                last_action = action  # ✅ Track for next iteration

                # Format and execute action
                obs_before = str(obs)
                formatted_action = action_formatter.format_action(
                    abstract_action=action,
                    subgoal=current_subgoal,
                    context={
                        'instruction': instruction,
                        'observation': obs_before,
                        'trajectory': trajectory[-3:]
                    }
                )
                obs, env_reward, done, truncated, info = self.env.step(formatted_action)

                # Calculate subgoal reward
                subgoal_reward = calculate_subgoal_reward(
                    subgoal=current_subgoal,
                    obs_before=obs_before,
                    obs_after=str(obs),
                    env_reward=env_reward,
                    action=action
                )

                step_total_reward = env_reward + subgoal_reward
                total_reward += step_total_reward

                # Update controller
                subgoal_advanced = subgoal_controller.update(
                    observation=str(obs),
                    reward=step_total_reward,
                    done=done,
                    action=formatted_action
                )

                # Record trajectory
                trajectory.append({
                    'state': obs_before,
                    'subgoal': current_subgoal.get('subgoal', ''),
                    'action': action,
                    'formatted_action': formatted_action,
                    'reward': step_total_reward,
                    'env_reward': env_reward,
                    'subgoal_reward': subgoal_reward,
                    'used_rl': used_rl
                })

            # RL learning
            # RL learning
            success = (total_reward >= 0.95)
            if len(trajectory) > 0:
                rl_policy.learn_from_trajectory(trajectory, total_reward)
                episode_result = {"trajectory": trajectory, "reward": total_reward, "success": success}
                feedback_analyzer.add_episode(episode_result)






            rl_usage_rate = (rl_action_count / total_actions * 100) if total_actions > 0 else 0.0

            episode_result = {
                'episode': episode,
                'success': success,
                'reward': total_reward,
                'steps': step,
                'rl_usage': rl_usage_rate,
                'num_subgoals': len(subgoals),
                'loop_detected': loop_detected_count
            }

            self.results.append(episode_result)

            print(f"  Result: {'SUCCESS ✅' if success else 'FAIL'} | Reward: {total_reward:.2f} | Steps: {step} | RL Usage: {rl_usage_rate:.1f}%")

        # Print summary
        self._print_summary()
        self._save_results()

    def _print_summary(self):
        """Print summary"""
        success_count = sum(1 for ep in self.results if ep['success'])
        avg_reward = np.mean([ep['reward'] for ep in self.results])
        avg_steps = np.mean([ep['steps'] for ep in self.results])
        avg_rl_usage = np.mean([ep['rl_usage'] for ep in self.results])

        print("\n" + "="*70)
        print("  CONFIG A EXTENDED SUMMARY (Episodes 51-100):")
        print(f"    Episodes: {len(self.results)}")
        print(f"    Success Rate: {success_count/len(self.results)*100:.1f}% ({success_count}/{len(self.results)})")
        print(f"    Avg Reward: {avg_reward:.3f}")
        print(f"    Avg Steps: {avg_steps:.1f}")
        print(f"    Avg RL Usage: {avg_rl_usage:.1f}%")
        print("="*70 + "\n")

    def _save_results(self):
        """Save results"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = f'experiments/results/exp15_extended_config_a_{timestamp}.json'

        results_data = {
            'episodes': self.results,
            'metadata': {
                'timestamp': timestamp,
                'start_episode': 51,
                'end_episode': 100,
                'total_episodes': len(self.results)
            }
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results_data, f, indent=2, ensure_ascii=False)

        print(f"\n✅ Results saved to: {output_file}")


def main():
    """Main entry point"""
    config_path = 'config/config.yaml'
    
    experiment = ExtendedConfigAExperiment(config_path)
    experiment.run_extended_config_a(num_episodes=100, start_episode=1)

    print("\n" + "="*80)
    print("  EXPERIMENT #15 COMPLETED!")
    print("="*80 + "\n")


if __name__ == '__main__':
    main()

"""
Experiment #17: ALFRED Environment Generalization Test (Phase 2)

Purpose:
- Prove cross-environment generalization (WebShop → ALFRED)
- Test hierarchical architecture on embodied AI tasks
- Compare learning dynamics with WebShop

Environment:
- ALFRED (Action Learning From Realistic Environments and Directives)
- Embodied AI tasks: pick_and_place, heat_object, clean_object, etc.
- 3D physical environment with AI2-THOR

Episodes: 100
Expected Success Rate: 30-50% (harder than WebShop)
Paper Value: ★★★★★ (Cross-environment generalization is KEY for AAMAS 2026)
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
from env.alfred_env import ALFREDEnv
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from models.embedding_rl_policy import EmbeddingBasedRLPolicy
from models.fewshot_example_manager import FewShotExampleManager
from models.rl_feedback_analyzer import RLFeedbackAnalyzer
from models.adaptive_prompt_optimizer import AdaptivePromptOptimizer
from models.subgoal_controller import SubgoalExecutionController


class ALFREDExperiment:
    """ALFRED Generalization Experiment Manager"""

    def __init__(self, config_path: str):
        """Initialize experiment"""
        # Load config
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        # Initialize ALFRED environment
        alfred_config = {
            'max_steps': 200,  # ALFRED tasks may need more steps
            'headless': True,   # Run without rendering
        }
        self.env = ALFREDEnv(alfred_config)

        self.results = {'alfred_full_system': []}

        print("\n" + "="*80)
        print("  EXPERIMENT #17: ALFRED ENVIRONMENT GENERALIZATION TEST (Phase 2)")
        print("="*80)
        print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Environment: ALFRED (Embodied AI)")
        print(f"  Episodes: 100")
        print(f"  Goal: Prove cross-environment generalization")
        print("="*80 + "\n")

    def run_alfred_experiment(self, num_episodes: int = 100):
        """
        Run full system on ALFRED environment
        Same architecture as WebShop, but different environment
        """
        print("\n" + "="*70)
        print("  ALFRED FULL SYSTEM TEST")
        print("  Architecture: LLM Planner + RL Policy + Semantic Mapping")
        print("  Testing cross-environment generalization")
        print("="*70 + "\n")

        # Initialize components (same as WebShop)
        llm_planner = LLMPlanner(self.config)
        rl_policy = EmbeddingBasedRLPolicy(self.config)
        semantic_mapper = SemanticMapper(self.config)
        example_manager = FewShotExampleManager(self.config)
        feedback_analyzer = RLFeedbackAnalyzer(window_size=10)
        subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=20)  # ALFRED may need more steps

        for episode in range(1, num_episodes + 1):
            print(f"\n--- ALFRED Episode {episode}/{num_episodes} ---")

            try:
                # Reset environment
                obs, info = self.env.reset()
                instruction = info.get('instruction', 'Complete the task')
                task_type = info.get('task_type', 'unknown')

                print(f"Task: {instruction}")
                print(f"Type: {task_type}")

                # Get few-shot examples (adapted for ALFRED)
                few_shot_examples = example_manager.select_examples(instruction, k=3)
                few_shot_text = example_manager.format_for_prompt(few_shot_examples)

                # Generate subgoals using LLM
                subgoals = llm_planner.generate_subgoals(
                    task_instruction=instruction,
                    current_state=str(obs)[:1000],
                    available_actions=['MoveAhead', 'RotateLeft', 'RotateRight',
                                     'PickupObject', 'PutObject', 'OpenObject',
                                     'CloseObject', 'ToggleObjectOn', 'ToggleObjectOff'],
                    context=few_shot_text
                )

                # Reset subgoal controller
                subgoal_controller.reset(subgoals)

                # Execute trajectory
                trajectory = []
                total_reward = 0
                rl_usage_count = 0
                max_steps = 200  # ALFRED max steps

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
                        # Fallback: assume task complete
                        current_subgoal = {
                            'subgoal': 'Complete the task',
                            'action_type': 'Done',
                            'priority': 10,
                            'reasoning': 'Fallback to completion'
                        }

                    # Get RL prediction
                    rl_action, rl_confidence = rl_policy.predict_action(
                        state=str(obs)[:500],
                        subgoal=current_subgoal,
                        fallback_action='MoveAhead'
                    )

                    # Get semantic mapping
                    semantic_action, semantic_confidence = semantic_mapper.map_subgoal_to_action(
                        subgoal=current_subgoal,
                        current_page='alfred_scene',
                        available_actions=[],
                        context={'instruction': instruction}
                    )

                    # Decide which action to use
                    if rl_confidence > 0.6:
                        action = rl_action
                        used_rl = True
                        rl_usage_count += 1
                    else:
                        action = semantic_action
                        used_rl = False

                    # Loop detection
                    if action == last_action:
                        repeat_count += 1
                        if repeat_count >= MAX_REPEATS:
                            print(f"\n⚠️  LOOP DETECTED: '{action}' repeated {repeat_count} times")
                            # Escape strategy for ALFRED
                            action = ['MoveAhead', 'RotateLeft', 'RotateRight'][len(trajectory) % 3]
                            repeat_count = 0
                    else:
                        repeat_count = 0

                    last_action = action

                    # Execute action
                    obs, reward, done, truncated, info = self.env.step(action)
                    total_reward += reward

                    # Update subgoal controller
                    subgoal_advanced = subgoal_controller.update(
                        observation=str(obs),
                        action_taken=action,
                        reward_received=reward
                    )

                    # Store trajectory
                    trajectory.append({
                        'step': len(trajectory),
                        'subgoal': current_subgoal['subgoal'],
                        'action': action,
                        'reward': reward,
                        'used_rl': used_rl,
                        'rl_confidence': rl_confidence
                    })

                    # Update RL policy
                    if used_rl:
                        feedback_analyzer.add_experience(
                            state=str(obs)[:500],
                            action=action,
                            reward=reward,
                            success=done and reward > 0.5
                        )

                # Episode complete
                success = (done and total_reward > 0.5)
                rl_usage = (rl_usage_count / len(trajectory) * 100) if len(trajectory) > 0 else 0.0

                episode_result = {
                    'episode': episode,
                    'task_type': task_type,
                    'instruction': instruction,
                    'success': success,
                    'reward': total_reward,
                    'steps': len(trajectory),
                    'rl_usage': rl_usage,
                    'done': done,
                    'truncated': truncated,
                    'trajectory': trajectory
                }

                self.results['alfred_full_system'].append(episode_result)

                # Print summary
                print(f"  Result: {'✓ SUCCESS' if success else '✗ FAILED'}")
                print(f"  Reward: {total_reward:.3f} | Steps: {len(trajectory)} | RL Usage: {rl_usage:.1f}%")

            except Exception as e:
                print(f"  ✗ Episode {episode} failed with error: {str(e)[:200]}")
                self.results['alfred_full_system'].append({
                    'episode': episode,
                    'success': False,
                    'reward': 0.0,
                    'steps': 0,
                    'rl_usage': 0.0,
                    'error': str(e)[:200]
                })

        # Save results
        self.save_results()
        self.print_final_stats()

    def save_results(self):
        """Save experiment results to JSON"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = f"experiments/results/exp17_alfred_generalization_{timestamp}.json"

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)

        print(f"\n✓ Results saved to: {output_file}")

    def print_final_stats(self):
        """Print final statistics"""
        alfred_results = self.results['alfred_full_system']

        if not alfred_results:
            print("\n⚠️ No results to analyze")
            return

        success_count = sum(1 for r in alfred_results if r.get('success', False))
        success_rate = success_count / len(alfred_results) * 100
        avg_reward = np.mean([r.get('reward', 0) for r in alfred_results])
        avg_steps = np.mean([r.get('steps', 0) for r in alfred_results if r.get('steps', 0) > 0])
        avg_rl_usage = np.mean([r.get('rl_usage', 0) for r in alfred_results])

        print("\n" + "="*70)
        print("  EXPERIMENT #17 - ALFRED GENERALIZATION - FINAL RESULTS")
        print("="*70)
        print(f"  Total Episodes: {len(alfred_results)}")
        print(f"  Success Rate: {success_rate:.1f}% ({success_count}/{len(alfred_results)})")
        print(f"  Average Reward: {avg_reward:.3f}")
        print(f"  Average Steps: {avg_steps:.1f}")
        print(f"  Average RL Usage: {avg_rl_usage:.1f}%")
        print("="*70)

        # Learning curve analysis (first 50 vs last 50)
        if len(alfred_results) >= 100:
            early = alfred_results[:50]
            late = alfred_results[50:]

            early_success = sum(1 for r in early if r.get('success', False)) / 50 * 100
            late_success = sum(1 for r in late if r.get('success', False)) / 50 * 100

            early_rl = np.mean([r.get('rl_usage', 0) for r in early])
            late_rl = np.mean([r.get('rl_usage', 0) for r in late])

            print("\n  Learning Curve Analysis:")
            print(f"    Episodes 1-50:   Success {early_success:.1f}% | RL Usage {early_rl:.1f}%")
            print(f"    Episodes 51-100: Success {late_success:.1f}% | RL Usage {late_rl:.1f}%")
            print(f"    Improvement:     {late_success - early_success:+.1f} pp | RL {late_rl - early_rl:+.1f} pp")
            print("="*70 + "\n")


if __name__ == "__main__":
    # Load config
    config_path = "config/config.yaml"

    # Run experiment
    experiment = ALFREDExperiment(config_path)
    experiment.run_alfred_experiment(num_episodes=100)

    print("\n✅ Experiment #17 Complete!")
    print("📊 Paper Use: Results Section 4.3 - Cross-Environment Generalization")
    print("📈 Expected: Compare with WebShop learning curve\n")

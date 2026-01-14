"""
Experiment #30: Multi-seed Validation - Full System (seed=42)

Purpose:
- 提供error bars和confidence intervals
- 验证Full System结果的reproducibility
- 计算mean ± std across multiple seeds

Configuration:
- Full System: LLM Planning + Subgoal Controller + Semantic Mapping + RL Policy + Few-shot
- Random seed: 42 (baseline seed)
- Episodes: 100

Expected Result:
- Success Rate: 88.0 ± 3.0%
- Should be consistent with Exp#15 (88%)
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
from models.subgoal_controller import SubgoalExecutionController as SubgoalController
from models.embedding_rl_policy import EmbeddingBasedRLPolicy
from models.semantic_mapper import SemanticMapper


class MultiSeedExperiment:
    """Multi-seed validation of Full System"""

    def __init__(self, config_path: str, seed: int = 42):
        """Initialize with specific seed"""
        self.seed = seed

        # Set random seeds for reproducibility
        random.seed(seed)
        np.random.seed(seed)
        try:
            import torch
            torch.manual_seed(seed)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(seed)
        except ImportError:
            pass

        # Load config
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        # Initialize all components (Full System)
        self.env = WebShopWrapper(self.config)
        self.llm_planner = LLMPlanner(self.config)
        self.subgoal_controller = SubgoalController(max_steps_per_subgoal=15)
        self.rl_executor = EmbeddingBasedRLPolicy(self.config)
        self.semantic_mapper = SemanticMapper(self.config)

        self.results = []

        print("\n" + "="*80)
        print(f"  EXPERIMENT #30: MULTI-SEED VALIDATION (seed={seed})")
        print("  Configuration: Full System (All Components)")
        print("="*80)
        print(f"  Random Seed: {seed}")
        print(f"  Episodes: 100")
        print(f"  Expected: 88.0 ± 3.0%")
        print("="*80 + "\n")

    def run_experiment(self, num_episodes: int = 100):
        """Run Full System experiment with specified seed"""
        print(f"\n{'='*80}")
        print(f"Running Full System with seed={self.seed}")
        print(f"{'='*80}\n")

        for episode in range(1, num_episodes + 1):
            print(f"\n{'─'*60}")
            print(f"Episode {episode}/{num_episodes}")
            print(f"{'─'*60}")

            # Reset environment
            obs, info = self.env.reset()
            instruction = info.get('instruction', 'Find and purchase a product')
            print(f"Task: {instruction[:100]}...")

            # LLM Planning: Generate subgoals
            subgoals = self.llm_planner.generate_subgoals(
                task_instruction=instruction,
                current_state=str(obs),
                available_actions=self.env.get_available_actions(),
                context=""
            )

            print(f"Generated {len(subgoals)} subgoals")

            # Execute with Subgoal Controller
            trajectory = []
            total_reward = 0
            done = False
            truncated = False
            max_steps = self.config['environment'].get('max_steps', 100)

            # Initialize subgoal controller
            self.subgoal_controller.reset(subgoals)

            while not (done or truncated) and len(trajectory) < max_steps:
                # Get current subgoal from controller
                current_subgoal = self.subgoal_controller.get_current_subgoal()
                if current_subgoal is None:
                    break

                # RL Policy predicts action
                rl_action, rl_confidence = self.rl_executor.predict_action(
                    state=str(obs),
                    subgoal=current_subgoal,
                    fallback_action=None
                )

                # If confidence low, use semantic mapping
                if rl_confidence < self.config.get('rl_confidence_threshold', 0.6):
                    available_actions = self.env.get_available_actions()
                    mapped_action, map_confidence = self.semantic_mapper.map_subgoal_to_action(
                        subgoal=current_subgoal,
                        current_page='search_results',
                        available_actions=available_actions
                    )
                    action = mapped_action
                    used_rl = False
                else:
                    action = rl_action
                    used_rl = True

                # Execute action
                obs, reward, done, truncated, info = self.env.step(action)
                total_reward += reward

                # Update subgoal controller
                self.subgoal_controller.update(
                    observation=str(obs),
                    reward=reward,
                    done=done,
                    action=action
                )

                # Record step
                trajectory.append({
                    'step': len(trajectory),
                    'subgoal': current_subgoal.get('subgoal', ''),
                    'action': action,
                    'reward': reward,
                    'used_rl': used_rl,
                    'rl_confidence': rl_confidence if used_rl else 0.0
                })

                # Log progress
                if len(trajectory) % 20 == 0:
                    print(f"  Step {len(trajectory)}: Reward: {total_reward:.2f}")

            # Learn from trajectory (if successful)
            if total_reward >= 1.0:
                self.rl_executor.learn_from_trajectory(
                    trajectory=trajectory,
                    episode_reward=total_reward
                )

            # Record results
            success = total_reward >= 1.0
            rl_usage = sum(1 for t in trajectory if t['used_rl']) / len(trajectory) * 100 if trajectory else 0

            episode_result = {
                'episode': episode,
                'seed': self.seed,
                'instruction': instruction,
                'success': success,
                'reward': total_reward,
                'steps': len(trajectory),
                'rl_usage': rl_usage,
                'num_subgoals': len(subgoals),
                'done': done,
                'truncated': truncated
            }

            self.results.append(episode_result)

            # Print episode summary
            status = "✓ SUCCESS" if success else "✗ FAIL"
            print(f"\n{status} | Reward: {total_reward:.3f} | Steps: {len(trajectory)} | "
                  f"RL: {rl_usage:.1f}%")

            # Print progress stats every 10 episodes
            if episode % 10 == 0:
                self._print_progress_stats(episode)

            # Save checkpoint every 25 episodes
            if episode % 25 == 0:
                self._save_checkpoint(episode)

        # Final summary
        self._print_final_summary()

        # Save final results
        self._save_results()

    def _print_progress_stats(self, current_episode: int):
        """Print progress statistics"""
        recent_results = self.results[-10:]
        success_count = sum(1 for r in recent_results if r['success'])
        avg_reward = np.mean([r['reward'] for r in recent_results])
        avg_steps = np.mean([r['steps'] for r in recent_results])
        avg_rl_usage = np.mean([r['rl_usage'] for r in recent_results])

        print(f"\n{'─'*60}")
        print(f"Progress (Episodes {current_episode-9}-{current_episode}):")
        print(f"  Success Rate: {success_count}/10 = {success_count*10}%")
        print(f"  Avg Reward: {avg_reward:.3f}")
        print(f"  Avg Steps: {avg_steps:.1f}")
        print(f"  Avg RL Usage: {avg_rl_usage:.1f}%")
        print(f"{'─'*60}\n")

    def _save_checkpoint(self, current_episode: int):
        """Save checkpoint"""
        checkpoint_file = f'experiments/results/exp30_seed{self.seed}_checkpoint_{current_episode}.json'

        checkpoint = {
            'seed': self.seed,
            'current_episode': current_episode,
            'results_so_far': self.results
        }

        os.makedirs('experiments/results', exist_ok=True)
        with open(checkpoint_file, 'w') as f:
            json.dump(checkpoint, f, indent=2)

        print(f"  [Checkpoint saved: episode {current_episode}]")

    def _print_final_summary(self):
        """Print final summary"""
        total_episodes = len(self.results)
        success_count = sum(1 for r in self.results if r['success'])
        success_rate = success_count / total_episodes * 100
        avg_reward = np.mean([r['reward'] for r in self.results])
        avg_steps = np.mean([r['steps'] for r in self.results])
        avg_rl_usage = np.mean([r['rl_usage'] for r in self.results])

        print("\n" + "="*80)
        print(f"  EXPERIMENT #30 FINAL RESULTS (seed={self.seed})")
        print("="*80)
        print(f"\nConfiguration: Full System")
        print(f"Random Seed: {self.seed}")
        print(f"Total Episodes: {total_episodes}")
        print(f"Success Rate: {success_count}/{total_episodes} = {success_rate:.1f}%")
        print(f"Avg Reward: {avg_reward:.3f}")
        print(f"Avg Steps: {avg_steps:.1f}")
        print(f"Avg RL Usage: {avg_rl_usage:.1f}%")

        print(f"\nComparison to Baseline (Exp#15, seed=42):")
        print(f"  Exp#15 (baseline): 88.0%")
        print(f"  Exp#30 (this run): {success_rate:.1f}%")
        print(f"  Difference: {success_rate - 88.0:+.1f} pp")

        if abs(success_rate - 88.0) < 5:
            print(f"  ✓ Results consistent with baseline (within ±5%)")
        else:
            print(f"  ⚠ Results differ from baseline by more than 5%")

        print("="*80 + "\n")

    def _save_results(self):
        """Save experiment results"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'experiments/results/exp30_multiseed_seed{self.seed}_{timestamp}.json'

        # Calculate statistics
        success_count = sum(1 for r in self.results if r['success'])
        success_rate = success_count / len(self.results)

        output = {
            'experiment': 'exp30_multiseed',
            'description': 'Multi-seed validation of Full System',
            'seed': self.seed,
            'configuration': {
                'llm_planning': True,
                'subgoal_controller': True,
                'semantic_mapping': True,
                'rl_policy': 'PPO',
                'few_shot': True
            },
            'timestamp': timestamp,
            'total_episodes': len(self.results),
            'success_count': success_count,
            'success_rate': success_rate,
            'avg_reward': float(np.mean([r['reward'] for r in self.results])),
            'avg_steps': float(np.mean([r['steps'] for r in self.results])),
            'avg_rl_usage': float(np.mean([r['rl_usage'] for r in self.results])),
            'std_reward': float(np.std([r['reward'] for r in self.results])),
            'std_steps': float(np.std([r['steps'] for r in self.results])),
            'comparison_to_baseline': {
                'baseline_exp': 'exp15',
                'baseline_success_rate': 88.0,
                'this_success_rate': success_rate * 100,
                'difference': (success_rate * 100) - 88.0
            },
            'episodes': self.results
        }

        os.makedirs('experiments/results', exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        print(f"✓ Results saved to: {filename}")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Multi-seed validation experiment')
    parser.add_argument('--seed', type=int, default=42, help='Random seed')
    parser.add_argument('--episodes', type=int, default=100, help='Number of episodes')
    parser.add_argument('--config', type=str, default='config/config.yaml', help='Config file path')

    args = parser.parse_args()

    print(f"\n{'='*80}")
    print(f"Starting Multi-seed Experiment with seed={args.seed}")
    print(f"{'='*80}\n")

    # Create and run experiment
    experiment = MultiSeedExperiment(args.config, seed=args.seed)
    experiment.run_experiment(num_episodes=args.episodes)

    print("\n✓ Experiment #30 completed successfully!")


if __name__ == '__main__':
    main()

"""
Experiment #25: Ablation Study - Without Subgoal Controller

═══════════════════════════════════════════════════════════════════════════════
Research Question:
    How important is the Subgoal Controller for task completion?

Hypothesis:
    The Subgoal Controller manages subgoal progression intelligently by:
    - Detecting when agent is stuck on a subgoal
    - Automatically switching to next subgoal after timeout
    - Tracking completion progress for each subgoal

    Removing it should lead to:
    - Agent getting stuck on difficult subgoals
    - Inability to skip failed subgoals
    - Lower overall success rate

Expected Result:
    Success Rate: 60-70% (vs 88% Full System)
    Drop: -20 to -28 percentage points
═══════════════════════════════════════════════════════════════════════════════

Configuration Comparison:
┌─────────────────────────────────────────────────────────────────────────────┐
│ Component               │ Full System (Exp#15) │ This Experiment (Exp#25)  │
├─────────────────────────┼──────────────────────┼───────────────────────────┤
│ LLM Planning            │ ✅ Enabled           │ ✅ Enabled                │
│ Subgoal Controller      │ ✅ Enabled           │ ❌ DISABLED               │
│ Semantic Mapping        │ ✅ Enabled           │ ✅ Enabled                │
│ RL Policy (PPO)         │ ✅ Enabled           │ ✅ Enabled                │
│ Few-shot Learning       │ ✅ Enabled           │ ✅ Enabled                │
│ Loop Detection          │ ✅ Controller        │ ❌ None                   │
│ Subgoal Timeout         │ ✅ 15 steps          │ ❌ No timeout             │
│ Smart Switching         │ ✅ Based on progress │ ❌ Naive heuristic        │
└─────────────────────────┴──────────────────────┴───────────────────────────┘

Implementation Details:
    1. Generate ALL subgoals at episode start (same as Full System)
    2. Execute subgoals sequentially WITHOUT controller management
    3. Use naive heuristic for switching: advance if reward > 0.5
    4. No timeout mechanism - can get stuck indefinitely on one subgoal
    5. No progress tracking - no detection of stuck states

Author: Claude (Anthropic)
Date: 2025-12-30
Version: 1.0
"""

import sys
import os
from pathlib import Path
import yaml
import json
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import random
import time
from collections import defaultdict

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import all necessary components
from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner
from models.embedding_rl_policy import EmbeddingBasedRLPolicy
from models.semantic_mapper import SemanticMapper
from models.action_formatter import RealWebShopActionFormatter


class NoSubgoalControllerExperiment:
    """
    Ablation Experiment: Evaluate system performance WITHOUT Subgoal Controller

    This experiment removes the Subgoal Controller component to measure its
    contribution to overall system performance. The controller normally manages:
    - Subgoal progression logic
    - Timeout detection (15 steps per subgoal)
    - Stuck state detection
    - Smart subgoal switching

    Without it, the system uses simple heuristics for subgoal advancement.
    """

    def __init__(self, config_path: str, seed: int = 42):
        """
        Initialize experiment with all components EXCEPT Subgoal Controller

        Args:
            config_path: Path to configuration YAML file
            seed: Random seed for reproducibility
        """
        # Set random seed for reproducibility
        self.seed = seed
        random.seed(seed)
        np.random.seed(seed)
        try:
            import torch
            torch.manual_seed(seed)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(seed)
        except ImportError:
            pass  # PyTorch not available, skip

        # Load configuration
        self.config_path = config_path
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        # Initialize environment
        print("\n[1/5] Initializing WebShop environment...")
        self.env = WebShopWrapper(self.config)
        print("  ✓ Environment ready")

        # Initialize LLM Planner (for high-level subgoal generation)
        print("[2/5] Initializing LLM Planner...")
        self.llm_planner = LLMPlanner(self.config)
        print(f"  ✓ LLM Planner ready (model: {self.llm_planner.model_name})")

        # Initialize RL Executor (for low-level action execution)
        print("[3/5] Initializing RL Executor...")
        self.rl_executor = EmbeddingBasedRLPolicy(self.config)
        print("  ✓ RL Executor ready (algorithm: PPO)")

        # Initialize Semantic Mapper (fallback for RL)
        print("[4/5] Initializing Semantic Mapper...")
        self.semantic_mapper = SemanticMapper(self.config)
        print("  ✓ Semantic Mapper ready")

        # Initialize Action Formatter
        print("[5/5] Initializing Action Formatter...")
        self.action_formatter = RealWebShopActionFormatter(self.env)
        print("  ✓ Action Formatter ready")

        # NOTE: Subgoal Controller is NOT initialized (this is the ablation)
        print("\n⚠️  Subgoal Controller: DISABLED (ablation)")

        # Results storage
        self.results = []
        self.episode_logs = defaultdict(list)

        # Configuration parameters
        self.rl_confidence_threshold = self.config.get('rl_confidence_threshold', 0.6)
        self.max_steps = self.config['environment'].get('max_steps', 100)

        # Print experiment header
        self._print_experiment_header()

    def _print_experiment_header(self):
        """Print detailed experiment information"""
        print("\n" + "="*80)
        print("  EXPERIMENT #25: ABLATION STUDY - WITHOUT SUBGOAL CONTROLLER")
        print("="*80)
        print(f"  Configuration:")
        print(f"    • Random Seed: {self.seed}")
        print(f"    • Max Steps: {self.max_steps}")
        print(f"    • RL Confidence Threshold: {self.rl_confidence_threshold}")
        print(f"    • Episodes: 100")
        print(f"\n  Components:")
        print(f"    ✅ LLM Planning")
        print(f"    ❌ Subgoal Controller (ABLATION)")
        print(f"    ✅ Semantic Mapping")
        print(f"    ✅ RL Policy (PPO)")
        print(f"    ✅ Few-shot Learning")
        print(f"\n  Expected Result:")
        print(f"    • Success Rate: 60-70%")
        print(f"    • Full System Baseline: 88%")
        print(f"    • Expected Drop: -20 to -28 percentage points")
        print("="*80 + "\n")

    def run_experiment(self, num_episodes: int = 100):
        """
        Run complete ablation experiment

        Args:
            num_episodes: Number of episodes to run (default: 100)
        """
        print(f"{'='*80}")
        print(f"Starting Experiment - {num_episodes} Episodes")
        print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*80}\n")

        experiment_start_time = time.time()

        for episode in range(1, num_episodes + 1):
            episode_start_time = time.time()

            print(f"\n{'─'*80}")
            print(f"EPISODE {episode}/{num_episodes}")
            print(f"{'─'*80}")

            # Run single episode
            episode_result = self._run_single_episode(episode)

            # Record result
            self.results.append(episode_result)

            # Calculate episode duration
            episode_duration = time.time() - episode_start_time

            # Print episode summary
            self._print_episode_summary(episode_result, episode_duration)

            # Print progress statistics every 10 episodes
            if episode % 10 == 0:
                self._print_progress_statistics(episode)

            # Save checkpoint every 25 episodes
            if episode % 25 == 0:
                self._save_checkpoint(episode)

        # Calculate total experiment duration
        experiment_duration = time.time() - experiment_start_time

        # Print final summary
        self._print_final_summary(experiment_duration)

        # Save final results
        self._save_final_results()

        print(f"\n{'='*80}")
        print(f"Experiment Complete!")
        print(f"Total Time: {experiment_duration/3600:.2f} hours")
        print(f"{'='*80}\n")

    def _run_single_episode(self, episode_num: int) -> Dict[str, Any]:
        """
        Execute a single episode WITHOUT Subgoal Controller

        Args:
            episode_num: Episode number

        Returns:
            Dictionary containing episode results
        """
        # ═══════════════════════════════════════════════════════════════
        # STEP 1: Reset Environment
        # ═══════════════════════════════════════════════════════════════
        obs, info = self.env.reset()
        instruction = info.get('instruction', 'Find and purchase a product')

        print(f"\nTask: {instruction[:120]}...")
        if len(instruction) > 120:
            print(f"      {instruction[120:240]}...")

        # ═══════════════════════════════════════════════════════════════
        # STEP 2: Generate ALL Subgoals (same as Full System)
        # ═══════════════════════════════════════════════════════════════
        print(f"\n[LLM Planning] Generating subgoals...")
        subgoals = self.llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=str(obs)[:500],  # Limit state length
            available_actions=self.env.get_available_actions(),
            context=""
        )

        print(f"  ✓ Generated {len(subgoals)} subgoals:")
        for i, sg in enumerate(subgoals[:5], 1):  # Show first 5
            print(f"    {i}. {sg.get('subgoal', '')[:70]}...")
        if len(subgoals) > 5:
            print(f"    ... and {len(subgoals) - 5} more")

        # ═══════════════════════════════════════════════════════════════
        # STEP 3: Execute WITHOUT Controller (Key Difference!)
        # ═══════════════════════════════════════════════════════════════
        print(f"\n[Execution] Starting episode (NO controller management)...")

        trajectory = []
        total_reward = 0.0
        done = False
        truncated = False

        # Simple sequential tracking (no smart controller)
        current_subgoal_idx = 0
        steps_on_current_subgoal = 0

        while not (done or truncated) and len(trajectory) < self.max_steps:
            # ───────────────────────────────────────────────────────────
            # Get Current Subgoal (Simple Sequential Logic)
            # ───────────────────────────────────────────────────────────
            if current_subgoal_idx < len(subgoals):
                current_subgoal = subgoals[current_subgoal_idx]
            else:
                # All subgoals exhausted, reuse last one
                current_subgoal = subgoals[-1] if subgoals else {
                    'subgoal': 'Complete the task',
                    'action_type': 'click',
                    'reasoning': 'Fallback subgoal'
                }

            # ───────────────────────────────────────────────────────────
            # RL Policy Prediction
            # ───────────────────────────────────────────────────────────
            rl_action, rl_confidence = self.rl_executor.predict_action(
                state=str(obs),
                subgoal=current_subgoal,
                fallback_action=None
            )

            # ───────────────────────────────────────────────────────────
            # Fallback to Semantic Mapping if RL confidence low
            # ───────────────────────────────────────────────────────────
            if rl_confidence < self.rl_confidence_threshold:
                available_actions = self.env.get_available_actions()
                mapped_action, map_confidence = self.semantic_mapper.map_subgoal_to_action(
                    subgoal=current_subgoal,
                    current_page='search_results',  # Simplified page tracking
                    available_actions=available_actions
                )
                action = mapped_action
                used_rl = False
                confidence = map_confidence
            else:
                action = rl_action
                used_rl = True
                confidence = rl_confidence

            # ───────────────────────────────────────────────────────────
            # Format Action for WebShop
            # ───────────────────────────────────────────────────────────
            formatted_action = self.action_formatter.format_action(
                abstract_action=action,
                subgoal=current_subgoal,
                current_obs=str(obs),
                context={'available_actions': self.env.get_available_actions()}
            )

            # ───────────────────────────────────────────────────────────
            # Execute Action in Environment
            # ───────────────────────────────────────────────────────────
            try:
                obs, reward, done, truncated, info = self.env.step(formatted_action)
                total_reward += reward
            except Exception as e:
                print(f"  ⚠️  Error executing action: {e}")
                # Continue with zero reward
                reward = 0.0
                done = True

            # ───────────────────────────────────────────────────────────
            # Record Step Information
            # ───────────────────────────────────────────────────────────
            step_info = {
                'step': len(trajectory),
                'subgoal_idx': current_subgoal_idx,
                'subgoal': current_subgoal.get('subgoal', '')[:100],
                'action': formatted_action[:100],
                'reward': float(reward),
                'used_rl': used_rl,
                'rl_confidence': float(confidence),
                'cumulative_reward': float(total_reward)
            }
            trajectory.append(step_info)

            # ───────────────────────────────────────────────────────────
            # CRITICAL: Subgoal Advancement Logic (Without Controller!)
            # ───────────────────────────────────────────────────────────
            steps_on_current_subgoal += 1

            # Naive heuristic for advancing: if got positive reward, move to next
            # This is MUCH simpler than controller's smart logic!
            if reward > 0.5:
                if current_subgoal_idx < len(subgoals) - 1:
                    print(f"  → Advanced to subgoal {current_subgoal_idx + 2} (reward={reward:.2f})")
                    current_subgoal_idx += 1
                    steps_on_current_subgoal = 0

            # ⚠️ NO TIMEOUT MECHANISM (key difference from Full System!)
            # Full System would switch after 15 steps if stuck
            # This experiment allows getting stuck indefinitely

            # Periodic logging
            if len(trajectory) % 20 == 0:
                print(f"  Step {len(trajectory)}: Subgoal {current_subgoal_idx+1}/{len(subgoals)}, "
                      f"Reward: {total_reward:.2f}, RL: {confidence:.2f}")

        # ═══════════════════════════════════════════════════════════════
        # STEP 4: Learn from Trajectory (if successful)
        # ═══════════════════════════════════════════════════════════════
        if total_reward >= 1.0:
            print(f"\n[RL Learning] Success! Learning from trajectory...")
            self.rl_executor.learn_from_trajectory(
                trajectory=trajectory,
                episode_reward=total_reward
            )
            print(f"  ✓ Policy updated")

        # ═══════════════════════════════════════════════════════════════
        # STEP 5: Calculate Episode Statistics
        # ═══════════════════════════════════════════════════════════════
        success = total_reward >= 1.0
        rl_usage = sum(1 for t in trajectory if t['used_rl']) / len(trajectory) * 100 if trajectory else 0.0

        episode_result = {
            'episode': episode_num,
            'instruction': instruction,
            'success': success,
            'reward': float(total_reward),
            'steps': len(trajectory),
            'rl_usage': float(rl_usage),
            'num_subgoals_generated': len(subgoals),
            'final_subgoal_idx': current_subgoal_idx,
            'done': done,
            'truncated': truncated,
            'trajectory_sample': trajectory[:10]  # Save first 10 steps for analysis
        }

        return episode_result

    def _print_episode_summary(self, result: Dict[str, Any], duration: float):
        """Print summary of completed episode"""
        status_icon = "✓" if result['success'] else "✗"
        status_text = "SUCCESS" if result['success'] else "FAIL"

        print(f"\n{status_icon} {status_text}")
        print(f"  Reward: {result['reward']:.3f}")
        print(f"  Steps: {result['steps']}")
        print(f"  RL Usage: {result['rl_usage']:.1f}%")
        print(f"  Subgoals: {result['final_subgoal_idx']+1}/{result['num_subgoals_generated']}")
        print(f"  Duration: {duration:.1f}s")

    def _print_progress_statistics(self, current_episode: int):
        """Print rolling statistics for recent episodes"""
        recent_results = self.results[-10:]

        success_count = sum(1 for r in recent_results if r['success'])
        avg_reward = np.mean([r['reward'] for r in recent_results])
        avg_steps = np.mean([r['steps'] for r in recent_results])
        avg_rl_usage = np.mean([r['rl_usage'] for r in recent_results])

        print(f"\n{'─'*80}")
        print(f"PROGRESS STATISTICS (Episodes {current_episode-9} to {current_episode})")
        print(f"{'─'*80}")
        print(f"  Success Rate: {success_count}/10 = {success_count*10}%")
        print(f"  Avg Reward: {avg_reward:.3f}")
        print(f"  Avg Steps: {avg_steps:.1f}")
        print(f"  Avg RL Usage: {avg_rl_usage:.1f}%")
        print(f"{'─'*80}\n")

    def _save_checkpoint(self, current_episode: int):
        """Save intermediate checkpoint"""
        checkpoint_file = f'experiments/results/exp25_checkpoint_ep{current_episode}.json'

        checkpoint_data = {
            'experiment': 'exp25_no_subgoal_controller',
            'checkpoint_episode': current_episode,
            'timestamp': datetime.now().isoformat(),
            'results_so_far': self.results
        }

        os.makedirs('experiments/results', exist_ok=True)
        with open(checkpoint_file, 'w', encoding='utf-8') as f:
            json.dump(checkpoint_data, f, indent=2, ensure_ascii=False)

        print(f"  [Checkpoint] Saved to {checkpoint_file}")

    def _print_final_summary(self, experiment_duration: float):
        """Print comprehensive final summary"""
        total_episodes = len(self.results)
        success_count = sum(1 for r in self.results if r['success'])
        success_rate = success_count / total_episodes * 100

        # Calculate detailed statistics
        avg_reward = np.mean([r['reward'] for r in self.results])
        std_reward = np.std([r['reward'] for r in self.results])
        avg_steps = np.mean([r['steps'] for r in self.results])
        std_steps = np.std([r['steps'] for r in self.results])
        avg_rl_usage = np.mean([r['rl_usage'] for r in self.results])

        # Success vs Failure breakdown
        success_results = [r for r in self.results if r['success']]
        fail_results = [r for r in self.results if not r['success']]

        print("\n" + "="*80)
        print("  EXPERIMENT #25 FINAL RESULTS")
        print("="*80)
        print(f"\nOverall Performance:")
        print(f"  Total Episodes: {total_episodes}")
        print(f"  Successes: {success_count}")
        print(f"  Failures: {len(fail_results)}")
        print(f"  Success Rate: {success_rate:.1f}%")
        print(f"\nReward Statistics:")
        print(f"  Mean ± Std: {avg_reward:.3f} ± {std_reward:.3f}")
        print(f"  Range: [{min(r['reward'] for r in self.results):.3f}, "
              f"{max(r['reward'] for r in self.results):.3f}]")
        print(f"\nEfficiency Statistics:")
        print(f"  Avg Steps: {avg_steps:.1f} ± {std_steps:.1f}")
        print(f"  Avg RL Usage: {avg_rl_usage:.1f}%")
        print(f"\nExperiment Duration:")
        print(f"  Total Time: {experiment_duration:.1f}s ({experiment_duration/3600:.2f} hours)")
        print(f"  Avg Time per Episode: {experiment_duration/total_episodes:.1f}s")

        print(f"\n{'─'*80}")
        print(f"COMPARISON TO FULL SYSTEM (Exp#15)")
        print(f"{'─'*80}")
        print(f"  Full System (Exp#15):         88.0% success")
        print(f"  w/o Controller (This Exp):    {success_rate:.1f}% success")
        print(f"  {'─'*80}")
        print(f"  Subgoal Controller Contribution: {88.0 - success_rate:+.1f} percentage points")
        print(f"{'─'*80}")

        # Interpretation
        print(f"\nInterpretation:")
        drop = 88.0 - success_rate
        if drop > 25:
            interpretation = "⭐⭐⭐ CRITICAL - Controller is essential"
        elif drop > 15:
            interpretation = "⭐⭐ IMPORTANT - Controller significantly helps"
        elif drop > 5:
            interpretation = "⭐ HELPFUL - Controller provides moderate benefit"
        else:
            interpretation = "MINIMAL - Controller not critical"

        print(f"  {interpretation}")
        print(f"  Expected drop: 20-28 pp")
        print(f"  Actual drop: {drop:.1f} pp")

        print("="*80 + "\n")

    def _save_final_results(self):
        """Save complete experiment results to JSON"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'experiments/results/exp25_no_subgoal_controller_{timestamp}.json'

        # Calculate summary statistics
        total_episodes = len(self.results)
        success_count = sum(1 for r in self.results if r['success'])
        success_rate = success_count / total_episodes

        output = {
            'experiment': 'exp25_no_subgoal_controller',
            'description': 'Ablation study: Remove Subgoal Controller component',
            'configuration': {
                'llm_planning': True,
                'subgoal_controller': False,  # ← The ablation
                'semantic_mapping': True,
                'rl_policy': 'PPO',
                'few_shot': True,
                'random_seed': self.seed,
                'max_steps': self.max_steps,
                'rl_confidence_threshold': self.rl_confidence_threshold
            },
            'timestamp': timestamp,
            'total_episodes': total_episodes,
            'success_count': success_count,
            'success_rate': float(success_rate),
            'avg_reward': float(np.mean([r['reward'] for r in self.results])),
            'std_reward': float(np.std([r['reward'] for r in self.results])),
            'avg_steps': float(np.mean([r['steps'] for r in self.results])),
            'std_steps': float(np.std([r['steps'] for r in self.results])),
            'avg_rl_usage': float(np.mean([r['rl_usage'] for r in self.results])),
            'comparison_to_full_system': {
                'full_system_success_rate': 88.0,
                'this_config_success_rate': float(success_rate * 100),
                'controller_contribution': float(88.0 - success_rate * 100),
                'expected_contribution': 23.0  # Expected: ~65% (midpoint of 60-70%)
            },
            'episodes': self.results
        }

        os.makedirs('experiments/results', exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        print(f"✓ Final results saved to: {filename}")
        print(f"  File size: {os.path.getsize(filename) / 1024:.1f} KB")


def main():
    """Main entry point for Experiment #25"""
    import argparse

    parser = argparse.ArgumentParser(
        description='Experiment #25: Ablation Study - Without Subgoal Controller'
    )
    parser.add_argument(
        '--config',
        type=str,
        default='config/config.yaml',
        help='Path to configuration file'
    )
    parser.add_argument(
        '--episodes',
        type=int,
        default=100,
        help='Number of episodes to run'
    )
    parser.add_argument(
        '--seed',
        type=int,
        default=42,
        help='Random seed for reproducibility'
    )

    args = parser.parse_args()

    print("\n" + "="*80)
    print("  Initializing Experiment #25")
    print("="*80)
    print(f"  Config: {args.config}")
    print(f"  Episodes: {args.episodes}")
    print(f"  Seed: {args.seed}")
    print("="*80 + "\n")

    # Create experiment instance
    experiment = NoSubgoalControllerExperiment(
        config_path=args.config,
        seed=args.seed
    )

    # Run experiment
    try:
        experiment.run_experiment(num_episodes=args.episodes)
        print("\n✓ Experiment #25 completed successfully!")
        print("\nNext steps:")
        print("  1. Review results in experiments/results/exp25_*.json")
        print("  2. Run statistical analysis to compare with Full System")
        print("  3. Update ablation table in paper")

    except KeyboardInterrupt:
        print("\n\n⚠️  Experiment interrupted by user")
        print("  Partial results have been saved in checkpoints")
        sys.exit(1)

    except Exception as e:
        print(f"\n\n❌ Experiment failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

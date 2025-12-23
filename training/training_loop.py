"""
Hierarchical Training Loop
Integrates RL+LLM complete training pipeline
"""

import sys
from pathlib import Path
import yaml
import logging
from typing import Dict, Any, List, Tuple, Optional
import numpy as np
from collections import deque
import time

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from models.llm_planner import LLMPlanner
from models.subgoal_generator import (
    SubgoalGenerator,
    SubgoalMapper,
    SubgoalVerifier,
    HierarchicalRewardShaper
)
from models.rl_executor import RLExecutor
from env.webshop_simple import WebShopSimpleEnv

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class HierarchicalTrainer:
    """
    Hierarchical Trainer
    Combines LLM high-level planner with RL low-level executor for complete training
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config

        # Initialize environment
        env_config = config['environment'].get('webshop', {})
        env_config['max_steps'] = config['environment'].get('max_steps', 100)
        self.env = WebShopSimpleEnv(env_config)
        logger.info("Environment initialized")

        # Initialize LLM planner
        llm_config = config['llm']
        self.llm_planner = LLMPlanner(llm_config)
        logger.info("LLM Planner initialized")

        # Initialize subgoal modules
        self.subgoal_generator = SubgoalGenerator()
        self.subgoal_mapper = SubgoalMapper()
        self.subgoal_verifier = SubgoalVerifier()

        # Initialize reward shaper
        hierarchical_config = config.get('hierarchical', {})
        self.reward_shaper = HierarchicalRewardShaper(hierarchical_config)

        # Initialize RL executor
        rl_config = config['rl']
        rl_config['state_dim'] = 256
        rl_config['action_dim'] = 100
        self.rl_executor = RLExecutor(rl_config)
        logger.info("RL Executor initialized")

        # Training parameters
        training_config = config['training']
        self.total_timesteps = training_config.get('total_timesteps', 1000000)
        self.eval_freq = training_config.get('eval_freq', 10000)
        self.save_freq = training_config.get('save_freq', 50000)
        self.log_interval = training_config.get('log_interval', 100)
        self.n_eval_episodes = training_config.get('n_eval_episodes', 10)

        # Statistics
        self.episode_rewards = deque(maxlen=100)
        self.episode_lengths = deque(maxlen=100)
        self.episode_success_rate = deque(maxlen=100)
        self.timestep = 0
        self.episode = 0

        # Paths
        paths_config = config.get('paths', {})
        self.model_save_dir = Path(paths_config.get('model_save_dir', './experiments/models'))
        self.log_dir = Path(paths_config.get('log_dir', './experiments/logs'))

        # Create directories
        self.model_save_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def run_episode(
        self,
        use_llm: bool = True,
        collect_experience: bool = True,
        render: bool = False
    ) -> Dict[str, Any]:
        """
        Run a single episode

        Args:
            use_llm: Whether to use LLM for subgoal generation
            collect_experience: Whether to collect experience for training
            render: Whether to render environment

        Returns:
            Episode statistics
        """
        # Reset environment
        obs, info = self.env.reset()
        instruction = info['instruction']
        available_actions = info['available_actions']

        episode_reward = 0.0
        episode_length = 0
        success = False
        subgoals_completed = 0
        total_subgoals = 0

        if render:
            self.env.render()

        # Generate subgoals
        if use_llm:
            try:
                # Use LLM to generate subgoals
                llm_output = self.llm_planner.generate_subgoals(
                    task_instruction=instruction,
                    current_state=obs,
                    available_actions=available_actions
                )
                subgoals = self.subgoal_generator.parse_llm_output(llm_output)
                logger.info(f"LLM generated {len(subgoals)} subgoals")
            except Exception as e:
                logger.error(f"LLM generation failed: {e}, using fallback")
                llm_output = self.llm_planner._generate_mock_subgoals(instruction)
                subgoals = self.subgoal_generator.parse_llm_output(llm_output)
        else:
            # Use mock subgoals
            llm_output = self.llm_planner._generate_mock_subgoals(instruction)
            subgoals = self.subgoal_generator.parse_llm_output(llm_output)

        total_subgoals = len(subgoals)

        # Execute each subgoal
        for subgoal_idx, subgoal in enumerate(subgoals):
            logger.info(f"Executing subgoal {subgoal_idx + 1}/{total_subgoals}: {subgoal}")

            # Get current environment state
            env_state = {
                'current_page': info.get('current_page', 'home'),
                'num_search_results': info.get('num_search_results', 0),
                'cart_size': info.get('cart_size', 0)
            }

            # Validate subgoal feasibility
            is_valid, reason = self.subgoal_generator.validate_subgoal(subgoal, env_state)
            if not is_valid:
                logger.warning(f"Subgoal invalid: {reason}, skipping")
                continue

            # Map subgoal to actions
            actions = self.subgoal_mapper.map_to_actions(subgoal, env_state)

            # Execute actions
            subgoal_trajectory = []
            subgoal_reward = 0.0

            for action in actions:
                # Execute action
                next_obs, reward, terminated, truncated, info = self.env.step(action)

                # Shape reward
                shaped_reward, reward_info = self.reward_shaper.shape_reward(
                    env_reward=reward,
                    subgoal=subgoal,
                    trajectory=subgoal_trajectory,
                    final_state=info
                )

                # Record trajectory
                subgoal_trajectory.append((obs, action, shaped_reward, terminated, truncated, info))

                # Collect experience for RL training
                if collect_experience:
                    state_encoded = self.rl_executor.encode_state(obs).cpu().numpy()
                    next_state_encoded = self.rl_executor.encode_state(next_obs).cpu().numpy()

                    # Get action log_prob and value
                    _, log_prob, value = self.rl_executor.select_action(obs)

                    self.rl_executor.buffer.push(
                        state=state_encoded,
                        action=action,
                        reward=shaped_reward,
                        next_state=next_state_encoded,
                        done=terminated or truncated,
                        log_prob=log_prob,
                        value=value
                    )

                episode_reward += reward
                subgoal_reward += reward
                episode_length += 1
                self.timestep += 1

                obs = next_obs

                if render:
                    self.env.render()

                if terminated or truncated:
                    success = terminated and reward > 0
                    break

            # Verify subgoal completion
            env_state_final = {
                'current_page': info.get('current_page', 'home'),
                'num_search_results': info.get('num_search_results', 0),
                'cart_size': info.get('cart_size', 0)
            }

            is_completed, completion_reason, confidence = self.subgoal_verifier.is_completed(
                subgoal, subgoal_trajectory, env_state_final
            )

            if is_completed:
                subgoals_completed += 1
                logger.info(f"Subgoal completed: {completion_reason}")
            else:
                logger.info(f"Subgoal failed: {completion_reason}")

            # If episode ended, break from executing remaining subgoals
            if terminated or truncated:
                break

        # Episode statistics
        stats = {
            'episode_reward': episode_reward,
            'episode_length': episode_length,
            'success': success,
            'total_subgoals': total_subgoals,
            'subgoals_completed': subgoals_completed,
            'subgoal_completion_rate': subgoals_completed / max(total_subgoals, 1),
            'timestep': self.timestep
        }

        return stats

    def train(self):
        """Training loop"""
        logger.info("=" * 60)
        logger.info("Starting Hierarchical RL Training")
        logger.info("=" * 60)
        logger.info(f"Total timesteps: {self.total_timesteps}")
        logger.info(f"Eval frequency: {self.eval_freq}")
        logger.info(f"Save frequency: {self.save_freq}")

        start_time = time.time()

        while self.timestep < self.total_timesteps:
            # Run one episode
            stats = self.run_episode(
                use_llm=True,
                collect_experience=True,
                render=False
            )

            self.episode += 1

            # Record statistics
            self.episode_rewards.append(stats['episode_reward'])
            self.episode_lengths.append(stats['episode_length'])
            self.episode_success_rate.append(float(stats['success']))

            # Update RL policy
            if len(self.rl_executor.buffer) >= self.rl_executor.batch_size:
                update_stats = self.rl_executor.update()

                if update_stats:
                    logger.info(f"RL Update - Policy Loss: {update_stats['policy_loss']:.4f}, "
                                f"Value Loss: {update_stats['value_loss']:.4f}, "
                                f"Entropy: {update_stats['entropy']:.4f}")

            # Logging
            if self.episode % self.log_interval == 0:
                avg_reward = np.mean(self.episode_rewards)
                avg_length = np.mean(self.episode_lengths)
                success_rate = np.mean(self.episode_success_rate)
                elapsed_time = time.time() - start_time

                logger.info(f"\n{'=' * 60}")
                logger.info(f"Episode: {self.episode}, Timestep: {self.timestep}")
                logger.info(f"Avg Reward (100 eps): {avg_reward:.2f}")
                logger.info(f"Avg Length (100 eps): {avg_length:.1f}")
                logger.info(f"Success Rate (100 eps): {success_rate:.2%}")
                logger.info(f"Subgoal Completion Rate: {stats['subgoal_completion_rate']:.2%}")
                logger.info(f"Time Elapsed: {elapsed_time:.1f}s")
                logger.info(f"{'=' * 60}\n")

            # Evaluation
            if self.timestep % self.eval_freq == 0 and self.timestep > 0:
                logger.info("\n" + "=" * 60)
                logger.info("Running Evaluation...")
                logger.info("=" * 60)
                eval_stats = self.evaluate(n_episodes=self.n_eval_episodes)

                logger.info(f"Eval Results:")
                logger.info(f"  Avg Reward: {eval_stats['avg_reward']:.2f}")
                logger.info(f"  Success Rate: {eval_stats['success_rate']:.2%}")
                logger.info(f"  Avg Length: {eval_stats['avg_length']:.1f}")
                logger.info("=" * 60 + "\n")

            # Save model
            if self.timestep % self.save_freq == 0 and self.timestep > 0:
                save_path = self.model_save_dir / f"checkpoint_{self.timestep}.pt"
                self.rl_executor.save_checkpoint(str(save_path))
                logger.info(f"Model saved at timestep {self.timestep}")

        logger.info("\n" + "=" * 60)
        logger.info("Training Completed!")
        logger.info("=" * 60)

        # Final evaluation
        final_eval_stats = self.evaluate(n_episodes=50)
        logger.info(f"\nFinal Evaluation Results:")
        logger.info(f"  Avg Reward: {final_eval_stats['avg_reward']:.2f}")
        logger.info(f"  Success Rate: {final_eval_stats['success_rate']:.2%}")
        logger.info(f"  Avg Length: {final_eval_stats['avg_length']:.1f}")

        # Save final model
        final_save_path = self.model_save_dir / "final_model.pt"
        self.rl_executor.save_checkpoint(str(final_save_path))
        logger.info(f"Final model saved to {final_save_path}")

    def evaluate(self, n_episodes: int = 10) -> Dict[str, float]:
        """
        Evaluate current policy

        Args:
            n_episodes: Number of evaluation episodes

        Returns:
            Evaluation statistics
        """
        eval_rewards = []
        eval_successes = []
        eval_lengths = []

        for i in range(n_episodes):
            stats = self.run_episode(
                use_llm=True,
                collect_experience=False,  # Don't collect experience during eval
                render=False
            )

            eval_rewards.append(stats['episode_reward'])
            eval_successes.append(float(stats['success']))
            eval_lengths.append(stats['episode_length'])

        eval_stats = {
            'avg_reward': np.mean(eval_rewards),
            'success_rate': np.mean(eval_successes),
            'avg_length': np.mean(eval_lengths)
        }

        return eval_stats

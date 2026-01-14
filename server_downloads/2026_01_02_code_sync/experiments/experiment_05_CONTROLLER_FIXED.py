"""
实验#5：RL执行器训练 (WITH SUBGOAL CONTROLLER FIX)

**CRITICAL BUG FIX**: Integrates SubgoalExecutionController to prevent action loops

研究目标（对齐README.md核心研究点）：
1. 训练PPO-based低层执行器（TODO 3.1）
2. 验证RL执行器能否学习有效的动作策略
3. 对比Rule-based执行 vs RL-based执行
4. 测试hierarchical RL框架的可行性

实验设计：
- 环境：WebShop（真实产品数据）
- 阶段1：预训练（简单任务，200 episodes）
- 阶段2：主训练（混合难度，500 episodes）
- 方法：LLM规划（Few-shot优化）+ RL执行器（PPO）

训练策略：
- Curriculum Learning：从简单任务开始
- Experience Replay：使用经验回放缓冲区
- Reward Shaping：基于子目标完成度的奖励
- Periodic Evaluation：每50 episodes评估一次

评估指标：
- 任务成功率（目标: 50-60%，超越40%的rule-based baseline）
- 平均Episode Reward
- 学习曲线（训练过程中的性能提升）
- 动作效率（完成任务所需步数）
"""

import sys
from pathlib import Path
import json
import yaml
import time
from datetime import datetime
from typing import Dict, List, Any, Tuple
import random
import numpy as np
import matplotlib.pyplot as plt

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from models.llm_planner import LLMPlanner
from models.rl_executor import RLExecutor
from models.subgoal_controller import SubgoalExecutionController  # NEW: Import controller
from env.webshop_simple import WebShopSimpleEnv


class Experiment05Runner:
    """实验#5执行器：RL执行器训练 (WITH ACTION LOOP FIX)"""

    def __init__(self, config_path: str, output_dir: str):
        """
        初始化实验

        Args:
            config_path: 配置文件路径
            output_dir: 输出目录
        """
        self.config_path = config_path
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 加载配置
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        # 初始化组件
        self.llm_planner = LLMPlanner(self.config['llm'])

        # Initialize RL executor with WebShop-specific configuration
        rl_config = self.config.get('rl_executor', {})
        # WebShop has a discrete action space - need to determine action_dim
        rl_config['action_dim'] = self._determine_action_space_size()
        self.rl_executor = RLExecutor(rl_config)

        self.env = WebShopSimpleEnv(self.config['environment'])

        # NEW: Initialize SubgoalExecutionController to prevent action loops
        self.subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)

        # 实验记录
        self.experiment_id = f"exp05_controller_fixed_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.results = {
            'experiment_id': self.experiment_id,
            'config': self.config,
            'start_time': datetime.now().isoformat(),
            'training_episodes': [],
            'evaluation_episodes': [],
            'controller_enabled': True  # Mark that controller is used
        }

        # Training statistics
        self.episode_rewards = []
        self.episode_successes = []
        self.training_losses = []

        print(f"\n{'='*60}")
        print(f"实验#5：RL执行器训练 (WITH CONTROLLER FIX)")
        print(f"{'='*60}")
        print(f"实验ID: {self.experiment_id}")
        print(f"输出目录: {self.output_dir}")
        print(f"LLM Provider: {self.config['llm']['provider']}")
        print(f"LLM Model: {self.config['llm'][self.config['llm']['provider']]['model']}")
        print(f"RL Algorithm: PPO")
        print(f"Action Space Size: {rl_config['action_dim']}")
        print(f"✓ SubgoalExecutionController ENABLED (Action Loop Fix)")  # NEW
        print(f"环境: WebShop ({len(self.env.products)} 产品, {len(self.env.instructions)} 指令)")
        print(f"{'='*60}\n")

    def _determine_action_space_size(self) -> int:
        """
        Determine the size of the action space from the environment

        Returns:
            Size of discrete action space
        """
        # WebShop has a discrete action space
        # Based on the semantic mapper, we have:
        # - search (1)
        # - click_item_X (10: 0-9)
        # - click_description, click_features, click_reviews, click_options (4)
        # - click_size_X (4: small, medium, large, xlarge)
        # - click_color_X (5+: red, blue, black, white, green, etc.)
        # - click_price_X (3: low, medium, high)
        # - add_to_cart (1)
        # - buy_now (1)
        # - back, next_page, prev_page (3)

        # For simplicity, we'll use a fixed size based on WebShop's typical action space
        # This should be configurable, but for initial training we'll use 50 actions
        return 50

    def _get_action_name(self, action_idx: int) -> str:
        """
        Get human-readable action name for logging

        Args:
            action_idx: Action index

        Returns:
            Action name string
        """
        if action_idx == 0:
            return 'search'
        elif 1 <= action_idx < 50:
            return f'click_item_{action_idx - 1}'
        elif action_idx == 50:
            return 'add_to_cart'
        elif action_idx == 51:
            return 'checkout'
        elif action_idx == 52:
            return 'back'
        else:
            return f'unknown_action_{action_idx}'

    def run_training_episode(
        self,
        episode_id: int,
        instruction: Dict[str, Any],
        collect_experience: bool = True
    ) -> Dict[str, Any]:
        """
        运行单个训练episode (WITH CONTROLLER FIX)

        Args:
            episode_id: Episode编号
            instruction: 任务指令
            collect_experience: 是否收集经验用于训练

        Returns:
            Episode结果数据
        """
        print(f"\n{'─'*60}")
        print(f"Training Episode {episode_id + 1}")
        print(f"{'─'*60}")
        print(f"任务: {instruction.get('instruction_text', instruction.get('instruction', 'N/A'))}")

        # 重置环境
        observation, info = self.env.reset(options={'instruction': instruction})
        task_instruction = info['instruction']

        episode_data = {
            'episode_id': episode_id,
            'task_instruction': task_instruction,
            'start_time': datetime.now().isoformat(),
            'steps': [],
            'total_reward': 0.0,
            'success': False,
            'total_steps': 0,
            'controller_stats': {}  # NEW: Track controller statistics
        }

        # Step 1: LLM生成高层子目标
        print("\n[1] LLM生成子目标...")
        start_time = time.time()

        llm_subgoals = self.llm_planner.generate_subgoals(
            task_instruction=task_instruction,
            current_state=observation,
            available_actions=info['available_actions']
        )

        llm_time = time.time() - start_time
        episode_data['llm_subgoals'] = llm_subgoals
        episode_data['llm_generation_time'] = llm_time

        print(f"  子目标数量: {len(llm_subgoals)}")
        for i, subgoal in enumerate(llm_subgoals):
            print(f"    {i+1}. {subgoal.get('subgoal', 'N/A')}")

        # NEW: Initialize controller with LLM-generated subgoals
        self.subgoal_controller.reset(llm_subgoals)
        print(f"\n✓ SubgoalExecutionController初始化完成")
        print(f"  - 子目标数量: {len(llm_subgoals)}")
        print(f"  - 每子目标最大步数: {self.subgoal_controller.max_steps_per_subgoal}")

        # Step 2: RL执行器执行子目标 (MODIFIED LOGIC WITH CONTROLLER)
        print("\n[2] RL执行器执行子目标 (Controller-managed)...")

        total_reward = 0.0
        done = False
        step_count = 0
        max_steps = 50  # 最大步数限制

        # CHANGED: Use controller to manage subgoal progression instead of fixed loop
        while step_count < max_steps and not done:
            # NEW: Get current subgoal from controller
            current_subgoal = self.subgoal_controller.get_current_subgoal()

            if current_subgoal is None:
                print(f"\n✓ 所有子目标已完成 (step {step_count})")
                break

            subgoal_idx = self.subgoal_controller.get_current_subgoal_index()

            # Print subgoal info on first step of each subgoal
            if self.subgoal_controller.step_count_for_current_subgoal == 0:
                print(f"\n  执行子目标 {subgoal_idx + 1}/{len(llm_subgoals)}: {current_subgoal.get('subgoal', 'N/A')}")

            # Get current observation
            current_obs = self.env._get_observation()

            # RL executor selects action
            action_idx, log_prob, value = self.rl_executor.select_action(
                current_obs,
                deterministic=False  # Use stochastic policy for exploration
            )

            # Clip action to valid range
            action_idx = min(action_idx, 52)  # WebShop has actions 0-52

            # Execute action in environment (use integer action index directly)
            next_obs, reward, terminated, truncated, info = self.env.step(action_idx)

            # Store experience if collecting
            if collect_experience:
                state_encoded = self.rl_executor.encode_state(current_obs).cpu().numpy()
                next_state_encoded = self.rl_executor.encode_state(next_obs).cpu().numpy()

                self.rl_executor.buffer.push(
                    state=state_encoded,
                    action=action_idx,
                    reward=reward,
                    next_state=next_state_encoded,
                    done=terminated or truncated,
                    log_prob=log_prob,
                    value=value
                )

            # NEW: Update controller and check if subgoal advanced
            advanced = self.subgoal_controller.update(next_obs, reward, terminated or truncated, str(action_idx))

            # Update statistics
            total_reward += reward
            step_count += 1

            # Get human-readable action name for logging
            action_name = self._get_action_name(action_idx)

            episode_data['steps'].append({
                'step': step_count,
                'subgoal_idx': subgoal_idx,
                'action': action_idx,
                'action_name': action_name,
                'reward': reward,
                'terminated': terminated,
                'truncated': truncated,
                'advanced': advanced  # NEW: Track if subgoal advanced
            })

            # Print step info with subgoal advancement marker
            advancement_marker = " → 子目标完成" if advanced else ""
            print(f"    Step {step_count}: {action_name} (action {action_idx}) → reward={reward:.2f}{advancement_marker}")

            done = terminated or truncated
            observation = next_obs

            if done:
                break

        # NEW: Get controller statistics
        controller_stats = self.subgoal_controller.get_progress_stats()
        episode_data['controller_stats'] = controller_stats

        episode_data['total_reward'] = total_reward
        episode_data['total_steps'] = step_count
        episode_data['success'] = total_reward > 0.5  # 简单成功标准
        episode_data['end_time'] = datetime.now().isoformat()

        print(f"\nEpisode结果:")
        print(f"  总Reward: {total_reward:.3f}")
        print(f"  总Steps: {step_count}")
        print(f"  成功: {'✓' if episode_data['success'] else '✗'}")
        print(f"  子目标进度: {controller_stats['current_index']}/{controller_stats['total_subgoals']} ({controller_stats['progress_pct']:.1f}%)")
        print(f"  Buffer大小: {len(self.rl_executor.buffer)}")

        return episode_data

    def train_rl_executor(self, num_episodes: int, update_frequency: int = 10):
        """
        训练RL执行器

        Args:
            num_episodes: 训练episodes数量
            update_frequency: 更新频率（每N个episodes更新一次）
        """
        print(f"\n{'='*60}")
        print(f"开始训练RL执行器 (WITH CONTROLLER)")
        print(f"训练Episodes: {num_episodes}")
        print(f"更新频率: 每{update_frequency}个episodes")
        print(f"{'='*60}\n")

        all_instructions = self.env.instructions

        for episode_id in range(num_episodes):
            # 随机选择一个任务
            instruction = random.choice(all_instructions)

            # 运行训练episode
            episode_data = self.run_training_episode(
                episode_id,
                instruction,
                collect_experience=True
            )

            # 记录统计数据
            self.episode_rewards.append(episode_data['total_reward'])
            self.episode_successes.append(1 if episode_data['success'] else 0)
            self.results['training_episodes'].append(episode_data)

            # 定期更新RL网络
            if (episode_id + 1) % update_frequency == 0 and len(self.rl_executor.buffer) >= self.rl_executor.batch_size:
                print(f"\n[更新RL网络 - Episode {episode_id + 1}]")
                update_stats = self.rl_executor.update()

                if update_stats:
                    self.training_losses.append(update_stats)
                    print(f"  Policy Loss: {update_stats['policy_loss']:.4f}")
                    print(f"  Value Loss: {update_stats['value_loss']:.4f}")
                    print(f"  Entropy: {update_stats['entropy']:.4f}")

                # 保存checkpoint
                checkpoint_path = self.output_dir / f"{self.experiment_id}_checkpoint_ep{episode_id+1}.pth"
                self.rl_executor.save_checkpoint(str(checkpoint_path))
                print(f"  Checkpoint保存: {checkpoint_path.name}")

            # 定期打印训练统计
            if (episode_id + 1) % 10 == 0:
                recent_rewards = self.episode_rewards[-10:]
                recent_successes = self.episode_successes[-10:]
                print(f"\n{'='*60}")
                print(f"训练统计 [Episodes {episode_id - 9} - {episode_id + 1}]:")
                print(f"  平均Reward: {np.mean(recent_rewards):.3f}")
                print(f"  成功率: {np.mean(recent_successes)*100:.1f}%")
                print(f"  Buffer大小: {len(self.rl_executor.buffer)}")
                print(f"{'='*60}\n")

    def evaluate(self, num_eval_episodes: int = 10) -> Dict[str, Any]:
        """
        评估训练后的RL执行器

        Args:
            num_eval_episodes: 评估episodes数量

        Returns:
            评估结果
        """
        print(f"\n{'='*60}")
        print(f"评估RL执行器 (WITH CONTROLLER)")
        print(f"评估Episodes: {num_eval_episodes}")
        print(f"{'='*60}\n")

        eval_rewards = []
        eval_successes = []

        all_instructions = self.env.instructions

        for episode_id in range(num_eval_episodes):
            # 随机选择任务
            instruction = random.choice(all_instructions)

            # 运行评估episode（不收集经验）
            episode_data = self.run_training_episode(
                episode_id,
                instruction,
                collect_experience=False
            )

            eval_rewards.append(episode_data['total_reward'])
            eval_successes.append(1 if episode_data['success'] else 0)
            self.results['evaluation_episodes'].append(episode_data)

        # 计算评估统计
        eval_stats = {
            'num_episodes': num_eval_episodes,
            'avg_reward': np.mean(eval_rewards),
            'std_reward': np.std(eval_rewards),
            'success_rate': np.mean(eval_successes),
            'min_reward': np.min(eval_rewards),
            'max_reward': np.max(eval_rewards)
        }

        print(f"\n{'='*60}")
        print(f"评估结果:")
        print(f"  平均Reward: {eval_stats['avg_reward']:.3f} ± {eval_stats['std_reward']:.3f}")
        print(f"  成功率: {eval_stats['success_rate']*100:.1f}%")
        print(f"  Reward范围: [{eval_stats['min_reward']:.3f}, {eval_stats['max_reward']:.3f}]")
        print(f"{'='*60}\n")

        return eval_stats

    def plot_training_curves(self):
        """绘制训练曲线"""
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))

        # 1. Episode Rewards
        axes[0, 0].plot(self.episode_rewards, alpha=0.3, label='Raw')
        # Moving average
        window = 10
        if len(self.episode_rewards) >= window:
            moving_avg = np.convolve(self.episode_rewards, np.ones(window)/window, mode='valid')
            axes[0, 0].plot(range(window-1, len(self.episode_rewards)), moving_avg,
                           label=f'{window}-Episode MA', linewidth=2)
        axes[0, 0].set_xlabel('Episode')
        axes[0, 0].set_ylabel('Total Reward')
        axes[0, 0].set_title('Training Rewards (WITH CONTROLLER FIX)')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)

        # 2. Success Rate
        window = 10
        if len(self.episode_successes) >= window:
            success_rate = np.convolve(self.episode_successes, np.ones(window)/window, mode='valid')
            axes[0, 1].plot(range(window-1, len(self.episode_successes)), success_rate * 100,
                           linewidth=2, color='green')
        axes[0, 1].set_xlabel('Episode')
        axes[0, 1].set_ylabel('Success Rate (%)')
        axes[0, 1].set_title(f'Success Rate ({window}-Episode MA)')
        axes[0, 1].grid(True, alpha=0.3)
        axes[0, 1].set_ylim(0, 100)

        # 3. Policy Loss
        if self.training_losses:
            policy_losses = [loss['policy_loss'] for loss in self.training_losses]
            axes[1, 0].plot(policy_losses, linewidth=2, color='red')
            axes[1, 0].set_xlabel('Update Step')
            axes[1, 0].set_ylabel('Policy Loss')
            axes[1, 0].set_title('Policy Network Loss')
            axes[1, 0].grid(True, alpha=0.3)

        # 4. Value Loss
        if self.training_losses:
            value_losses = [loss['value_loss'] for loss in self.training_losses]
            axes[1, 1].plot(value_losses, linewidth=2, color='blue')
            axes[1, 1].set_xlabel('Update Step')
            axes[1, 1].set_ylabel('Value Loss')
            axes[1, 1].set_title('Value Network Loss')
            axes[1, 1].grid(True, alpha=0.3)

        plt.tight_layout()
        plot_path = self.output_dir / f"{self.experiment_id}_training_curves.png"
        plt.savefig(plot_path, dpi=150)
        print(f"\n训练曲线已保存: {plot_path}")
        plt.close()

    def save_results(self):
        """保存实验结果"""
        self.results['end_time'] = datetime.now().isoformat()

        # Save JSON results
        results_path = self.output_dir / f"{self.experiment_id}_results.json"
        with open(results_path, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)

        # Save summary
        summary_path = self.output_dir / f"{self.experiment_id}_summary.txt"
        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write(f"\n{'='*60}\n")
            f.write(f"实验#5：RL执行器训练 (WITH CONTROLLER FIX) - 结果摘要\n")
            f.write(f"{'='*60}\n\n")

            f.write(f"实验信息:\n")
            f.write(f"  实验ID: {self.experiment_id}\n")
            f.write(f"  开始时间: {self.results['start_time']}\n")
            f.write(f"  结束时间: {self.results['end_time']}\n")
            f.write(f"  SubgoalExecutionController: ✓ ENABLED\n")
            f.write(f"  LLM Provider: {self.config['llm']['provider']}\n")
            f.write(f"  LLM Model: {self.config['llm'][self.config['llm']['provider']]['model']}\n\n")

            f.write(f"训练结果:\n")
            f.write(f"  总Episodes: {len(self.results['training_episodes'])}\n")
            successful_episodes = sum(1 for ep in self.results['training_episodes'] if ep['success'])
            f.write(f"  成功Episodes: {successful_episodes}\n")
            f.write(f"  训练成功率: {successful_episodes / len(self.results['training_episodes']) * 100:.1f}%\n\n")

            if self.results['evaluation_episodes']:
                eval_successes = sum(1 for ep in self.results['evaluation_episodes'] if ep['success'])
                f.write(f"评估结果:\n")
                f.write(f"  评估Episodes: {len(self.results['evaluation_episodes'])}\n")
                f.write(f"  成功Episodes: {eval_successes}\n")
                f.write(f"  评估成功率: {eval_successes / len(self.results['evaluation_episodes']) * 100:.1f}%\n")
                avg_reward = np.mean([ep['total_reward'] for ep in self.results['evaluation_episodes']])
                f.write(f"  平均Reward: {avg_reward:.3f}\n\n")

            f.write(f"{'='*60}\n")

        print(f"\n结果已保存:")
        print(f"  - {results_path}")
        print(f"  - {summary_path}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description='实验#5：RL执行器训练 (WITH CONTROLLER FIX)')
    parser.add_argument('--config', type=str, required=True, help='配置文件路径')
    parser.add_argument('--output', type=str, required=True, help='输出目录')
    parser.add_argument('--train-episodes', type=int, default=200, help='训练episodes数量')
    parser.add_argument('--eval-episodes', type=int, default=10, help='评估episodes数量')
    parser.add_argument('--update-freq', type=int, default=10, help='RL更新频率')
    parser.add_argument('--seed', type=int, default=42, help='随机种子')

    args = parser.parse_args()

    # 设置随机种子
    random.seed(args.seed)
    np.random.seed(args.seed)

    # 创建实验运行器
    runner = Experiment05Runner(args.config, args.output)

    # 训练RL执行器
    runner.train_rl_executor(
        num_episodes=args.train_episodes,
        update_frequency=args.update_freq
    )

    # 评估训练后的执行器
    eval_stats = runner.evaluate(num_eval_episodes=args.eval_episodes)

    # 绘制训练曲线
    runner.plot_training_curves()

    # 保存结果
    runner.save_results()

    print(f"\n{'='*60}")
    print(f"实验#5完成！(WITH CONTROLLER FIX)")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    main()

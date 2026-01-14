"""
Experiment #22: PPO Baseline Comparison

标准RL baseline对比实验:
- 使用Stable-Baselines3的PPO算法
- 在WebShop环境上训练和评估
- 提供与Full System的对比

论文价值:
- 建立标准RL baseline
- 证明hierarchical LLM+RL优于pure RL
- 回应审稿人质疑: "Why not use standard RL algorithms?"

实验设计:
1. PPO训练: 50K timesteps on WebShop
2. 评估: 100 episodes
3. 对比: PPO baseline vs Full System (Exp#12: 89%)

预期结果:
- PPO Baseline: 20-35% success (基于WebShop论文)
- Full System: 89% success (Exp#12)
- Advantage: 54-69% improvement

Note: 如果PPO性能太差(<10%),可能需要调整网络架构或训练时长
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

# Import Stable-Baselines3 (需要安装)
try:
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv
    from stable_baselines3.common.evaluation import evaluate_policy
    from stable_baselines3.common.callbacks import EvalCallback, CheckpointCallback
    SB3_AVAILABLE = True
except ImportError:
    print("⚠️ Stable-Baselines3 not installed. Installing...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "stable-baselines3[extra]"])
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv
    from stable_baselines3.common.evaluation import evaluate_policy
    from stable_baselines3.common.callbacks import EvalCallback, CheckpointCallback
    SB3_AVAILABLE = True


class PPOBaselineExperiment:
    """PPO Baseline实验"""

    def __init__(self, config_path: str):
        """Initialize experiment"""
        # Load config
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        # Create environment
        self.env = WebShopWrapper(self.config)

        # Vectorize environment (required by SB3)
        self.vec_env = DummyVecEnv([lambda: self.env])

        self.model = None
        self.results = []

        print("\n" + "="*80)
        print("  EXPERIMENT #22: PPO BASELINE")
        print("  Standard RL Algorithm Comparison")
        print("="*80)
        print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Training Steps: 50,000")
        print(f"  Evaluation Episodes: 100")
        print(f"  Expected Success Rate: 20-35%")
        print("="*80 + "\n")

    def train_ppo(self, total_timesteps: int = 50000):
        """
        训练PPO模型

        Args:
            total_timesteps: 总训练步数
        """
        print("\n" + "="*80)
        print("  Training PPO Model")
        print("="*80 + "\n")

        # PPO hyperparameters (tuned for text-based environments)
        self.model = PPO(
            policy="MlpPolicy",
            env=self.vec_env,
            learning_rate=3e-4,
            n_steps=2048,
            batch_size=64,
            n_epochs=10,
            gamma=0.99,
            gae_lambda=0.95,
            clip_range=0.2,
            clip_range_vf=None,
            normalize_advantage=True,
            ent_coef=0.01,  # Encourage exploration
            vf_coef=0.5,
            max_grad_norm=0.5,
            verbose=1,
            tensorboard_log="./ppo_webshop_tensorboard/"
        )

        # Callbacks
        eval_callback = EvalCallback(
            self.vec_env,
            best_model_save_path='./ppo_webshop_best/',
            log_path='./ppo_webshop_logs/',
            eval_freq=5000,
            n_eval_episodes=10,
            deterministic=True,
            render=False
        )

        checkpoint_callback = CheckpointCallback(
            save_freq=10000,
            save_path='./ppo_webshop_checkpoints/',
            name_prefix='ppo_model'
        )

        # Train
        print("Training PPO...")
        self.model.learn(
            total_timesteps=total_timesteps,
            callback=[eval_callback, checkpoint_callback],
            progress_bar=True
        )

        # Save final model
        self.model.save("ppo_webshop_final")
        print("\n✓ Training complete!")
        print("  Model saved: ppo_webshop_final.zip")

    def evaluate_ppo(self, num_episodes: int = 100):
        """
        评估PPO模型

        Args:
            num_episodes: 评估episodes数量
        """
        print("\n" + "="*80)
        print("  Evaluating PPO Model")
        print("="*80 + "\n")

        if self.model is None:
            raise ValueError("Model not trained yet. Run train_ppo() first.")

        for episode in range(1, num_episodes + 1):
            print(f"\n{'='*60}")
            print(f"Episode {episode}/{num_episodes}")
            print(f"{'='*60}")

            # Reset environment
            obs = self.env.reset()
            if isinstance(obs, tuple):
                obs, info = obs
                instruction = info.get('instruction', '')
            else:
                instruction = ''

            print(f"Task: {instruction[:100]}...")

            # Execute trajectory
            trajectory = []
            total_reward = 0
            done = False
            step = 0
            max_steps = self.config['environment'].get('max_steps', 100)

            while not done and step < max_steps:
                # PPO predicts action
                action, _states = self.model.predict(obs, deterministic=True)

                # Execute
                obs, reward, done, info = self.env.step(action)
                total_reward += reward

                # Record
                trajectory.append({
                    'step': step,
                    'action': action,
                    'reward': reward
                })

                # Log
                if step < 5 or step % 20 == 0:
                    print(f"  Step {step}: Action {action} → Reward: {reward:.2f}")

                step += 1

            # Evaluate result
            success = total_reward >= 1.0

            # Store result
            episode_result = {
                'episode': episode,
                'instruction': instruction,
                'success': success,
                'reward': total_reward,
                'steps': len(trajectory),
                'done': done
            }

            self.results.append(episode_result)

            # Print summary
            status = "✓ SUCCESS" if success else "✗ FAIL"
            print(f"\n{status} | Reward: {total_reward:.3f} | Steps: {len(trajectory)}")

            # Progress stats every 10 episodes
            if episode % 10 == 0:
                self._print_progress_stats(episode)

        # Final summary
        self._print_final_summary()

        # Save results
        self._save_results()

    def _print_progress_stats(self, current_episode: int):
        """打印进度统计"""
        recent_results = self.results[-10:]
        success_count = sum(1 for r in recent_results if r['success'])
        avg_reward = np.mean([r['reward'] for r in recent_results])
        avg_steps = np.mean([r['steps'] for r in recent_results])

        print(f"\n{'─'*60}")
        print(f"Progress Stats (Last 10 episodes):")
        print(f"  Success Rate: {success_count}/10 = {success_count*10}%")
        print(f"  Avg Reward: {avg_reward:.3f}")
        print(f"  Avg Steps: {avg_steps:.1f}")
        print(f"{'─'*60}\n")

    def _print_final_summary(self):
        """打印最终总结"""
        total_episodes = len(self.results)
        success_count = sum(1 for r in self.results if r['success'])
        success_rate = success_count / total_episodes * 100
        avg_reward = np.mean([r['reward'] for r in self.results])
        avg_steps = np.mean([r['steps'] for r in self.results])

        print("\n" + "="*80)
        print("  EXPERIMENT #22 FINAL RESULTS - PPO BASELINE")
        print("="*80)
        print(f"\nPPO Baseline Performance:")
        print(f"  Total Episodes: {total_episodes}")
        print(f"  Success: {success_count}/{total_episodes} = {success_rate:.1f}%")
        print(f"  Avg Reward: {avg_reward:.3f}")
        print(f"  Avg Steps: {avg_steps:.1f}")

        print(f"\nComparison to Full System (Exp#12):")
        print(f"  Full System (Exp#12): 89/100 = 89.0% success")
        print(f"  PPO Baseline (Exp#22): {success_count}/{total_episodes} = {success_rate:.1f}% success")
        print(f"  Full System Advantage: {89.0 - success_rate:.1f}%")
        print(f"  Relative Improvement: {(89.0 - success_rate) / success_rate * 100:.1f}%")

        print(f"\nComparison to Pure LLM (Exp#21):")
        print(f"  Pure LLM (Exp#21): ~40% success (expected)")
        print(f"  PPO Baseline (Exp#22): {success_rate:.1f}% success")
        if success_rate < 40:
            print(f"  → PPO performs WORSE than Pure LLM")
            print(f"  → This validates the need for LLM planning")
        else:
            print(f"  → PPO performs BETTER than Pure LLM")

        print("\n" + "="*80 + "\n")

    def _save_results(self):
        """保存实验结果"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'experiments/results/exp22_ppo_baseline_{timestamp}.json'

        output = {
            'experiment': 'exp22_ppo_baseline',
            'description': 'PPO baseline comparison on WebShop',
            'config': 'Standard PPO with MlpPolicy',
            'training_timesteps': 50000,
            'timestamp': timestamp,
            'total_episodes': len(self.results),
            'success_count': sum(1 for r in self.results if r['success']),
            'success_rate': sum(1 for r in self.results if r['success']) / len(self.results),
            'avg_reward': float(np.mean([r['reward'] for r in self.results])),
            'avg_steps': float(np.mean([r['steps'] for r in self.results])),
            'episodes': self.results
        }

        # 确保目录存在
        os.makedirs('experiments/results', exist_ok=True)

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        print(f"✓ Results saved to: {filename}")


def main():
    """Main entry point"""
    # Load config
    config_path = 'config/config.yaml'

    # 设置随机种子
    random.seed(42)
    np.random.seed(42)

    # 创建实验
    experiment = PPOBaselineExperiment(config_path)

    # 训练PPO
    print("\n" + "="*80)
    print("  PHASE 1: Training PPO")
    print("="*80)
    experiment.train_ppo(total_timesteps=50000)

    # 评估PPO
    print("\n" + "="*80)
    print("  PHASE 2: Evaluating PPO")
    print("="*80)
    experiment.evaluate_ppo(num_episodes=100)

    print("\n✓ Experiment #22 completed successfully!")
    print("  Next steps:")
    print("  1. Review results in experiments/results/exp22_*.json")
    print("  2. Update paper with PPO baseline comparison")
    print("  3. Add to Results section table")


if __name__ == '__main__':
    main()

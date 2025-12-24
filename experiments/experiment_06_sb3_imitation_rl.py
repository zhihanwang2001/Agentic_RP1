"""
实验#6: Stable-Baselines3 + 模仿学习预训练
===========================================

方案：
1. 收集规则执行器的成功演示（Exp#4 rule-based method）
2. 使用Behavioral Cloning预训练SB3 PPO agent
3. 继续PPO fine-tuning
4. 对比Exp#5 (自实现PPO 0%成功) vs Exp#6 (SB3 PPO + IL)

重点：使用成熟的SB3 PPO实现，聚焦于LLM规划和模仿学习
"""

import os
import sys
import yaml
import json
import numpy as np
import torch
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Tuple, Any
import logging

# Stable-Baselines3
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv
from stable_baselines3.common.callbacks import BaseCallback, EvalCallback
from stable_baselines3.common.monitor import Monitor

# Project imports
sys.path.append(str(Path(__file__).parent.parent))
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from env.sb3_webshop_wrapper import make_sb3_webshop_env
from env.webshop_simple import WebShopSimpleEnv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DemonstrationCollector:
    """收集成功演示数据（使用规则执行器）"""

    def __init__(self, config: Dict):
        self.config = config
        self.llm_planner = LLMPlanner(config['llm'])
        self.semantic_mapper = SemanticMapper(config)

    def collect_demonstrations(
        self,
        num_episodes: int = 100,
        output_file: str = None
    ) -> Tuple[List[np.ndarray], List[int]]:
        """
        收集成功演示

        Returns:
            observations: 观察列表 (向量化)
            actions: 动作列表
        """
        logger.info(f"Collecting demonstrations from rule-based executor...")

        # 创建环境
        env = make_sb3_webshop_env(
            self.config['environment'],
            llm_planner=None,  # 我们手动调用LLM
            hierarchical=False
        )

        observations = []
        actions = []
        success_count = 0
        success_trajectories = []

        for episode in range(num_episodes):
            obs, info = env.reset()
            instruction = info['instruction']

            logger.info(f"Episode {episode + 1}/{num_episodes}: {instruction}")

            # LLM生成子目标
            try:
                # Get current state from info
                current_state = info.get('text_observation', 'WebShop homepage')
                available_actions = [
                    "search", "click", "click_description", "click_features",
                    "click_reviews", "click_back", "add_to_cart", "checkout"
                ]

                subgoals = self.llm_planner.generate_subgoals(
                    task_instruction=instruction,
                    current_state=current_state,
                    available_actions=available_actions
                )
                logger.info(f"  Generated {len(subgoals)} subgoals")
            except Exception as e:
                logger.error(f"  LLM planning failed: {e}")
                continue

            # 使用规则执行器执行
            episode_obs = []
            episode_actions = []
            episode_reward = 0.0

            for subgoal in subgoals:
                # 子目标映射到动作
                action_name, confidence = self.semantic_mapper.map_subgoal_to_action(
                    subgoal=subgoal,
                    current_page=info.get('current_page', 'home'),
                    available_actions=info['available_actions'],
                    context={'instruction': instruction}
                )

                # 动作名称到索引
                action = self._action_name_to_idx(action_name)

                if action is not None:
                    # 保存演示数据
                    episode_obs.append(obs.copy())
                    episode_actions.append(action)

                    # 执行动作
                    obs, reward, terminated, truncated, info = env.step(action)
                    episode_reward += reward

                    if terminated or truncated:
                        break

            # 只保存成功的演示
            if episode_reward > 0:
                success_count += 1
                observations.extend(episode_obs)
                actions.extend(episode_actions)
                success_trajectories.append({
                    'instruction': instruction,
                    'observations': episode_obs,
                    'actions': episode_actions,
                    'reward': episode_reward
                })
                logger.info(f"  ✓ Success! Reward: {episode_reward:.2f}")
            else:
                logger.info(f"  ✗ Failed. Reward: {episode_reward:.2f}")

        logger.info(f"\nCollected {success_count}/{num_episodes} successful demonstrations")
        logger.info(f"Total transitions: {len(observations)}")

        # 保存演示数据
        if output_file:
            # 转换success_trajectories中的numpy数组
            serializable_trajectories = []
            for traj in success_trajectories:
                serializable_trajectories.append({
                    'instruction': traj['instruction'],
                    'observations': [obs.tolist() for obs in traj['observations']],
                    'actions': traj['actions'],
                    'reward': float(traj['reward'])
                })

            demo_data = {
                'observations': [obs.tolist() for obs in observations],
                'actions': actions,
                'success_trajectories': serializable_trajectories,
                'success_rate': success_count / num_episodes,
                'total_transitions': len(observations)
            }
            with open(output_file, 'w') as f:
                json.dump(demo_data, f, indent=2)
            logger.info(f"Demonstrations saved to {output_file}")

        return observations, actions

    def _action_name_to_idx(self, action_name: str) -> int:
        """将动作名称转换为索引"""
        if action_name == "search":
            return 0
        elif action_name.startswith("click_item_"):
            idx = int(action_name.split("_")[-1])
            return 1 + idx
        elif action_name == "add_to_cart":
            return 50
        elif action_name == "checkout":
            return 51
        elif action_name == "back":
            return 52
        # 处理LLM生成的额外动作类型 (映射到合理的替代动作)
        elif action_name == "click_description":
            return 1  # 映射到click_item_0 (查看第一个产品)
        elif action_name == "click_features":
            return 1  # 同上
        elif action_name == "click_reviews":
            return 1  # 同上
        elif action_name == "click_options":
            return 1  # 同上
        elif action_name.startswith("click_size_"):
            return 1  # 映射到点击第一个产品
        elif action_name.startswith("click_color_"):
            return 1  # 映射到点击第一个产品
        elif action_name in ["next_page", "prev_page"]:
            return 0  # 映射到search
        else:
            logger.warning(f"Unknown action: {action_name}, defaulting to search")
            return 0


class BehavioralCloningTrainer:
    """行为克隆预训练"""

    def __init__(
        self,
        env: Any,
        observations: List[np.ndarray],
        actions: List[int]
    ):
        self.env = env
        self.observations = np.array(observations, dtype=np.float32)
        self.actions = np.array(actions, dtype=np.int64)

    def pretrain_policy(
        self,
        n_epochs: int = 50,
        batch_size: int = 64,
        learning_rate: float = 3e-4
    ) -> PPO:
        """
        使用行为克隆预训练PPO策略

        Returns:
            预训练的PPO模型
        """
        logger.info("Pretraining policy with Behavioral Cloning...")

        # 创建PPO模型（仅用于策略网络）
        model = PPO(
            "MlpPolicy",
            self.env,
            learning_rate=learning_rate,
            n_steps=2048,
            batch_size=batch_size,
            n_epochs=10,
            gamma=0.99,
            gae_lambda=0.95,
            clip_range=0.2,
            ent_coef=0.01,
            verbose=1,
            device='cuda' if torch.cuda.is_available() else 'cpu'
        )

        # 行为克隆训练循环
        dataset_size = len(self.observations)
        n_batches = dataset_size // batch_size

        for epoch in range(n_epochs):
            # 随机打乱数据
            indices = np.random.permutation(dataset_size)

            total_loss = 0.0

            for batch_idx in range(n_batches):
                batch_indices = indices[batch_idx * batch_size:(batch_idx + 1) * batch_size]
                batch_obs = self.observations[batch_indices]
                batch_actions = self.actions[batch_indices]

                # 转换为PyTorch张量
                obs_tensor = torch.FloatTensor(batch_obs).to(model.device)
                actions_tensor = torch.LongTensor(batch_actions).to(model.device)

                # 获取策略网络的动作logits (正确的SB3调用方式)
                # 1. Extract features from observation
                features = model.policy.extract_features(obs_tensor)
                # 2. Get latent policy features through mlp_extractor
                latent_pi, _ = model.policy.mlp_extractor(features)
                # 3. Get action logits from action_net
                action_logits = model.policy.action_net(latent_pi)

                # 计算交叉熵损失（监督学习）
                loss = torch.nn.functional.cross_entropy(action_logits, actions_tensor)

                # 反向传播
                model.policy.optimizer.zero_grad()
                loss.backward()
                model.policy.optimizer.step()

                total_loss += loss.item()

            avg_loss = total_loss / n_batches
            logger.info(f"Epoch {epoch + 1}/{n_epochs}, Loss: {avg_loss:.4f}")

        logger.info("Behavioral Cloning pretraining completed!")
        return model


class TrainingCallback(BaseCallback):
    """自定义训练回调"""

    def __init__(self, eval_freq: int = 10, verbose: int = 0):
        super().__init__(verbose)
        self.eval_freq = eval_freq
        self.episode_rewards = []
        self.episode_lengths = []

    def _on_step(self) -> bool:
        # 每个episode结束时记录
        if self.locals.get('dones', [False])[0]:
            info = self.locals.get('infos', [{}])[0]
            if 'episode' in info:
                self.episode_rewards.append(info['episode']['r'])
                self.episode_lengths.append(info['episode']['l'])

        return True


def main():
    """主训练流程"""
    # 加载配置
    config_path = Path(__file__).parent.parent / "config" / "config.yaml"
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    # 实验ID
    exp_id = f"exp06_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    results_dir = Path(__file__).parent / "results"
    results_dir.mkdir(exist_ok=True)

    logger.info("=" * 60)
    logger.info("实验#6: Stable-Baselines3 + Imitation Learning")
    logger.info("=" * 60)

    # ============================================
    # Phase 1: 收集演示数据
    # ============================================
    logger.info("\n[Phase 1] Collecting demonstrations...")

    demo_file = results_dir / f"{exp_id}_demonstrations.json"
    collector = DemonstrationCollector(config)

    observations, actions = collector.collect_demonstrations(
        num_episodes=100,
        output_file=str(demo_file)
    )

    if len(observations) < 100:
        logger.error("Not enough demonstrations collected! Aborting.")
        return

    # ============================================
    # Phase 2: 行为克隆预训练
    # ============================================
    logger.info("\n[Phase 2] Behavioral Cloning pretraining...")

    # 创建环境
    env = make_sb3_webshop_env(config['environment'])
    env = Monitor(env)  # 监控统计数据
    vec_env = DummyVecEnv([lambda: env])

    # 行为克隆
    bc_trainer = BehavioralCloningTrainer(vec_env, observations, actions)
    model = bc_trainer.pretrain_policy(n_epochs=50)

    # 保存预训练模型
    pretrain_path = results_dir / f"{exp_id}_pretrained_bc.zip"
    model.save(str(pretrain_path))
    logger.info(f"Pretrained model saved to {pretrain_path}")

    # ============================================
    # Phase 3: PPO Fine-tuning
    # ============================================
    logger.info("\n[Phase 3] PPO fine-tuning...")

    # 训练回调
    callback = TrainingCallback(eval_freq=10)

    # PPO微调
    model.learn(
        total_timesteps=100000,  # 100k steps (~500 episodes)
        callback=callback,
        progress_bar=False  # Disabled: requires tqdm and rich
    )

    # 保存最终模型
    final_path = results_dir / f"{exp_id}_final.zip"
    model.save(str(final_path))
    logger.info(f"Final model saved to {final_path}")

    # ============================================
    # Phase 4: 评估
    # ============================================
    logger.info("\n[Phase 4] Evaluation...")

    # 评估模型
    eval_episodes = 20
    eval_rewards = []
    success_count = 0

    for episode in range(eval_episodes):
        obs = vec_env.reset()
        episode_reward = 0.0
        done = False

        while not done:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, done, info = vec_env.step(action)
            episode_reward += reward[0]

        eval_rewards.append(episode_reward)
        if episode_reward > 0:
            success_count += 1

        logger.info(f"  Episode {episode + 1}: Reward = {episode_reward:.2f}")

    # 结果统计
    results = {
        'experiment_id': exp_id,
        'method': 'SB3 PPO + Imitation Learning',
        'demonstration_collection': {
            'episodes': 100,
            'total_transitions': len(observations)
        },
        'behavioral_cloning': {
            'epochs': 50,
            'batch_size': 64
        },
        'ppo_finetuning': {
            'total_timesteps': 100000
        },
        'evaluation': {
            'episodes': eval_episodes,
            'success_rate': float(success_count / eval_episodes),
            'avg_reward': float(np.mean(eval_rewards)),
            'std_reward': float(np.std(eval_rewards)),
            'rewards': [float(r) for r in eval_rewards]
        }
    }

    # 保存结果
    results_file = results_dir / f"{exp_id}_results.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)

    logger.info("\n" + "=" * 60)
    logger.info("RESULTS")
    logger.info("=" * 60)
    logger.info(f"Success Rate: {results['evaluation']['success_rate']:.1%}")
    logger.info(f"Avg Reward: {results['evaluation']['avg_reward']:.3f}")
    logger.info(f"Std Reward: {results['evaluation']['std_reward']:.3f}")
    logger.info("=" * 60)

    logger.info(f"\nResults saved to {results_file}")


if __name__ == "__main__":
    main()

"""
WebShop Environment Wrapper
对WebShop环境进行包装，适配层次化强化学习框架
"""

import gymnasium as gym
import numpy as np
from typing import Dict, Tuple, Any, List, Optional
import sys
import os

# 添加webshop路径
webshop_path = os.path.join(os.path.dirname(__file__), 'webshop')
if os.path.exists(webshop_path):
    sys.path.insert(0, webshop_path)


class WebShopWrapper(gym.Env):
    """
    WebShop环境包装器
    将WebShop环境适配到我们的层次化RL框架
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__()

        self.config = config
        self.max_steps = config.get('max_steps', 100)

        # 尝试导入WebShop环境
        try:
            from web_agent_site.envs import WebAgentTextEnv
            self.env = WebAgentTextEnv(
                observation_mode="text",
                human_goals=True
            )
            self.webshop_available = True
            print("WebShop环境加载成功")
        except ImportError as e:
            print(f"警告: WebShop环境未安装。请运行 env/setup_webshop.sh")
            print(f"错误详情: {e}")
            self.webshop_available = False
            # 使用简化的模拟环境
            self._setup_mock_env()

        # 定义动作和观察空间
        if self.webshop_available:
            self.action_space = self.env.action_space
            self.observation_space = self.env.observation_space
        else:
            # 模拟空间定义
            self.action_space = gym.spaces.Discrete(100)
            self.observation_space = gym.spaces.Box(
                low=0, high=1, shape=(768,), dtype=np.float32
            )

        self.current_step = 0
        self.episode_reward = 0

    def _setup_mock_env(self):
        """设置模拟环境（当WebShop未安装时使用）"""
        print("使用模拟WebShop环境")
        self.mock_mode = True
        self.current_state = "home"
        self.target_item = None

    def reset(self, seed: Optional[int] = None, options: Optional[Dict] = None) -> Tuple[Any, Dict]:
        """重置环境"""
        super().reset(seed=seed)

        self.current_step = 0
        self.episode_reward = 0

        if self.webshop_available:
            obs = self.env.reset()
            info = {
                'instruction': self.env.get_instruction() if hasattr(self.env, 'get_instruction') else "",
                'available_actions': self.env.get_available_actions() if hasattr(self.env, 'get_available_actions') else []
            }
        else:
            obs = self._mock_observation()
            info = {
                'instruction': "Find and purchase target item",
                'available_actions': ['search', 'click', 'back', 'buy']
            }

        return obs, info

    def step(self, action: Any) -> Tuple[Any, float, bool, bool, Dict]:
        """执行一步"""
        self.current_step += 1

        if self.webshop_available:
            obs, reward, done, info = self.env.step(action)
            truncated = self.current_step >= self.max_steps
            terminated = done
        else:
            obs, reward, terminated, truncated, info = self._mock_step(action)

        self.episode_reward += reward

        info.update({
            'episode_step': self.current_step,
            'episode_reward': self.episode_reward
        })

        return obs, reward, terminated, truncated, info

    def _mock_observation(self) -> np.ndarray:
        """生成模拟观察"""
        return np.random.random(768).astype(np.float32)

    def _mock_step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, Dict]:
        """模拟步骤"""
        obs = self._mock_observation()
        reward = np.random.random() * 0.1
        done = np.random.random() < 0.05  # 5% chance of episode end
        truncated = self.current_step >= self.max_steps

        info = {
            'mock_mode': True,
            'action_taken': action
        }

        return obs, reward, done, truncated, info

    def render(self, mode='human'):
        """渲染环境"""
        if self.webshop_available and hasattr(self.env, 'render'):
            return self.env.render(mode=mode)
        else:
            print(f"Step: {self.current_step}, Reward: {self.episode_reward:.2f}")

    def close(self):
        """关闭环境"""
        if self.webshop_available and hasattr(self.env, 'close'):
            self.env.close()

    def get_available_actions(self) -> List[str]:
        """获取可用动作列表"""
        if self.webshop_available and hasattr(self.env, 'get_available_actions'):
            return self.env.get_available_actions()
        return ['search', 'click', 'back', 'buy']

    def get_instruction(self) -> str:
        """获取当前任务指令"""
        if self.webshop_available and hasattr(self.env, 'get_instruction'):
            return self.env.get_instruction()
        return "Find and purchase the target item"

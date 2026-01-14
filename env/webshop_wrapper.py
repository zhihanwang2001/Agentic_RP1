"""
WebShop Environment Wrapper
对WebShop环境进行包装，适配层次化强化学习框架
"""

import gymnasium as gym
import numpy as np
from typing import Dict, Tuple, Any, List, Optional
import sys
import os

# 添加webshop路径 - USE RP1's WEBSHOP ON RP1 SERVER
# Get the absolute path to ensure proper resolution
current_dir = os.path.dirname(os.path.abspath(__file__))

# Priority: Use RP1's WebShop on RP1 server (where this is being deployed)
rp1_webshop_path = "/hy-tmp/hierarchical_rl_sb3/env/webshop"

# Fallback paths
possible_paths = [
    rp1_webshop_path,  # RP1 server path (primary)
    os.path.join(current_dir, 'webshop_repo'),  # Local repo
    os.path.join(current_dir, 'webshop'),  # Legacy path
]

webshop_path = None
for path in possible_paths:
    if os.path.exists(path):
        webshop_path = path
        break

print(f"[WebShopWrapper] Found WebShop at: {webshop_path}")
if webshop_path:
    sys.path.insert(0, webshop_path)
    print(f"✅ WebShop loaded from RP1: {webshop_path}")
else:
    print(f"❌ WebShop not found in any of: {possible_paths}")


class WebShopWrapper(gym.Env):
    """
    WebShop环境包装器
    将WebShop环境适配到我们的层次化RL框架
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__()

        self.config = config
        self.max_steps = config.get('max_steps', 100)

        # Load instructions from instructions_extended.json (for diverse tasks)
        self.instructions = self._load_instructions()
        self.current_instruction_idx = 0

        # 导入WebShop环境 - 必须成功，不允许fallback
        try:
            from web_agent_site.envs import WebAgentTextEnv
            self.env = WebAgentTextEnv(
                observation_mode="text",
                human_goals=True
            )
            self.webshop_available = True
            print("✓ WebShop real environment loaded successfully")
        except ImportError as e:
            # NO FALLBACK TO MOCK - Real environment required
            print(f"✗ CRITICAL ERROR: WebShop environment not installed")
            print(f"Error details: {e}")
            print(f"Please run: env/setup_webshop.sh")
            raise RuntimeError("WebShop real environment is required. Mock environment is not allowed.") from e

        # 定义动作和观察空间（WebShop真实环境）
        # WebAgentTextEnv是文本环境，没有标准gym空间
        # 定义兼容性空间（实际使用文本接口）
        if hasattr(self.env, 'action_space'):
            self.action_space = self.env.action_space
        else:
            # 文本环境：动作是字符串，用Discrete表示动作类型
            self.action_space = gym.spaces.Discrete(100)

        if hasattr(self.env, 'observation_space'):
            self.observation_space = self.env.observation_space
        else:
            # 文本环境：观察是字符串，用Box表示embedding空间
            self.observation_space = gym.spaces.Box(
                low=0, high=1, shape=(768,), dtype=np.float32
            )

        self.current_step = 0
        self.episode_reward = 0

    def _load_instructions(self) -> List[Dict]:
        """Load diverse instructions from instructions_extended.json"""
        import json
        from pathlib import Path

        # Try to find instructions_extended.json
        possible_paths = [
            Path(__file__).parent / "webshop" / "data" / "instructions_extended.json",
            Path(__file__).parent.parent / "env" / "webshop" / "data" / "instructions_extended.json",
            Path(__file__).parent / "webshop_repo" / "data" / "instructions_extended.json"
        ]

        for path in possible_paths:
            if path.exists():
                with open(path, 'r') as f:
                    instructions = json.load(f)
                print(f"✓ Loaded {len(instructions)} diverse instructions from {path.name}")
                return instructions

        # Fallback: create some diverse instructions
        print("⚠️ instructions_extended.json not found, using fallback instructions")
        return [
            {'instruction_text': 'Find a red cotton t-shirt under $30 with at least 4-star reviews'},
            {'instruction_text': 'I need wireless bluetooth headphones with noise cancellation, budget is $150'},
            {'instruction_text': 'Find blue jeans in size 32x32, straight fit, made of denim under $60'},
            {'instruction_text': 'I want a facial cleanser for sensitive skin, fragrance-free, 8oz bottle under $20'},
            {'instruction_text': 'Find a laptop with at least 16GB RAM and 512GB SSD storage under $1000'},
        ]

    def _extract_instruction_from_obs(self, obs: Any) -> str:
        """
        Extract instruction from WebShop observation

        WebShop returns observation as tuple: (obs_string, None)
        obs_string format: "WebShop [SEP] Instruction: [SEP] <instruction_text> [SEP] Search"
        """
        if isinstance(obs, tuple) and len(obs) > 0:
            obs_str = obs[0]
        elif isinstance(obs, str):
            obs_str = obs
        else:
            return "Find and purchase a product"

        # Parse instruction from observation string
        if "[SEP]" in obs_str and "Instruction:" in obs_str:
            parts = obs_str.split("[SEP]")
            for i, part in enumerate(parts):
                if "Instruction:" in part and i + 1 < len(parts):
                    # Next part after "Instruction:" contains the actual instruction
                    instruction = parts[i + 1].strip()
                    return instruction

        return "Find and purchase a product"

    def reset(self, seed: Optional[int] = None, options: Optional[Dict] = None) -> Tuple[Any, Dict]:
        """重置环境 - 仅支持真实WebShop环境"""
        super().reset(seed=seed)

        self.current_step = 0
        self.episode_reward = 0

        # Reset WebShop real environment
        obs = self.env.reset()

        # Extract instruction from WebShop observation
        instruction = self._extract_instruction_from_obs(obs)

        # Store current instruction
        self.current_instruction = instruction

        info = {
            'instruction': instruction,
            'available_actions': self.env.get_available_actions() if hasattr(self.env, 'get_available_actions') else []
        }

        return obs, info

    def step(self, action: Any) -> Tuple[Any, float, bool, bool, Dict]:
        """执行一步 - 仅支持真实WebShop环境"""
        self.current_step += 1

        # Execute action in real WebShop environment
        obs, reward, done, info = self.env.step(action)
        truncated = self.current_step >= self.max_steps
        terminated = done

        self.episode_reward += reward

        # Ensure info is a dict (WebShop may return None in some cases)
        if info is None:
            info = {}

        info.update({
            'episode_step': self.current_step,
            'episode_reward': self.episode_reward
        })

        return obs, reward, terminated, truncated, info

    def render(self, mode='human'):
        """渲染环境 - 仅支持真实WebShop环境"""
        if hasattr(self.env, 'render'):
            return self.env.render(mode=mode)

    def close(self):
        """关闭环境 - 仅支持真实WebShop环境"""
        if hasattr(self.env, 'close'):
            self.env.close()

    def get_available_actions(self) -> List[str]:
        """获取可用动作列表 - 仅支持真实WebShop环境"""
        if hasattr(self.env, 'get_available_actions'):
            result = self.env.get_available_actions()

            # 🔍 DEBUG: 打印raw result
            if self.current_step <= 2:  # 只打印前3步
                print(f"\n[WebShopWrapper DEBUG] get_available_actions() raw result:")
                print(f"  Type: {type(result)}")
                print(f"  Value: {result}")

            # WebShop returns dict: {'has_search_bar': bool, 'clickables': list}
            if isinstance(result, dict) and 'clickables' in result:
                clickables = result['clickables']
                if self.current_step <= 2:
                    print(f"  → Returning clickables: {clickables[:10]}... (total: {len(clickables)})")
                return clickables
            elif isinstance(result, list):
                if self.current_step <= 2:
                    print(f"  → Returning list: {result[:10]}... (total: {len(result)})")
                return result
        return []

    def get_instruction(self) -> str:
        """获取当前任务指令 - 仅支持真实WebShop环境"""
        if hasattr(self.env, 'get_instruction'):
            return self.env.get_instruction()
        return ""

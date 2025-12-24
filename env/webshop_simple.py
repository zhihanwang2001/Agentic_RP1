"""
Simplified WebShop Environment
使用真实WebShop数据的简化版本环境
避免复杂的Java/pyserini依赖
"""

import json
import gymnasium as gym
import numpy as np
from typing import Dict, Tuple, Any, List, Optional
import random
from pathlib import Path


class WebShopSimpleEnv(gym.Env):
    """
    简化的WebShop环境
    直接使用WebShop的真实产品数据，但避免复杂的搜索引擎依赖
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__()

        self.config = config
        self.max_steps = config.get('max_steps', 100)

        # 加载真实WebShop数据
        webshop_data_path = Path(__file__).parent / "webshop" / "data"
        self.products, self.instructions = self._load_real_data(webshop_data_path)

        if not self.products:
            raise RuntimeError(
                "No WebShop data loaded! Please run: cd env && bash setup_webshop.sh"
            )

        print(f"✓ Loaded {len(self.products)} real products from WebShop")
        print(f"✓ Loaded {len(self.instructions)} instructions from WebShop")

        # 定义动作空间
        # Actions: [search, click_item_<idx>, add_to_cart, checkout, back]
        self.action_space = gym.spaces.Discrete(100)

        # 定义观察空间（文本观察）
        self.observation_space = gym.spaces.Text(max_length=2048)

        # 环境状态
        self.reset()

    def _load_real_data(self, data_path: Path) -> Tuple[List[Dict], List[Dict]]:
        """加载真实的WebShop数据"""
        products = []
        instructions = []

        # 加载产品数据
        products_file = data_path / "items_shuffle_1000.json"
        if products_file.exists():
            with open(products_file, 'r') as f:
                for line in f:
                    try:
                        data = json.loads(line.strip())
                        # 数据可能是列表或单个字典
                        if isinstance(data, list):
                            products.extend(data)
                        else:
                            products.append(data)
                    except:
                        continue

        # 加载指令数据 - 优先使用扩展指令集
        instructions_extended = data_path / "instructions_extended.json"
        instructions_file = data_path / "items_ins_v2_1000.json"

        if instructions_extended.exists():
            # Use extended instructions (30 high-quality instructions)
            with open(instructions_extended, 'r') as f:
                instructions = json.load(f)
            print(f"✓ Loaded {len(instructions)} instructions from extended dataset")
        elif instructions_file.exists():
            # Fallback to original instructions
            with open(instructions_file, 'r') as f:
                for line in f:
                    try:
                        data = json.loads(line.strip())
                        if isinstance(data, list):
                            instructions.extend(data)
                        else:
                            instructions.append(data)
                    except:
                        continue

        return products, instructions

    def reset(self, seed: Optional[int] = None, options: Optional[Dict] = None) -> Tuple[str, Dict]:
        """重置环境"""
        super().reset(seed=seed)

        # 支持通过options指定instruction（修复Bug #1）
        if options and 'instruction' in options:
            self.current_instruction = options['instruction']
            # Support both 'instruction_text' (new format) and 'instruction' (old format)
            self.goal = self.current_instruction.get('instruction_text') or \
                       self.current_instruction.get('instruction', 'Find a product')
        elif self.instructions:
            # 如果没有指定，则随机选择
            self.current_instruction = random.choice(self.instructions)
            self.goal = self.current_instruction.get('instruction_text') or \
                       self.current_instruction.get('instruction', 'Find a product')
        else:
            self.current_instruction = {}
            self.goal = "Find and purchase a product"

        # 重置状态
        self.current_step = 0
        self.current_page = 'home'
        self.search_results = []
        self.cart_items = []
        self.selected_product = None
        self.done = False

        observation = self._get_observation()
        info = {
            'instruction': self.goal,
            'available_actions': self._get_available_actions(),
            'current_page': self.current_page
        }

        return observation, info

    def step(self, action: int) -> Tuple[str, float, bool, bool, Dict]:
        """执行一步"""
        if self.done:
            raise RuntimeError("Episode is done. Call reset().")

        self.current_step += 1
        reward = 0.0

        # 解析动作
        if action == 0:  # search
            reward = self._action_search()
        elif 1 <= action < 50:  # click_item_<idx>
            item_idx = action - 1
            reward = self._action_click_item(item_idx)
        elif action == 50:  # add_to_cart
            reward = self._action_add_to_cart()
        elif action == 51:  # checkout
            reward = self._action_checkout()
        elif action == 52:  # back
            reward = self._action_back()

        # 检查是否超时
        if self.current_step >= self.max_steps:
            self.done = True
            reward -= 0.5  # Timeout penalty

        observation = self._get_observation()
        info = {
            'instruction': self.goal,
            'available_actions': self._get_available_actions(),
            'current_page': self.current_page,
            'step': self.current_step
        }

        terminated = self.done
        truncated = self.current_step >= self.max_steps

        return observation, reward, terminated, truncated, info

    def _action_search(self) -> float:
        """搜索动作"""
        if self.current_page != 'home':
            return -0.1

        # 使用指令中的关键词搜索产品
        keywords = self.goal.lower().split()
        self.search_results = []

        for product in self.products[:100]:  # 限制搜索范围
            product_text = json.dumps(product).lower()
            if any(kw in product_text for kw in keywords if len(kw) > 3):
                self.search_results.append(product)
                if len(self.search_results) >= 10:
                    break

        self.current_page = 'search_results'
        return 0.2 if self.search_results else 0.1

    def _action_click_item(self, item_idx: int) -> float:
        """点击商品"""
        if self.current_page != 'search_results':
            return -0.1

        if 0 <= item_idx < len(self.search_results):
            self.selected_product = self.search_results[item_idx]
            self.current_page = 'product_detail'
            return 0.3
        return -0.1

    def _action_add_to_cart(self) -> float:
        """加入购物车"""
        if self.current_page != 'product_detail' or not self.selected_product:
            return -0.1

        self.cart_items.append(self.selected_product)
        return 0.5

    def _action_checkout(self) -> float:
        """结账"""
        if not self.cart_items:
            return -0.5

        # 简化的成功判断：购物车中有商品即为成功
        self.done = True
        return 1.0

    def _action_back(self) -> float:
        """返回"""
        if self.current_page == 'product_detail':
            self.current_page = 'search_results'
            self.selected_product = None
        elif self.current_page == 'search_results':
            self.current_page = 'home'
            self.search_results = []
        return 0.0

    def _get_observation(self) -> str:
        """获取观察（文本形式）"""
        obs_parts = [
            f"Instruction: {self.goal}",
            f"Page: {self.current_page}",
            f"Step: {self.current_step}/{self.max_steps}"
        ]

        if self.current_page == 'search_results':
            obs_parts.append(f"Found {len(self.search_results)} products:")
            for i, product in enumerate(self.search_results[:5]):
                # 处理不同的数据格式
                name = product.get('Title') or product.get('name') or 'Unknown'
                if len(name) > 50:
                    name = name[:50]
                price = product.get('Price') or product.get('pricing') or 'N/A'
                obs_parts.append(f"  [{i}] {name} - ${price}")

        elif self.current_page == 'product_detail' and self.selected_product:
            obs_parts.append("Product Details:")
            title = self.selected_product.get('Title') or self.selected_product.get('name') or 'N/A'
            obs_parts.append(f"  Title: {title[:100]}")
            price = self.selected_product.get('Price') or self.selected_product.get('pricing') or 'N/A'
            obs_parts.append(f"  Price: ${price}")
            desc = self.selected_product.get('Description') or self.selected_product.get('full_description') or 'N/A'
            if isinstance(desc, str):
                obs_parts.append(f"  Description: {desc[:200]}")

        if self.cart_items:
            obs_parts.append(f"Cart: {len(self.cart_items)} items")

        return "\n".join(obs_parts)

    def _get_available_actions(self) -> List[str]:
        """获取可用动作列表"""
        actions = []

        if self.current_page == 'home':
            actions.append('search')
        elif self.current_page == 'search_results':
            for i in range(min(len(self.search_results), 10)):
                actions.append(f'click_item_{i}')
            actions.append('back')
        elif self.current_page == 'product_detail':
            actions.append('add_to_cart')
            actions.append('back')

        if self.cart_items:
            actions.append('checkout')

        return actions

    def render(self):
        """渲染环境"""
        print("\n" + "=" * 60)
        print(self._get_observation())
        print("=" * 60)

    def close(self):
        """关闭环境"""
        pass

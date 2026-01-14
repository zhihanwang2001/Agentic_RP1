"""
Experiment #23: Pure LLM with Memory Baseline

针对用户发现的核心问题:
- Exp#21 Pure LLM: 0-20% success (无记忆，陷入循环)
- 根因: LLM每次决策时看不到历史动作，导致重复搜索
- 解决: 在prompt中包含完整的action history

对比实验:
- Exp#21 (Pure LLM, no memory): 预计15-25% success
- Exp#23 (Pure LLM + Memory): 预计35-50% success
- Full System (Exp#12): 89% success

论文价值:
- 证明memory的重要性
- 建立更合理的Pure LLM baseline
- 仍然低于hierarchical system，证明RL policy的价值

实验设计:
- LLM看到完整的history (last 10 actions)
- Chain-of-Thought推理包含"我已经做过什么"
- Few-shot examples展示如何避免重复
- 100 episodes验证
"""

import sys
import os
from pathlib import Path
import yaml
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import numpy as np
import random

# Add parent directory to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import components
from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner
from models.action_formatter import RealWebShopActionFormatter


class PureLLMWithMemoryExperiment:
    """Pure LLM Baseline WITH Memory"""

    def __init__(self, config_path: str):
        """Initialize experiment"""
        # Load config
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.env = WebShopWrapper(self.config)
        self.llm_planner = LLMPlanner(self.config)
        self.action_formatter = RealWebShopActionFormatter(self.env)

        self.results = []

        print("\n" + "="*80)
        print("  EXPERIMENT #23: PURE LLM WITH MEMORY")
        print("  LLM can see action history to avoid loops")
        print("="*80)
        print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Episodes: 100")
        print(f"  Expected Success Rate: 35-50% (vs Exp#21: 15-25%)")
        print("="*80 + "\n")

    def generate_few_shot_examples(self) -> str:
        """
        Few-shot examples强调使用memory避免重复
        """
        examples = """
Here are examples showing how to use action history:

Example 1: Learning from previous attempts
Instruction: "I want a red cotton t-shirt under $30"
History:
  Step 1: search[red cotton t-shirt] → Found 20 results
  Step 2: search[red t-shirt cheap] → Same results, not helpful
Current: I see I already searched twice with similar queries. Let me try a different approach.
Action: click[B07ABC123] (select first promising product)

Example 2: Remembering what was already checked
Instruction: "Black running shoes size 10"
History:
  Step 1: search[black running shoes]
  Step 2: click[B08XYZ789] → Wrong size
  Step 3: click[back]
Current: I already checked B08XYZ789 and it didn't have size 10. Let me try the next product.
Action: click[B08DEF456] (try different product)

Example 3: Progressing toward goal
Instruction: "Cruelty free deodorant"
History:
  Step 1: search[cruelty free deodorant] → Found products
  Step 2: click[B09GHI789] → Looks good
  Step 3: click[features] → Verified cruelty free
Current: I found a matching product and verified it. Time to purchase.
Action: click[buy now]

KEY PRINCIPLES:
1. NEVER repeat the same search query
2. Check history before taking action
3. If stuck after 3-4 searches, start clicking products
4. Once you find a match, proceed to purchase immediately
5. Maximum 15 steps for any task
"""
        return examples

    def generate_next_action(
        self,
        instruction: str,
        observation: str,
        history: List[Dict],
        step: int
    ) -> str:
        """
        🎯 核心改进: LLM现在能看到完整的action history!

        Args:
            instruction: 任务指令
            observation: 当前观察
            history: 完整的action history (⭐ 关键!)
            step: 当前步数

        Returns:
            next_action: 下一步动作
        """
        # 截取最近10步的history
        recent_history = history[-10:] if len(history) > 10 else history

        # 格式化history为易读文本
        history_text = "None (this is the first step)"
        if recent_history:
            history_lines = []
            for i, h in enumerate(recent_history):
                action_str = h.get('action', 'unknown')
                obs_short = h.get('observation', '')[:100]  # 截断observation
                history_lines.append(f"  Step {h.get('step', i)}: {action_str} → {obs_short}...")
            history_text = "\n".join(history_lines)

        # ✅ 方案D (FINAL): 像Full System一样，从available_actions获取产品列表！
        # 关键发现: WebShop的observation不包含产品列表，产品在available_actions中！

        # 1. 获取available_actions (产品IDs和可点击元素在这里！)
        available_actions = self.env.get_available_actions()

        # 2. 提取产品IDs (格式: B + 9个字母数字)
        import re
        products = [a for a in available_actions if re.match(r'^[Bb][0-9A-Za-z]{9}$', a)]

        # 3. 提取其他可点击元素 (buy now, features, sizes等)
        other_clickables = [a for a in available_actions if a not in products and a != 'search']

        # 给LLM更多的observation内容（提高到1000字符足够）
        obs_truncated = observation[:1000] if len(observation) > 1000 else observation

        # 🔍 DEBUG: 打印available_actions和products (前3步)
        if step < 3:
            print(f"\n[DEBUG Step {step}] Available Actions:")
            print(f"  Products ({len(products)}): {products[:5]}...")
            print(f"  Other Clickables ({len(other_clickables)}): {other_clickables[:10]}...")
            print(f"  Total available_actions: {len(available_actions)}")

        # Few-shot examples
        few_shot = self.generate_few_shot_examples()

        # 4. 构建产品列表和可点击元素的文本
        if products:
            products_text = f"\n✅ Available Products on Current Page:\n" + "\n".join([f"  - {p}" for p in products[:20]])
        else:
            products_text = "\n❌ No products found (you are on search page or product detail page)"

        if other_clickables:
            clickables_text = f"\n✅ Available Actions/Buttons:\n" + "\n".join([f"  - {c}" for c in other_clickables[:15]])
        else:
            clickables_text = ""

        # 构建prompt (⭐ 关键: 包含history + available_actions!)
        prompt = f"""You are an AI shopping agent on WebShop. Use your action history and available products/actions to make decisions.

{few_shot}

Current Task: {instruction}

Action History (last 10 steps):
{history_text}

Current Observation (Step {step}/100):
{obs_truncated}
{products_text}
{clickables_text}

INSTRUCTIONS:
1. Review your action history - DON'T repeat the same actions!
2. If you see products listed above (B07...), click one that matches the instruction
3. If no products available, use search[query] to find products
4. If on product page, check "Available Actions/Buttons" for options like:
   - "buy now" or "add to cart" - to purchase
   - "features", "description", "reviews" - to get more info
   - Size/color options - to select variants
   - "< prev" - to go back

Valid Action Formats:
- search[query] - Search for products (use keywords from instruction)
- click[B07ABC123] - Click a product (use actual ID from Available Products list)
- click[buy now] - Purchase the product
- click[size M] - Select a variant
- click[< prev] - Go back

CRITICAL RULES:
1. ALWAYS use product IDs from the "Available Products" list above
2. ALWAYS use button names from the "Available Actions/Buttons" list above
3. DON'T make up product IDs or buttons that aren't in the lists
4. DON'T repeat the same search or action you've already done (check history!)
5. After viewing a product that matches, immediately click "buy now"
6. Maximum 100 steps - be efficient!

Think step-by-step:
Thought: [What have I done? What products do I see? Which one matches? What action should I take?]
Action: [Your action in exact format: action_type[parameter]]

Your response (Thought + Action):"""

        try:
            # 调用LLM
            if not self.llm_planner.api_available:
                print("⚠️ LLM API not available, using fallback")
                return "search"

            response_obj = self.llm_planner.client.chat.completions.create(
                model=self.llm_planner.model_name,
                messages=[
                    {"role": "system", "content": "You are an AI shopping agent. Always respond with 'Thought:' followed by 'Action:' in the specified format. Use your action history to avoid repeating mistakes."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.llm_planner.temperature,
                max_tokens=self.llm_planner.max_tokens
            )

            response = response_obj.choices[0].message.content

            # 解析action
            action = self._parse_action_from_response(response)

            # 🔍 DEBUG: 打印LLM response和解析结果 (前3步)
            if step < 3:
                print(f"\n[DEBUG Step {step}] LLM Response:")
                print(f"  Full Response: {response[:300]}...")
                print(f"  Parsed Action: {action}")

            return action

        except Exception as e:
            print(f"⚠️ LLM API error: {e}")
            return "search"

    def _parse_action_from_response(self, response: str) -> str:
        """从LLM response中解析action"""
        lines = response.strip().split('\n')

        for line in lines:
            line_lower = line.lower().strip()
            if line_lower.startswith('action:'):
                action = line.split(':', 1)[1].strip()
                # ✅ 修复: 不要strip括号! WebShop需要完整格式如 search[query] 或 click[item]
                # 原来的 action.strip('[](){}') 会导致 search[query] 变成 search[query (缺少闭合])
                return action

        # Fallback: 最后一行
        last_line = lines[-1].strip()
        if '[' in last_line and ']' in last_line:
            return last_line

        return "search[default]"

    def run_episode(self, episode_num: int, instruction: str) -> Dict[str, Any]:
        """运行单个episode"""
        obs, info = self.env.reset()

        done = False
        step = 0
        total_reward = 0
        history = []  # ⭐ 存储完整history

        print(f"\n{'='*60}")
        print(f"Episode {episode_num}/100")
        print(f"{'='*60}")
        print(f"Task: {instruction[:100]}...")

        max_steps = 100

        while not done and step < max_steps:
            # 生成action (传入完整history!)
            action = self.generate_next_action(instruction, obs, history, step)

            # Pure LLM直接使用LLM生成的action，不经过formatter
            # LLM已经生成了完整格式如 search[query] 或 click[item]
            # ActionFormatter会破坏这个格式，所以直接使用
            obs, reward, terminated, truncated, info = self.env.step(action)
            done = terminated or truncated
            total_reward += reward

            # 记录到history
            history.append({
                'step': step,
                'action': action,
                'observation': obs,
                'reward': reward
            })

            # 每10步打印一次
            if step % 10 == 0 or reward > 0:
                print(f"  Step {step}: {action[:50]} → Reward: {reward:.2f}")

            step += 1

        success = reward > 0

        print(f"\n{'✓ SUCCESS' if success else '✗ FAIL'} | Reward: {total_reward:.3f} | Steps: {step}")

        return {
            'episode': episode_num,
            'instruction': instruction,
            'success': success,
            'reward': total_reward,
            'steps': step,
            'history': history
        }

    def run_experiment(self, num_episodes: int = 100):
        """运行完整实验"""
        print("\n" + "="*80)
        print("  Running Pure LLM + Memory Baseline")
        print("="*80 + "\n")

        for i in range(num_episodes):
            # 获取任务
            instruction = self.env.get_instruction()

            # 运行episode
            result = self.run_episode(i + 1, instruction)
            self.results.append(result)

            # 每10个episode统计一次
            if (i + 1) % 10 == 0:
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

        # 保存结果
        self.save_results()
        self.print_final_stats()

    def save_results(self):
        """保存实验结果"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'experiments/results/exp23_pure_llm_memory_{timestamp}.json'

        with open(filename, 'w') as f:
            json.dump(self.results, f, indent=2)

        print(f"\n✓ Results saved to: {filename}")

    def print_final_stats(self):
        """打印最终统计"""
        total = len(self.results)
        success_count = sum(1 for r in self.results if r['success'])
        success_rate = success_count / total * 100

        avg_reward = np.mean([r['reward'] for r in self.results])
        avg_steps = np.mean([r['steps'] for r in self.results])

        success_results = [r for r in self.results if r['success']]
        fail_results = [r for r in self.results if not r['success']]

        print("\n" + "="*80)
        print("  EXPERIMENT #23 FINAL RESULTS")
        print("="*80 + "\n")

        print("Overall Performance:")
        print(f"  Total Episodes: {total}")
        print(f"  Success: {success_count}/{total} = {success_rate:.1f}%")
        print(f"  Avg Reward: {avg_reward:.3f}")
        print(f"  Avg Steps: {avg_steps:.1f}")

        if success_results:
            print(f"\nSuccess Episodes (n={len(success_results)}):")
            print(f"  Avg Reward: {np.mean([r['reward'] for r in success_results]):.3f}")
            print(f"  Avg Steps: {np.mean([r['steps'] for r in success_results]):.1f}")

        if fail_results:
            print(f"\nFail Episodes (n={len(fail_results)}):")
            print(f"  Avg Reward: {np.mean([r['reward'] for r in fail_results]):.3f}")
            print(f"  Avg Steps: {np.mean([r['steps'] for r in fail_results]):.1f}")

        print("\nComparison:")
        print(f"  Exp#21 (Pure LLM, no memory): Expected 15-25%")
        print(f"  Exp#23 (Pure LLM + Memory): {success_rate:.1f}%")
        print(f"  Improvement: {success_rate - 20:.1f}% (assuming Exp#21 = 20%)")

        print(f"\nComparison to Full System:")
        print(f"  Full System (Exp#12): 89.0% success")
        print(f"  Pure LLM + Memory: {success_rate:.1f}% success")
        print(f"  Gap: {89.0 - success_rate:.1f}%")

        print("\n" + "="*80)

        print("\n✓ Experiment #23 completed successfully!")
        print("  Next steps:")
        print("  1. Compare with Exp#21 results (no memory)")
        print("  2. Analyze which types of tasks benefit from memory")
        print("  3. Update paper with memory ablation study")


def main():
    """Main execution"""
    config_path = 'config/config.yaml'

    experiment = PureLLMWithMemoryExperiment(config_path)
    experiment.run_experiment(num_episodes=100)


if __name__ == '__main__':
    main()

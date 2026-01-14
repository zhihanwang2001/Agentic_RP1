"""
Experiment #24: Hierarchical LLM Baseline (Pure LLM Planning + Pure LLM Execution)

设计目的:
- 建立有意义的LLM-only baseline
- 证明hierarchical planning的价值
- 对比Pure LLM (Exp#24) vs Full System (Exp#10: 89%)

核心架构:
1. 顶层LLM (Strategic Planner):
   - 输入: 完整任务指令 + 环境观察
   - 输出: 分解的子目标序列 (subgoals)
   - 作用: 高层战略规划

2. 底层LLM (Tactical Executor):
   - 输入: 当前子目标 + 环境观察 + available actions
   - 输出: 具体WebShop action
   - 作用: 子目标执行

关键特点:
- ✅ Hierarchical planning (有层次规划)
- ✅ Subgoal decomposition (子目标拆分)
- ✅ Specialized LLMs (专门化LLM)
- ❌ No RL policy (无RL策略)
- ❌ No loop detection (无循环检测)
- ❌ No learned exploration (无学习性探索)

与Exp#21/23的区别:
- Exp#21: 单个LLM，每一步独立决策 (无hierarchical planning)
- Exp#23: 单个LLM + memory (无hierarchical planning)
- Exp#24: 顶层LLM规划 + 底层LLM执行 (真正的hierarchical LLM baseline)

预期成功率: 40-60% (高于Exp#21的0-20%, 但低于Full System的89%)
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
import re

# Add parent directory to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import components
from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner


class HierarchicalLLMExperiment:
    """
    Hierarchical LLM Baseline Experiment

    Two-level LLM architecture:
    1. Strategic LLM: Decompose task → subgoals
    2. Tactical LLM: Execute subgoal → actions
    """

    def __init__(self, config_path: str):
        """Initialize experiment"""
        # Load config
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.env = WebShopWrapper(self.config)
        self.llm_planner = LLMPlanner(self.config)

        print("\n" + "="*80)
        print("  EXPERIMENT #24: HIERARCHICAL LLM BASELINE")
        print("  Architecture: Strategic LLM (Planner) + Tactical LLM (Executor)")
        print("="*80)
        print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Episodes: 100")
        print("="*80 + "\n")

    def _strategic_llm_generate_subgoals(
        self,
        instruction: str,
        initial_obs: str
    ) -> List[Dict[str, Any]]:
        """
        Strategic LLM: 高层规划器

        输入: 完整任务 + 初始观察
        输出: 分解的子目标序列
        """
        # Use LLMPlanner's generate_subgoals method
        subgoals = self.llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=initial_obs[:1000],
            available_actions=['search', 'click', 'buy now', 'back'],
            context=""
        )

        print(f"\n[Strategic LLM] Generated {len(subgoals)} subgoals:")
        for i, sg in enumerate(subgoals[:5], 1):  # Show first 5
            print(f"  {i}. {sg['subgoal'][:80]}...")

        return subgoals

    def _tactical_llm_execute_subgoal(
        self,
        subgoal: Dict[str, Any],
        current_obs: str,
        available_actions: List[str],
        instruction: str,
        step: int
    ) -> str:
        """
        Tactical LLM: 底层执行器

        输入: 子目标 + 环境观察 + 可用actions
        输出: 具体WebShop action
        """
        # Extract products from available_actions
        import re
        products = [a for a in available_actions if re.match(r'^[Bb][0-9A-Za-z]{9}$', a)]
        other_clickables = [a for a in available_actions if a not in products and a != 'search']

        # Format products and clickables for prompt
        if products:
            products_text = "\n✅ Available Products on Current Page:\n" + "\n".join([f"  - {p}" for p in products[:20]])
        else:
            products_text = "\n❌ No products found (you are on search page or product detail page)"

        if other_clickables:
            clickables_text = "\n✅ Available Actions/Buttons:\n" + "\n".join([f"  - {c}" for c in other_clickables])
        else:
            clickables_text = ""

        # Truncate observation
        obs_truncated = current_obs[:1200] if len(current_obs) > 1200 else current_obs

        prompt = f"""You are a tactical AI shopping agent executing a specific subgoal on WebShop.

**CURRENT TASK**: {instruction}

**CURRENT SUBGOAL TO EXECUTE**:
{subgoal['subgoal']}

**CURRENT OBSERVATION (Step {step})**:
{obs_truncated}
{products_text}
{clickables_text}

**YOUR TASK**:
Generate ONE action to move towards completing the current subgoal.

**CRITICAL RULES**:
1. ALWAYS use product IDs from the "Available Products" list above
2. ALWAYS use button names from the "Available Actions/Buttons" list above
3. DON'T make up product IDs or buttons that aren't in the lists
4. Use WebShop format: search[query] or click[button/ASIN]

**ACTION FORMAT**:
- search[query] - Search for products (e.g., search[laptop computer])
- click[ASIN] - Click a product (e.g., click[B08XQWJX8P])
- click[button] - Click a button (e.g., click[buy now], click[< prev])

**OUTPUT FORMAT**:
Provide your response in this exact format:

Reasoning: [Explain how this action helps complete the subgoal]
Action: [action in correct WebShop format]
"""

        # Call LLM (Use Claude for Tactical LLM)
        try:
            # ✅ Use Claude API with hardcoded credentials (FIXED: base_url without /v1)
            import anthropic
            claude_client = anthropic.Anthropic(
                api_key='sk-yH4qHNYVp1kXGa8B97Ia2lysOVoyDaefq23bZOYNY21hlCin',
                base_url='https://tbnx.plus7.plus'
            )

            response = claude_client.messages.create(
                model="claude-3-7-sonnet-20250219",
                max_tokens=300,
                temperature=0.7,
                system="You are an expert shopping agent that executes subgoals precisely.",
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # ✅ Claude API response format: response.content[0].text
            response_text = response.content[0].text.strip()

            # Parse action from response
            action = self._parse_action_from_response(response_text)

            # DEBUG: Log first few actions
            if step <= 3:
                print(f"\n[Tactical LLM Step {step}] Subgoal: {subgoal['subgoal'][:60]}...")
                print(f"  Parsed Action: {action}")

            return action

        except Exception as e:
            print(f"\n[ERROR] Tactical LLM failed: {e}")
            # Fallback action
            return "search[product]"

    def _parse_action_from_response(self, response: str) -> str:
        """
        Parse action from LLM response

        Expected format:
        Reasoning: ...
        Action: search[query]
        """
        lines = response.split('\n')
        for line in lines:
            line_lower = line.lower().strip()
            if line_lower.startswith('action:'):
                action = line.split(':', 1)[1].strip()
                # ✅ DON'T strip brackets - WebShop needs them!
                return action

        # Fallback: try to find action-like pattern
        import re
        match = re.search(r'(search|click)\s*\[[^\]]+\]', response, re.IGNORECASE)
        if match:
            return match.group(0)

        # Last fallback
        return "search[product]"

    def _canonicalize_action(self, action: str, available_actions: List[str]) -> str:
        """
        Canonicalize action to match environment's expected format

        Fixes:
        1. Case-sensitivity: click[Next >] → click[next >]
        2. Whitespace normalization
        3. Match against available_actions
        """
        import re

        # Extract action type and parameter
        match = re.match(r'(search|click)\s*\[([^\]]+)\]', action, re.IGNORECASE)
        if not match:
            return action  # Return as-is if not parseable

        action_type = match.group(1).lower()
        param = match.group(2).strip()

        # For click actions, try to match against available_actions (case-insensitive)
        if action_type == 'click':
            param_lower = param.lower()

            # Try exact match first
            if param in available_actions:
                return f"click[{param}]"

            # Try case-insensitive match
            for avail in available_actions:
                if avail.lower() == param_lower:
                    return f"click[{avail}]"  # Use the correct case from available_actions

            # Try partial match (e.g., "next" matches "next >")
            for avail in available_actions:
                if param_lower in avail.lower() or avail.lower() in param_lower:
                    return f"click[{avail}]"

        # For search, just return normalized format
        return f"{action_type}[{param}]"

    def _validate_and_fix_action(
        self,
        action: str,
        available_actions: List[str],
        current_obs: str
    ) -> str:
        """
        Validate action and apply fixes for known issues

        Fixes:
        1. Prevent search on pages without search bar
        2. Canonicalize action format
        3. Validate against available_actions
        """
        import re

        # Step 1: Canonicalize action
        action = self._canonicalize_action(action, available_actions)

        # Step 2: Check if search is attempted on non-search page
        if action.lower().startswith('search['):
            # Check if search bar is available
            # In WebShop, search bar is available on search page
            # We can check available_actions for 'search'
            if 'search' not in available_actions:
                # No search bar available, replace with a valid action
                print(f"  [ACTION FIX] Search attempted on non-search page, replacing with click action")

                # Try to click on a product or navigation
                products = [a for a in available_actions if re.match(r'^[Bb][0-9A-Za-z]{9}$', a)]
                if products:
                    return f"click[{products[0]}]"
                elif 'back to search' in available_actions:
                    return "click[back to search]"
                else:
                    # Use first available clickable
                    clickables = [a for a in available_actions if a != 'search']
                    if clickables:
                        return f"click[{clickables[0]}]"

        return action

    def run_hierarchical_llm(self, num_episodes: int = 100):
        """
        Run Hierarchical LLM Baseline

        For each episode:
        1. Strategic LLM generates subgoals
        2. For each subgoal:
           a. Tactical LLM generates actions
           b. Execute actions until subgoal complete or timeout
        3. Continue until task complete or max steps
        """
        results = []

        for episode in range(1, num_episodes + 1):
            print(f"\n{'='*80}")
            print(f"EPISODE {episode}/{num_episodes}")
            print('='*80)

            # Reset environment
            obs, info = self.env.reset()
            instruction = info.get('instruction', 'Find and purchase a product')
            print(f"Task: {instruction}\n")

            # Step 1: Strategic LLM generates subgoals
            print("[PHASE 1] Strategic LLM: Generating subgoals...")
            subgoals = self._strategic_llm_generate_subgoals(instruction, str(obs))

            if not subgoals:
                print("⚠️ No subgoals generated, using fallback")
                subgoals = [
                    {'subgoal': 'Search for relevant products', 'action_type': 'search'},
                    {'subgoal': 'Select best matching product', 'action_type': 'click'},
                    {'subgoal': 'Purchase the product', 'action_type': 'buy'}
                ]

            # Step 2: Execute subgoals with Tactical LLM
            print(f"\n[PHASE 2] Tactical LLM: Executing {len(subgoals)} subgoals...")

            trajectory = []
            total_reward = 0
            done = False
            truncated = False
            max_steps = self.config['environment'].get('max_steps', 100)

            current_subgoal_idx = 0
            steps_on_current_subgoal = 0
            max_steps_per_subgoal = 15  # Limit steps per subgoal

            while not (done or truncated) and len(trajectory) < max_steps:
                # Get current subgoal
                if current_subgoal_idx < len(subgoals):
                    current_subgoal = subgoals[current_subgoal_idx]
                else:
                    # All subgoals exhausted, use fallback
                    current_subgoal = {
                        'subgoal': 'Complete checkout and purchase',
                        'action_type': 'checkout'
                    }

                # Get available actions from environment
                available_actions = self.env.get_available_actions()

                # Tactical LLM generates action for current subgoal
                action = self._tactical_llm_execute_subgoal(
                    subgoal=current_subgoal,
                    current_obs=str(obs),
                    available_actions=available_actions,
                    instruction=instruction,
                    step=len(trajectory)
                )

                # ✅ FIX: Validate and canonicalize action before execution
                action = self._validate_and_fix_action(
                    action=action,
                    available_actions=available_actions,
                    current_obs=str(obs)
                )

                # Execute action
                obs, reward, done, truncated, info = self.env.step(action)
                total_reward += reward

                trajectory.append({
                    'step': len(trajectory),
                    'subgoal': current_subgoal['subgoal'],
                    'action': action,
                    'reward': reward,
                    'done': done
                })

                steps_on_current_subgoal += 1

                # Check if should advance to next subgoal
                if steps_on_current_subgoal >= max_steps_per_subgoal:
                    print(f"  [Subgoal {current_subgoal_idx+1}] Timeout after {steps_on_current_subgoal} steps, advancing...")
                    current_subgoal_idx += 1
                    steps_on_current_subgoal = 0
                elif reward > 0.5:  # Significant positive reward
                    print(f"  [Subgoal {current_subgoal_idx+1}] ✓ Success (reward={reward:.2f}), advancing...")
                    current_subgoal_idx += 1
                    steps_on_current_subgoal = 0

            # Episode complete
            success = total_reward > 0.8
            result = {
                'episode': episode,
                'instruction': instruction,
                'success': success,
                'total_reward': total_reward,
                'steps': len(trajectory),
                'num_subgoals_generated': len(subgoals),
                'trajectory': trajectory[:10]  # Save first 10 steps
            }
            results.append(result)

            # Print episode summary
            status = "✓ SUCCESS" if success else "✗ FAIL"
            print(f"\n{'='*80}")
            print(f"{status} | Reward: {total_reward:.3f} | Steps: {len(trajectory)}")
            print(f"Episode {episode}/{num_episodes}")
            print('='*80)

            # Print running statistics every 10 episodes
            if episode % 10 == 0:
                successes = sum(1 for r in results if r['success'])
                success_rate = successes / len(results)
                avg_reward = np.mean([r['total_reward'] for r in results])
                avg_steps = np.mean([r['steps'] for r in results])

                print(f"\n📊 Running Statistics (After {episode} episodes):")
                print(f"  Success Rate: {success_rate*100:.1f}% ({successes}/{len(results)})")
                print(f"  Avg Reward: {avg_reward:.3f}")
                print(f"  Avg Steps: {avg_steps:.1f}\n")

        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_file = project_root / 'experiments' / 'results' / f'exp24_hierarchical_llm_{timestamp}.json'
        results_file.parent.mkdir(parents=True, exist_ok=True)

        with open(results_file, 'w') as f:
            json.dump({
                'experiment': 'exp24_hierarchical_llm',
                'description': 'Hierarchical LLM: Strategic LLM (Planner) + Tactical LLM (Executor)',
                'num_episodes': num_episodes,
                'results': results,
                'summary': {
                    'success_rate': sum(1 for r in results if r['success']) / len(results),
                    'avg_reward': np.mean([r['total_reward'] for r in results]),
                    'avg_steps': np.mean([r['steps'] for r in results]),
                    'total_successes': sum(1 for r in results if r['success']),
                    'total_failures': sum(1 for r in results if not r['success'])
                }
            }, f, indent=2)

        print(f"\n✅ Results saved to: {results_file}")

        # Print final summary
        successes = sum(1 for r in results if r['success'])
        success_rate = successes / len(results)
        avg_reward = np.mean([r['total_reward'] for r in results])
        avg_steps = np.mean([r['steps'] for r in results])

        print(f"\n{'='*80}")
        print("FINAL RESULTS - EXPERIMENT #24: HIERARCHICAL LLM BASELINE")
        print('='*80)
        print(f"Success Rate: {success_rate*100:.1f}% ({successes}/{num_episodes})")
        print(f"Avg Reward: {avg_reward:.3f}")
        print(f"Avg Steps: {avg_steps:.1f}")
        print('='*80 + "\n")

        return results


if __name__ == "__main__":
    config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'

    experiment = HierarchicalLLMExperiment(str(config_path))
    results = experiment.run_hierarchical_llm(num_episodes=100)

    print("\n✅ Experiment #24 Complete!")
    print(f"Results: {len(results)} episodes")
    print(f"Success Rate: {sum(1 for r in results if r['success']) / len(results) * 100:.1f}%")

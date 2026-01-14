"""
Experiment #26: Ablation Study - Random Fallback (Pure LLM Version)

设计目的:
- 测试Pure LLM的鲁棒性
- 当LLM调用失败或返回invalid action时，使用random fallback

核心架构:
- ✅ Hierarchical LLM: Strategic LLM + Tactical LLM (same as Exp#24)
- ✅ Subgoal Controller timeout detection (same as Exp#24)
- ❌ NO Semantic Mapping
- ❌ Random fallback when LLM fails (key difference!)

与Exp#24的区别:
- Exp#24: LLM failure → retry or simple fallback
- Exp#26: LLM failure → random action from available_actions

预期结果:
- Exp#24 (smart fallback): ~12%
- Exp#26 (random fallback): < 12% (random actions hurt performance)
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
import re

# Add parent directory to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import components
from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner


class Exp26RandomFallbackPureLLM:
    """
    Ablation: Random Fallback when LLM fails (Pure LLM Version)

    Key Difference from Exp#24:
    - When LLM call fails → random action
    - When LLM returns invalid action → random action
    """

    def __init__(self, config_path: str):
        """Initialize experiment"""
        # Load config
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.env = WebShopWrapper(self.config)
        self.llm_planner = LLMPlanner(self.config)

        # Track random fallback statistics
        self.random_fallback_count = 0
        self.total_actions = 0

        print("\n" + "="*80)
        print("  EXPERIMENT #26: ABLATION - Random Fallback (Pure LLM)")
        print("  Architecture: Hierarchical LLM + Random Fallback on Failure")
        print("="*80)
        print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Episodes: 100")
        print("  KEY DIFF: Random fallback when LLM fails!")
        print("="*80 + "\n")

    def _strategic_llm_generate_subgoals(
        self,
        instruction: str,
        initial_obs: str
    ) -> List[Dict[str, Any]]:
        """Strategic LLM: Generate subgoals"""
        subgoals = self.llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=initial_obs[:1000],
            available_actions=['search', 'click', 'buy now', 'back'],
            context=""
        )

        print(f"\n[Strategic LLM] Generated {len(subgoals)} subgoals:")
        for i, sg in enumerate(subgoals[:5], 1):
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
        Tactical LLM: Execute subgoal

        Returns action, or None if LLM fails (triggers random fallback)
        """
        # Extract products from available_actions
        products = [a for a in available_actions if re.match(r'^[Bb][0-9A-Za-z]{9}$', a)]
        other_clickables = [a for a in available_actions if a not in products and a != 'search']

        # Format products and clickables
        if products:
            products_text = "\n✅ Available Products:\n" + "\n".join([f"  - {p}" for p in products[:20]])
        else:
            products_text = "\n❌ No products (search page or product detail page)"

        if other_clickables:
            clickables_text = "\n✅ Available Actions:\n" + "\n".join([f"  - {c}" for c in other_clickables])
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
2. ALWAYS use button names from the "Available Actions" list above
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

        # Call LLM (Use Claude)
        try:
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

            response_text = response.content[0].text.strip()
            action = self._parse_action_from_response(response_text)

            # Validate action
            if not action or not self._is_valid_action(action):
                print(f"\n⚠️  [Step {step}] Invalid action from LLM: {action}")
                return None  # Trigger random fallback

            # DEBUG: Log first few actions
            if step <= 3:
                print(f"\n[Tactical LLM Step {step}] Subgoal: {subgoal['subgoal'][:60]}...")
                print(f"  Parsed Action: {action}")

            return action

        except Exception as e:
            print(f"\n[ERROR] Tactical LLM failed: {e}")
            return None  # Trigger random fallback

    def _is_valid_action(self, action: str) -> bool:
        """Check if action is valid"""
        if not action:
            return False
        # Check for search[...] or click[...] format
        return bool(re.match(r'^(search|click)\s*\[.+\]$', action, re.IGNORECASE))

    def _parse_action_from_response(self, response: str) -> str:
        """Parse action from LLM response"""
        lines = response.split('\n')
        for line in lines:
            line_lower = line.lower().strip()
            if line_lower.startswith('action:'):
                action = line.split(':', 1)[1].strip()
                return action

        # Fallback: try to find action-like pattern
        match = re.search(r'(search|click)\s*\[[^\]]+\]', response, re.IGNORECASE)
        if match:
            return match.group(0)

        # No valid action found
        return ""

    def _random_fallback_action(self, available_actions: List[str]) -> str:
        """
        Generate random action from available_actions

        Key difference from Exp#24: completely random!
        """
        if not available_actions:
            return "search[product]"

        self.random_fallback_count += 1

        # Randomly select from available actions
        action = random.choice(available_actions)

        # Format as WebShop action
        if action == 'search':
            return "search[product]"
        else:
            return f"click[{action}]"

    def run_experiment(self, num_episodes: int = 100):
        """
        Run Exp#26: Random Fallback

        KEY DIFFERENCE from Exp#24:
        - LLM failure → random action
        - Tests robustness of Pure LLM approach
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

            # Step 2: Execute subgoals with timeout detection
            print(f"\n[PHASE 2] Tactical LLM: Executing {len(subgoals)} subgoals...")
            print(f"⚠️  WARNING: Random fallback on LLM failure!")

            trajectory = []
            total_reward = 0
            done = False
            truncated = False
            max_steps = self.config['environment'].get('max_steps', 100)

            current_subgoal_idx = 0
            steps_on_current_subgoal = 0
            max_steps_per_subgoal = 15  # Same as Exp#24

            episode_random_fallbacks = 0

            while not (done or truncated) and len(trajectory) < max_steps:
                # Get current subgoal
                if current_subgoal_idx < len(subgoals):
                    current_subgoal = subgoals[current_subgoal_idx]
                else:
                    current_subgoal = {
                        'subgoal': 'Complete checkout and purchase',
                        'action_type': 'checkout'
                    }

                # Get available actions
                available_actions = self.env.get_available_actions()

                # Tactical LLM generates action
                action = self._tactical_llm_execute_subgoal(
                    subgoal=current_subgoal,
                    current_obs=str(obs),
                    available_actions=available_actions,
                    instruction=instruction,
                    step=len(trajectory)
                )

                # If LLM failed, use random fallback
                if action is None:
                    action = self._random_fallback_action(available_actions)
                    episode_random_fallbacks += 1
                    print(f"  🎲 [Step {len(trajectory)}] Random Fallback: {action}")

                self.total_actions += 1

                # Execute action
                obs, reward, done, truncated, info = self.env.step(action)
                total_reward += reward

                trajectory.append({
                    'step': len(trajectory),
                    'subgoal': current_subgoal['subgoal'],
                    'action': action,
                    'reward': reward,
                    'done': done,
                    'was_random_fallback': (action is None)
                })

                steps_on_current_subgoal += 1

                # Check timeout (same as Exp#24)
                if steps_on_current_subgoal >= max_steps_per_subgoal:
                    print(f"  [Subgoal {current_subgoal_idx+1}] Timeout after {steps_on_current_subgoal} steps, advancing...")
                    current_subgoal_idx += 1
                    steps_on_current_subgoal = 0
                elif reward > 0.5:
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
                'random_fallback_count': episode_random_fallbacks,
                'random_fallback_rate': episode_random_fallbacks / len(trajectory) * 100 if trajectory else 0,
                'trajectory': trajectory[:10]
            }
            results.append(result)

            # Print episode summary
            status = "✓ SUCCESS" if success else "✗ FAIL"
            fallback_pct = episode_random_fallbacks / len(trajectory) * 100 if trajectory else 0
            print(f"\n{'='*80}")
            print(f"{status} | Reward: {total_reward:.3f} | Steps: {len(trajectory)} | Random Fallback: {fallback_pct:.1f}%")
            print(f"Episode {episode}/{num_episodes}")
            print('='*80)

            # Print running statistics every 10 episodes
            if episode % 10 == 0:
                successes = sum(1 for r in results if r['success'])
                success_rate = successes / len(results)
                avg_reward = np.mean([r['total_reward'] for r in results])
                avg_steps = np.mean([r['steps'] for r in results])
                avg_fallback_rate = np.mean([r['random_fallback_rate'] for r in results])

                print(f"\n📊 Running Statistics (After {episode} episodes):")
                print(f"  Success Rate: {success_rate*100:.1f}% ({successes}/{len(results)})")
                print(f"  Avg Reward: {avg_reward:.3f}")
                print(f"  Avg Steps: {avg_steps:.1f}")
                print(f"  Avg Random Fallback Rate: {avg_fallback_rate:.1f}%\n")

        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_file = project_root / 'experiments' / 'results' / f'exp26_random_fallback_pure_llm_{timestamp}.json'
        results_file.parent.mkdir(parents=True, exist_ok=True)

        with open(results_file, 'w') as f:
            json.dump({
                'experiment': 'exp26_random_fallback_pure_llm',
                'description': 'Ablation: Random Fallback when LLM fails (Pure LLM)',
                'num_episodes': num_episodes,
                'results': results,
                'summary': {
                    'success_rate': sum(1 for r in results if r['success']) / len(results),
                    'avg_reward': np.mean([r['total_reward'] for r in results]),
                    'avg_steps': np.mean([r['steps'] for r in results]),
                    'total_successes': sum(1 for r in results if r['success']),
                    'total_failures': sum(1 for r in results if not r['success']),
                    'total_random_fallbacks': self.random_fallback_count,
                    'random_fallback_rate': self.random_fallback_count / self.total_actions * 100 if self.total_actions > 0 else 0
                }
            }, f, indent=2)

        print(f"\n✅ Results saved to: {results_file}")

        # Print final summary
        successes = sum(1 for r in results if r['success'])
        success_rate = successes / len(results)
        avg_reward = np.mean([r['total_reward'] for r in results])
        avg_steps = np.mean([r['steps'] for r in results])
        fallback_rate = self.random_fallback_count / self.total_actions * 100 if self.total_actions > 0 else 0

        print(f"\n{'='*80}")
        print("FINAL RESULTS - EXPERIMENT #26: Random Fallback")
        print('='*80)
        print(f"Success Rate: {success_rate*100:.1f}% ({successes}/{num_episodes})")
        print(f"Avg Reward: {avg_reward:.3f}")
        print(f"Avg Steps: {avg_steps:.1f}")
        print(f"Random Fallback Rate: {fallback_rate:.1f}%")
        print('='*80 + "\n")

        return results


if __name__ == "__main__":
    config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'

    experiment = Exp26RandomFallbackPureLLM(str(config_path))
    results = experiment.run_experiment(num_episodes=100)

    print("\n✅ Experiment #26 Complete!")
    print(f"Results: {len(results)} episodes")
    print(f"Success Rate: {sum(1 for r in results if r['success']) / len(results) * 100:.1f}%")

"""
Experiment #25 V4: State-Aware Auto-Advance with Stricter Limits (Pure LLM Hierarchical Baseline)

设计目的:
- 提供一个稳定的Pure LLM hierarchical baseline
- 使用state-aware auto-advance机制，避免excessive search actions
- 对比timeout-based (Exp#24) vs state-aware (Exp#25 V3) advancement

核心架构:
- ✅ Hierarchical LLM: Strategic LLM + Tactical LLM (same as Exp#24)
- ✅ Subgoal decomposition
- ✅ State-aware auto-advance (只在环境真正transition时才advance)
- ✅ Safety limits (最多10次auto-advance per episode)
- ❌ NO complex Subgoal Controller
- ❌ NO RL policy

关键改进 (V4 vs V3):
1. Stricter safety limit: max_auto_advances = 3 (was 10)
2. More specific fallback subgoal: "Click on a product..." (was "Try different actions...")
3. Prevents excessive search actions when subgoals exhausted

Previous versions:
- V3: max_auto_advances=10, vague fallback → hit limit in 10 steps
- V2: Auto-advance after ANY search → 44% of actions were searches
- V1: No auto-advance → infinite loops

预期结果:
- Exp#24 (timeout-based): ~12%
- Exp#25 V4 (state-aware + strict limits): 10-15%
- Exp#15 (Full System): 88%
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


class Exp25NoControllerPureLLM:
    """
    Ablation: w/o Subgoal Controller (Pure LLM Version)

    Key Difference from Exp#24:
    - NO timeout detection (max_steps_per_subgoal)
    - Only advances subgoal when reward > 0.5
    - May get stuck on difficult subgoals
    """

    def __init__(self, config_path: str):
        """Initialize experiment"""
        # Load config
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.env = WebShopWrapper(self.config)
        self.llm_planner = LLMPlanner(self.config)

        print("\n" + "="*80)
        print("  EXPERIMENT #25 V3: STATE-AWARE AUTO-ADVANCE (Pure LLM Hierarchical)")
        print("  Architecture: Strategic LLM + Tactical LLM + State-Aware Advancement")
        print("="*80)
        print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Episodes: 100")
        print("  KEY FEATURES:")
        print("    - State-aware auto-advance (only on successful search)")
        print("    - Safety limits (max 10 auto-advances per episode)")
        print("    - Full step logging (not just first 3 steps)")
        print("    - Better fallback subgoal")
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
        """Tactical LLM: Execute subgoal"""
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

        prompt = f"""You are a tactical AI shopping agent on WebShop e-commerce platform.

**TASK**: {instruction}
**SUBGOAL**: {subgoal['subgoal']}

**OBSERVATION**:
{obs_truncated}
{products_text}
{clickables_text}

**CRITICAL INSTRUCTIONS**:
1. When you see Available Products (B0XXXXXXX), you MUST click on one to view details
2. DON'T repeat search when products are shown - click a product instead!
3. Use ONLY IDs/buttons from the lists above

**FEW-SHOT EXAMPLE**:
Observation: [search results with: b09nnmv9ln, b098b8kgmb]
✓ Good Action: click[b09nnmv9ln]
✗ Bad Action: search[orange pants] (already have results!)

**ACTION FORMAT**:
- search[keywords] - Only on search page
- click[B0XXXXXXX] - Click product to view
- click[buy now] - Purchase product

**OUTPUT**:
Reasoning: [Why this action?]
Action: [single action]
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

            # V3: Log ALL steps (not just first 3)
            # Only suppress logging every 10th step to reduce log size
            if step % 10 == 0 or step < 5:
                print(f"\n[Tactical LLM Step {step}] Subgoal: {subgoal['subgoal'][:60]}...")
                print(f"  Parsed Action: {action}")

            return action

        except Exception as e:
            print(f"\n[ERROR] Tactical LLM failed: {e}")
            return "search[product]"

    def _parse_action_from_response(self, response: str) -> str:
        """Parse action from LLM response with auto-fix"""
        lines = response.split('\n')
        for line in lines:
            line_lower = line.lower().strip()
            if line_lower.startswith('action:'):
                action = line.split(':', 1)[1].strip()
                # Auto-fix malformed actions
                return self._fix_malformed_action(action)

        # Fallback: try to find action-like pattern
        match = re.search(r'(search|click)\s*\[[^\]]+\]', response, re.IGNORECASE)
        if match:
            return match.group(0)

        # Last fallback
        return "search[product]"

    def _fix_malformed_action(self, action: str) -> str:
        """Auto-fix common malformed actions"""
        action = action.strip()

        # Already valid format
        if re.match(r'^(search|click)\s*\[.+\]$', action, re.IGNORECASE):
            return action

        # Fix: "back to search" → "click[back to search]"
        if action.lower() in ['back to search', 'back', 'go back']:
            return 'click[back to search]'

        # Fix: "next" or "next >" → "click[next >]"
        if action.lower() in ['next', 'next >', 'next page']:
            return 'click[next >]'

        # Fix: "buy now" → "click[buy now]"
        if action.lower() in ['buy now', 'buy', 'purchase']:
            return 'click[buy now]'

        # Fix: product ID without click → "click[B0XXXXXXX]"
        if re.match(r'^[Bb][0-9A-Za-z]{9}$', action):
            return f'click[{action}]'

        # Fix: bare search query → "search[query]"
        if not action.startswith('click') and not action.startswith('search'):
            return f'search[{action}]'

        # Return as-is if we can't fix
        return action

    def run_experiment(self, num_episodes: int = 100):
        """
        Run Exp#25: w/o Subgoal Controller

        KEY DIFFERENCE from Exp#24:
        - NO max_steps_per_subgoal timeout
        - Only advances when reward > 0.5
        - May get stuck on subgoals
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

            # Step 2: Execute subgoals WITH simple reward-based advancement
            print(f"\n[PHASE 2] Tactical LLM: Executing {len(subgoals)} subgoals...")
            print(f"✓ Using reward-based subgoal advancement (NO timeout)")

            trajectory = []
            total_reward = 0
            done = False
            truncated = False
            max_steps = self.config['environment'].get('max_steps', 100)

            current_subgoal_idx = 0
            steps_on_current_subgoal = 0
            max_steps_per_subgoal = 20  # Timeout fallback
            auto_advance_count = 0  # V4: Track auto-advances for safety
            max_auto_advances = 3  # V4: Stricter safety limit (was 10)

            while not (done or truncated) and len(trajectory) < max_steps:
                # Get current subgoal
                if current_subgoal_idx < len(subgoals):
                    current_subgoal = subgoals[current_subgoal_idx]
                else:
                    # V4: More specific fallback subgoal to avoid excessive searches
                    current_subgoal = {
                        'subgoal': 'Click on a product to view its details, then click buy now if it matches criteria',
                        'action_type': 'click_product'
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

                # V3: State-Aware Auto-Advance Logic
                should_advance = False
                advance_reason = ""

                if action.startswith('search[') and auto_advance_count < max_auto_advances:
                    # Check if search was successful (products appeared)
                    next_available_actions = self.env.get_available_actions()
                    products = [a for a in next_available_actions if re.match(r'^[Bb][0-9A-Za-z]{9}$', a)]

                    if products:
                        should_advance = True
                        advance_reason = f"search_successful ({len(products)} products)"
                        auto_advance_count += 1
                    else:
                        advance_reason = "search_no_products (staying on subgoal)"
                        print(f"  [Subgoal {current_subgoal_idx+1}] ⚠️  Search executed but no products, continuing...")

                elif reward > 0.5:  # Significant positive reward
                    should_advance = True
                    advance_reason = f"positive_reward ({reward:.2f})"

                elif steps_on_current_subgoal >= max_steps_per_subgoal:
                    should_advance = True
                    advance_reason = f"timeout ({steps_on_current_subgoal} steps)"

                # Execute advancement if needed
                if should_advance:
                    print(f"  [Subgoal {current_subgoal_idx+1}] ✓ Advancing: {advance_reason}")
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
                'max_steps_on_single_subgoal': max(
                    [sum(1 for t in trajectory if t['subgoal'] == sg['subgoal']) for sg in subgoals]
                ) if subgoals else 0,
                'trajectory': trajectory[:10]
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
        results_file = project_root / 'experiments' / 'results' / f'exp25_no_controller_pure_llm_{timestamp}.json'
        results_file.parent.mkdir(parents=True, exist_ok=True)

        with open(results_file, 'w') as f:
            json.dump({
                'experiment': 'exp25_no_subgoal_controller_pure_llm',
                'description': 'Ablation: w/o Subgoal Controller (Pure LLM, NO timeout detection)',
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
        print("FINAL RESULTS - EXPERIMENT #25: w/o Subgoal Controller")
        print('='*80)
        print(f"Success Rate: {success_rate*100:.1f}% ({successes}/{num_episodes})")
        print(f"Avg Reward: {avg_reward:.3f}")
        print(f"Avg Steps: {avg_steps:.1f}")
        print('='*80 + "\n")

        return results


if __name__ == "__main__":
    config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'

    experiment = Exp25NoControllerPureLLM(str(config_path))
    results = experiment.run_experiment(num_episodes=100)

    print("\n✅ Experiment #25 Complete!")
    print(f"Results: {len(results)} episodes")
    print(f"Success Rate: {sum(1 for r in results if r['success']) / len(results) * 100:.1f}%")

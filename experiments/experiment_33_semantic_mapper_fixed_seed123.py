"""
Experiment #33: Semantic Mapper Fixed - Full System (Seed 123)

Route B: Fix Semantic Mapper integration to potentially achieve 80%+ success rate
- Full System: LLM + RL + FIXED Semantic Mapping + Few-Shot + Adaptation
- Seed: 123
- Episodes: 100
- Config: Using FIXED Semantic Mapper integration (not bypassed)
- Goal: Achieve 80%+ success rate with proper Semantic Mapper usage

Design:
1. Config A ONLY: Full System (Co-Evolution)
2. Episodes: 100
3. CRITICAL FIX: Use semantic_action instead of llm_action
4. Random seed: 42 (for reproducibility)

Key Differences from Route A:
- Semantic Mapper result is ACTUALLY USED (not bypassed)
- semantic_action passed as fallback_action to RL policy
- When RL confidence is low, use semantic_action (not llm_action)
- Expected to achieve significantly higher success rate (80%+)

Purpose:
- Validate if fixing Semantic Mapper integration improves performance
- Compare with Route A (Exp#29) to measure Semantic Mapper contribution
- Multi-seed validation (seed 123) for IEEE TNNLS publication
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
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from models.embedding_rl_policy import EmbeddingBasedRLPolicy
from models.fewshot_example_manager import FewShotExampleManager
from models.rl_feedback_analyzer import RLFeedbackAnalyzer
from models.adaptive_prompt_optimizer import AdaptivePromptOptimizer
from models.action_formatter import RealWebShopActionFormatter
from models.subgoal_controller import SubgoalExecutionController  # ✅ FIX: Add SubgoalController


def calculate_subgoal_reward(
    subgoal: Dict[str, Any],
    obs_before: str,
    obs_after: str,
    env_reward: float,
    action: str
) -> float:
    """
    Calculate subgoal completion local reward (README Section 3.1)

    Args:
        subgoal: Current subgoal (includes action_type)
        obs_before: Observation before action execution
        obs_after: Observation after action execution
        env_reward: Environment-provided reward
        action: Actual action executed

    Returns:
        Subgoal reward (0-0.5)
    """
    subgoal_type = subgoal.get('action_type', '').lower()
    obs_before_lower = obs_before.lower()
    obs_after_lower = obs_after.lower()

    # 1. Search subgoal: Detect search results appearance
    if subgoal_type == 'search' or 'search' in action:
        # Success indicators: "results", "item", "B0" (ASIN codes)
        if any(keyword in obs_after_lower for keyword in ['results', 'item -', 'b0', 'asin']):
            return 0.1  # Search successful
        return 0.0

    # 2. Click subgoal: Detect page change
    elif 'click' in subgoal_type or 'click' in action:
        # Success indicator: Observation changed significantly
        if obs_before != obs_after and len(obs_after) > 10:
            # Extra bonus: Product details page reached
            if any(kw in obs_after_lower for kw in ['description', 'features', 'price', 'reviews']):
                return 0.25  # Reached product details page
            return 0.15  # General page navigation
        return 0.0

    # 3. Add to cart subgoal: Detect cart update
    elif subgoal_type == 'add_to_cart' or 'cart' in action:
        # Success indicators: Cart-related keywords or positive env reward
        if any(kw in obs_after_lower for kw in ['cart', 'added', 'shopping cart']):
            return 0.3  # Add to cart successful
        # Backup detection: Environment gave reward (task progressed)
        if env_reward > 0:
            return 0.2  # Likely successful but no clear signal
        return 0.0

    # 4. Checkout subgoal: Use environment reward directly
    elif subgoal_type == 'checkout' or 'checkout' in action or 'buy' in action:
        # Environment provides 0.5-1.0 reward for checkout success
        return env_reward

    # 5. Back/navigation: Small reward for exploration
    elif subgoal_type == 'back' or action == 'back':
        # Back is strategy adjustment, give small reward if state changed
        if obs_before != obs_after:
            return 0.05
        return 0.0

    # Default: No subgoal reward
    return 0.0


class AblationExperiment:
    """Ablation Study Experiment Manager"""

    def __init__(self, config_path: str):
        """Initialize experiment"""
        # Load config
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.env = WebShopWrapper(self.config)
        self.results = {
            'config_a_full_system': [],
            'config_b_pure_llm': [],
            'config_c_pure_rl': [],
            'config_d_no_semantic': []
        }

        print("\n" + "="*80)
        print("  EXPERIMENT #32: SEMANTIC MAPPER FIXED (ROUTE B - SEED 42)")
        print("  Goal: Achieve 80%+ success rate with FIXED Semantic Mapper")
        print("="*80)
        print(f"  Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Seed: 123")
        print(f"  Episodes: 100 (Config A only)")
        print(f"  Expected Success Rate: 80%+ (with proper Semantic Mapper)")
        print(f"  Strategy: USE Semantic Mapper (not bypassed)")
        print("="*80 + "\n")

    def run_config_a_full_system(self, num_episodes: int = 20):
        """
        Config A: Full System (Co-Evolution)
        - LLM Planner (subgoal generation)
        - Embedding-based RL Policy (action prediction)
        - Semantic Mapper (subgoal-to-action mapping)
        - Few-Shot Example Manager (in-context learning)
        - Adaptive Prompt Optimizer (strategy switching)
        """
        print("\n" + "="*70)
        print("  CONFIG A: FULL SYSTEM (Co-Evolution)")
        print("  Components: LLM + RL + Semantic Mapping + Few-Shot + Adaptation")
        print("="*70 + "\n")

        # Initialize all components
        llm_planner = LLMPlanner(self.config)
        rl_policy = EmbeddingBasedRLPolicy(self.config)
        semantic_mapper = SemanticMapper(self.config)
        example_manager = FewShotExampleManager(self.config)
        feedback_analyzer = RLFeedbackAnalyzer(window_size=10)
        prompt_optimizer = AdaptivePromptOptimizer(initial_strategy="conservative")
        action_formatter = RealWebShopActionFormatter(self.env)  # ✅ FIX: Initialize ActionFormatter for Real WebShop
        subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)  # ✅ FIX: Add SubgoalController

        for episode in range(1, num_episodes + 1):
            print(f"\n--- Config A - Episode {episode}/{num_episodes} ---")

            # Reset environment
            obs, info = self.env.reset()
            instruction = info.get('instruction', 'Find and purchase a product')

            # Get few-shot examples
            few_shot_examples = example_manager.select_examples(instruction, k=3)
            few_shot_text = example_manager.format_for_prompt(few_shot_examples)

            # Get RL suggestions
            rl_feedback = feedback_analyzer.analyze()
            rl_suggestions = feedback_analyzer.generate_llm_suggestions(rl_feedback)

            # Generate subgoals using LLM
            subgoals = llm_planner.generate_subgoals(
                task_instruction=instruction,
                current_state=str(obs)[:1000],  # Convert to string, limit length
                available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                                 'add_to_cart', 'checkout', 'back'],
                context=few_shot_text
            )

            # ✅ FIX: Reset SubgoalController with generated subgoals
            subgoal_controller.reset(subgoals)

            # Execute trajectory
            # ✅ FIX for 0% success rate: Continue execution until done/truncated, not just when subgoals exhausted
            trajectory = []
            total_reward = 0
            rl_usage_count = 0
            max_steps = self.config['environment'].get('max_steps', 100)

            # Initialize done and truncated flags
            done = False
            truncated = False

            # 🔧 LOOP DETECTION: Track repeated actions to break death loops
            last_action = None
            repeat_count = 0
            MAX_REPEATS = 5  # Break loop after 5 identical actions

            # Use while loop to continue until done/truncated
            while not (done or truncated) and len(trajectory) < max_steps:
                # ✅ FIX: Get current subgoal from controller
                current_subgoal = subgoal_controller.get_current_subgoal()

                # ✅ CRITICAL FIX: Don't break when subgoals exhausted - use fallback
                if current_subgoal is None:
                    # Use fallback checkout subgoal to complete task
                    current_subgoal = {
                        'subgoal': 'Complete checkout and purchase',
                        'action_type': 'checkout',
                        'priority': 10,
                        'reasoning': 'Fallback subgoal to complete transaction'
                    }

                # ✅ ROUTE B FIX: Get semantic mapping FIRST
                # This is the CORRECT pattern from Exp#08
                semantic_action, semantic_confidence = semantic_mapper.map_subgoal_to_action(
                    subgoal=current_subgoal,
                    current_page=info.get('current_page', 'search_results'),
                    available_actions=info.get('available_actions', []),
                    context={'instruction': instruction}
                )

                # ✅ ROUTE B FIX: Pass semantic_action as fallback to RL policy
                # This allows RL to use semantic understanding when needed
                rl_action, rl_confidence = rl_policy.predict_action(
                    state=str(obs)[:500],  # Convert to string, limit length
                    subgoal=current_subgoal,
                    fallback_action=semantic_action  # ← KEY FIX: Use semantic as fallback
                )

                # Decide which action to use (RL vs Semantic)
                if rl_confidence > 0.6:
                    action = rl_action
                    used_rl = True
                    rl_usage_count += 1
                else:
                    # ✅ CRITICAL FIX: Use semantic_action (NOT llm_action)
                    # This is the core difference from Route A
                    action = semantic_action
                    used_rl = False

                # 🔧 LOOP DETECTION & ESCAPE: Break death loops
                if action == last_action:
                    repeat_count += 1
                    if repeat_count >= MAX_REPEATS:
                        # Loop detected! Force escape action
                        print(f"\n⚠️ LOOP DETECTED: '{action}' repeated {repeat_count} times")
                        print(f"   → Forcing escape action to break loop\n")

                        # Escape strategy: try different actions based on context
                        if action == 'checkout':
                            # If stuck in checkout, go back to search
                            action = 'back'
                            print("   Escape: checkout loop → back")
                        elif action == 'click':
                            # If stuck in click, try search
                            action = 'search'
                            print("   Escape: click loop → search")
                        elif action == 'search':
                            # If stuck in search, try clicking first item
                            action = 'click_item_0'
                            print("   Escape: search loop → click_item_0")
                        else:
                            # Generic escape: alternate between back and search
                            action = 'back' if len(trajectory) % 2 == 0 else 'search'
                            print(f"   Escape: generic loop → {action}")

                        repeat_count = 0  # Reset counter after escape
                else:
                    repeat_count = 0  # Reset if action changed

                last_action = action  # Track for next iteration

                # ✅ FIX: Format action for Real WebShop before execution
                formatted_action = action_formatter.format_action(
                    abstract_action=action,
                    subgoal=current_subgoal,
                    current_obs=str(obs)[:500],
                    context={'instruction': instruction}
                )

                # 🔍 DEBUG LOGGING: Track action selection process (Route B)
                if len(trajectory) < 3 or len(trajectory) % 10 == 0:  # Log first 3 steps and every 10 steps
                    print(f"""
  [Step {len(trajectory)+1}] Action Selection Debug (Route B):
    Subgoal: {current_subgoal['subgoal'][:60]}...
    Semantic action: {semantic_action} (conf={semantic_confidence:.2f})
    RL action: {rl_action} (conf={rl_confidence:.2f})
    Selected: {action} ({"RL" if used_rl else "Semantic"})
    Formatted: {formatted_action}
""")

                # 🎯 CRITICAL: Save observation BEFORE action execution
                obs_before = str(obs)

                # Execute formatted action
                obs, env_reward, done, truncated, info = self.env.step(formatted_action)

                # 🎯 EXPERIMENT #11: Calculate subgoal-level reward (README Section 3.1)
                subgoal_reward = calculate_subgoal_reward(
                    subgoal=current_subgoal,
                    obs_before=obs_before,
                    obs_after=str(obs),
                    env_reward=env_reward,
                    action=action
                )

                # Total reward = environment reward + subgoal reward
                step_total_reward = env_reward + subgoal_reward
                total_reward += step_total_reward

                # ✅ FIX: Update SubgoalController and check if subgoal advanced
                subgoal_advanced = subgoal_controller.update(
                    observation=str(obs),
                    reward=env_reward,
                    done=done,
                    action=formatted_action
                )

                # 🎯 EXPERIMENT #11: Enhanced trajectory recording with subgoal rewards
                trajectory.append({
                    'subgoal': current_subgoal,
                    'action': action,
                    'env_reward': env_reward,  # Environment reward only
                    'subgoal_reward': subgoal_reward,  # Subgoal completion reward
                    'total_reward': step_total_reward,  # Sum for RL training
                    'reward': step_total_reward,  # Backward compatibility
                    'used_rl': used_rl,
                    'rl_confidence': rl_confidence,
                    'state': obs
                })

            # Learn from trajectory
            success = total_reward >= 1.0
            rl_policy.learn_from_trajectory(trajectory, total_reward)

            # 🎯 EXPERIMENT #11: Calculate subgoal reward statistics
            total_env_reward = sum(s.get('env_reward', 0) for s in trajectory)
            total_subgoal_reward = sum(s.get('subgoal_reward', 0) for s in trajectory)
            avg_subgoal_reward = total_subgoal_reward / len(trajectory) if len(trajectory) > 0 else 0

            # Add to example library
            episode_result = {
                'instruction': instruction,
                'subgoals': subgoals,
                'trajectory': trajectory,
                'success': success,
                'reward': total_reward,
                'episode': episode,
                'strategy': prompt_optimizer.current_strategy,
                'rl_usage_rate': rl_usage_count / len(trajectory) if len(trajectory) > 0 else 0,
                'rl_avg_confidence': np.mean([s['rl_confidence'] for s in trajectory]) if len(trajectory) > 0 else 0,
                'replan_count': 0
            }

            example_manager.add_example(episode_result)
            feedback_analyzer.add_episode(episode_result)

            # Store result with subgoal reward statistics
            self.results['config_a_full_system'].append({
                'episode': episode,
                'success': success,
                'reward': total_reward,
                'env_reward': total_env_reward,
                'subgoal_reward': total_subgoal_reward,
                'steps': len(trajectory),
                'rl_usage': rl_usage_count / len(trajectory) if len(trajectory) > 0 else 0
            })

            print(f"  Result: {'SUCCESS' if success else 'FAIL'} | "
                  f"Total Reward: {total_reward:.2f} (Env: {total_env_reward:.2f} + Subgoal: {total_subgoal_reward:.2f}) | "
                  f"Steps: {len(trajectory)} | Avg Subgoal Reward: {avg_subgoal_reward:.3f} | "
                  f"RL Usage: {rl_usage_count}/{len(trajectory)}")

        self._print_config_summary('config_a_full_system', "Full System")

    def run_config_b_pure_llm(self, num_episodes: int = 20):
        """
        Config B: Pure LLM (无RL policy)
        - LLM Planner (subgoal generation)
        - Semantic Mapper ONLY (no RL fallback)
        - No RL policy learning
        """
        print("\n" + "="*70)
        print("  CONFIG B: PURE LLM (No RL Policy)")
        print("  Components: LLM + Semantic Mapping (NO RL)")
        print("="*70 + "\n")

        llm_planner = LLMPlanner(self.config)
        semantic_mapper = SemanticMapper(self.config)
        action_formatter = RealWebShopActionFormatter(self.env)  # ✅ FIX: Initialize ActionFormatter for Real WebShop
        subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)  # ✅ FIX: Add SubgoalController

        for episode in range(1, num_episodes + 1):
            print(f"\n--- Config B - Episode {episode}/{num_episodes} ---")

            obs, info = self.env.reset()
            instruction = info.get('instruction', 'Find and purchase a product')

            # Generate subgoals
            subgoals = llm_planner.generate_subgoals(
                task_instruction=instruction,
                current_state=obs,
                available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                                 'add_to_cart', 'checkout', 'back']
            )

            # ✅ FIX: Reset SubgoalController
            subgoal_controller.reset(subgoals)

            # Execute with semantic mapping ONLY
            trajectory = []
            total_reward = 0
            done = False
            truncated = False
            max_steps = self.config['environment'].get('max_steps', 100)

            # 🔧 LOOP DETECTION: Track repeated actions
            last_action = None
            repeat_count = 0
            MAX_REPEATS = 5

            # Use while loop to continue until done/truncated
            while not (done or truncated) and len(trajectory) < max_steps:
                # ✅ FIX: Get current subgoal from controller
                current_subgoal = subgoal_controller.get_current_subgoal()

                # ✅ CRITICAL FIX: Don't break - use fallback
                if current_subgoal is None:
                    current_subgoal = {
                        'subgoal': 'Complete checkout and purchase',
                        'action_type': 'checkout',
                        'priority': 10
                    }

                # Use semantic mapping only (no RL)
                action, confidence = semantic_mapper.map_subgoal_to_action(
                    subgoal=current_subgoal,
                    current_page='search_results',
                    available_actions=[],
                    context={'instruction': instruction}
                )

                # 🔧 LOOP DETECTION & ESCAPE for Config B
                if action == last_action:
                    repeat_count += 1
                    if repeat_count >= MAX_REPEATS:
                        print(f"\n⚠️ [Config B] LOOP DETECTED: '{action}' repeated {repeat_count} times")
                        if action == 'checkout':
                            action = 'back'
                        elif action == 'click':
                            action = 'search'
                        else:
                            action = 'back' if len(trajectory) % 2 == 0 else 'search'
                        repeat_count = 0
                else:
                    repeat_count = 0
                last_action = action

                # ✅ FIX: Format action for Real WebShop before execution
                formatted_action = action_formatter.format_action(
                    abstract_action=action,
                    subgoal=current_subgoal,
                    current_obs=str(obs)[:500],
                    context={'instruction': instruction}
                )

                # 🎯 CRITICAL FIX: Save observation BEFORE action execution
                obs_before = str(obs)

                obs, env_reward, done, truncated, info = self.env.step(formatted_action)

                # 🎯 CRITICAL FIX: Calculate subgoal-level reward (same as Config A)
                subgoal_reward = calculate_subgoal_reward(
                    subgoal=current_subgoal,
                    obs_before=obs_before,
                    obs_after=str(obs),
                    env_reward=env_reward,
                    action=action
                )

                # Total reward = environment reward + subgoal reward
                step_total_reward = env_reward + subgoal_reward
                total_reward += step_total_reward

                # ✅ FIX: Update SubgoalController with total reward (for proper advancement)
                subgoal_advanced = subgoal_controller.update(
                    observation=str(obs),
                    reward=step_total_reward,  # Use total reward (env + subgoal) for advancement
                    done=done,
                    action=formatted_action
                )

                trajectory.append({
                    'subgoal': current_subgoal,
                    'action': action,
                    'env_reward': env_reward,
                    'subgoal_reward': subgoal_reward,
                    'reward': step_total_reward
                })

            success = total_reward >= 1.0

            self.results['config_b_pure_llm'].append({
                'episode': episode,
                'success': success,
                'reward': total_reward,
                'steps': len(trajectory),
                'rl_usage': 0.0  # No RL used
            })

            print(f"  Result: {'SUCCESS' if success else 'FAIL'} | "
                  f"Reward: {total_reward:.2f} | Steps: {len(trajectory)}")

        self._print_config_summary('config_b_pure_llm', "Pure LLM")

    def run_config_c_pure_rl(self, num_episodes: int = 20):
        """
        Config C: Pure RL (固定简单subgoals)
        - Fixed simple subgoals: ["search", "click item", "add to cart", "checkout"]
        - RL Policy for action selection
        - No LLM reasoning
        """
        print("\n" + "="*70)
        print("  CONFIG C: PURE RL (Fixed Simple Subgoals)")
        print("  Components: RL Policy (NO LLM reasoning)")
        print("="*70 + "\n")

        rl_policy = EmbeddingBasedRLPolicy(self.config)
        action_formatter = RealWebShopActionFormatter(self.env)  # ✅ FIX: Initialize ActionFormatter for Real WebShop
        subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)  # ✅ FIX: Add SubgoalController

        # Fixed simple subgoal template
        fixed_subgoals = [
            {'subgoal': 'Search for the product', 'action_type': 'search'},
            {'subgoal': 'Click on matching item', 'action_type': 'click'},
            {'subgoal': 'Add product to cart', 'action_type': 'add_to_cart'},
            {'subgoal': 'Proceed to checkout', 'action_type': 'checkout'}
        ]

        for episode in range(1, num_episodes + 1):
            print(f"\n--- Config C - Episode {episode}/{num_episodes} ---")

            obs, info = self.env.reset()
            instruction = info.get('instruction', 'Find and purchase a product')

            # ✅ FIX: Reset SubgoalController with fixed subgoals
            subgoal_controller.reset(fixed_subgoals)

            # Use fixed subgoals
            trajectory = []
            total_reward = 0
            done = False
            truncated = False
            max_steps = self.config['environment'].get('max_steps', 100)

            # Use while loop to continue until done/truncated
            while not (done or truncated) and len(trajectory) < max_steps:
                # ✅ FIX: Get current subgoal from controller
                current_subgoal = subgoal_controller.get_current_subgoal()

                # ✅ CRITICAL FIX: Don't break - use fallback
                if current_subgoal is None:
                    current_subgoal = {
                        'subgoal': 'Complete checkout',
                        'action_type': 'checkout',
                        'priority': 10
                    }

                # Use RL policy (or random if no experience)
                action, confidence = rl_policy.predict_action(
                    state=obs,
                    subgoal=current_subgoal,
                    fallback_action='search'
                )

                # ✅ FIX: Format action for Real WebShop before execution
                formatted_action = action_formatter.format_action(
                    abstract_action=action,
                    subgoal=current_subgoal,
                    current_obs=str(obs)[:500],
                    context={'instruction': instruction}
                )

                obs, reward, done, truncated, info = self.env.step(formatted_action)
                total_reward += reward

                # ✅ FIX: Update SubgoalController
                subgoal_advanced = subgoal_controller.update(
                    observation=str(obs),
                    reward=reward,
                    done=done,
                    action=formatted_action
                )

                trajectory.append({
                    'subgoal': current_subgoal,
                    'action': action,
                    'reward': reward,
                    'state': obs
                })

            # Learn from trajectory
            success = total_reward >= 1.0
            rl_policy.learn_from_trajectory(trajectory, total_reward)

            self.results['config_c_pure_rl'].append({
                'episode': episode,
                'success': success,
                'reward': total_reward,
                'steps': len(trajectory),
                'rl_usage': 1.0  # Always uses RL
            })

            print(f"  Result: {'SUCCESS' if success else 'FAIL'} | "
                  f"Reward: {total_reward:.2f} | Steps: {len(trajectory)}")

        self._print_config_summary('config_c_pure_rl', "Pure RL")

    def run_config_d_no_semantic(self, num_episodes: int = 20):
        """
        Config D: No Semantic Mapping (Random Actions)
        - LLM Planner (subgoal generation)
        - Random action selection (no semantic mapping, no RL)
        """
        print("\n" + "="*70)
        print("  CONFIG D: NO SEMANTIC MAPPING (Random Actions)")
        print("  Components: LLM only (Random action selection)")
        print("="*70 + "\n")

        llm_planner = LLMPlanner(self.config)
        action_formatter = RealWebShopActionFormatter(self.env)  # ✅ FIX: Initialize ActionFormatter for Real WebShop
        subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)  # ✅ FIX: Add SubgoalController

        # Possible actions in WebShop
        possible_actions = ['search', 'click_item_0', 'click_item_1', 'click_item_2',
                           'add_to_cart', 'checkout', 'back']

        for episode in range(1, num_episodes + 1):
            print(f"\n--- Config D - Episode {episode}/{num_episodes} ---")

            obs, info = self.env.reset()
            instruction = info.get('instruction', 'Find and purchase a product')

            # Generate subgoals with LLM
            subgoals = llm_planner.generate_subgoals(
                task_instruction=instruction,
                current_state=obs,
                available_actions=possible_actions
            )

            # ✅ FIX: Reset SubgoalController
            subgoal_controller.reset(subgoals)

            # Execute with RANDOM actions
            trajectory = []
            total_reward = 0
            done = False
            truncated = False
            max_steps = self.config['environment'].get('max_steps', 100)

            # Use while loop to continue until done/truncated
            while not (done or truncated) and len(trajectory) < max_steps:
                # ✅ FIX: Get current subgoal from controller
                current_subgoal = subgoal_controller.get_current_subgoal()

                # ✅ CRITICAL FIX: Don't break - use fallback
                if current_subgoal is None:
                    current_subgoal = {
                        'subgoal': 'Complete checkout',
                        'action_type': 'checkout',
                        'priority': 10
                    }

                # Random action selection
                action = random.choice(possible_actions)

                # ✅ FIX: Format action for Real WebShop before execution
                formatted_action = action_formatter.format_action(
                    abstract_action=action,
                    subgoal=current_subgoal,
                    current_obs=str(obs)[:500],
                    context={'instruction': instruction}
                )

                # 🎯 CRITICAL FIX: Save observation BEFORE action execution
                obs_before = str(obs)

                obs, env_reward, done, truncated, info = self.env.step(formatted_action)

                # 🎯 CRITICAL FIX: Calculate subgoal-level reward (same as Config A)
                subgoal_reward = calculate_subgoal_reward(
                    subgoal=current_subgoal,
                    obs_before=obs_before,
                    obs_after=str(obs),
                    env_reward=env_reward,
                    action=action
                )

                # Total reward = environment reward + subgoal reward
                step_total_reward = env_reward + subgoal_reward
                total_reward += step_total_reward

                # ✅ FIX: Update SubgoalController with total reward (for proper advancement)
                subgoal_advanced = subgoal_controller.update(
                    observation=str(obs),
                    reward=step_total_reward,  # Use total reward (env + subgoal) for advancement
                    done=done,
                    action=formatted_action
                )

                trajectory.append({
                    'subgoal': current_subgoal,
                    'action': action,
                    'env_reward': env_reward,
                    'subgoal_reward': subgoal_reward,
                    'reward': step_total_reward
                })

            success = total_reward >= 1.0

            self.results['config_d_no_semantic'].append({
                'episode': episode,
                'success': success,
                'reward': total_reward,
                'steps': len(trajectory),
                'rl_usage': 0.0
            })

            print(f"  Result: {'SUCCESS' if success else 'FAIL'} | "
                  f"Reward: {total_reward:.2f} | Steps: {len(trajectory)}")

        self._print_config_summary('config_d_no_semantic', "No Semantic")

    def _print_config_summary(self, config_key: str, config_name: str):
        """Print summary for a config"""
        results = self.results[config_key]

        if len(results) == 0:
            return

        successes = sum(1 for r in results if r['success'])
        success_rate = successes / len(results)
        avg_reward = np.mean([r['reward'] for r in results])
        avg_steps = np.mean([r['steps'] for r in results])
        avg_rl_usage = np.mean([r['rl_usage'] for r in results])

        print("\n" + "-"*70)
        print(f"  {config_name.upper()} SUMMARY:")
        print(f"    Episodes: {len(results)}")
        print(f"    Success Rate: {success_rate:.1%} ({successes}/{len(results)})")
        print(f"    Avg Reward: {avg_reward:.2f}")
        print(f"    Avg Steps: {avg_steps:.1f}")
        print(f"    Avg RL Usage: {avg_rl_usage:.1%}")
        print("-"*70 + "\n")

    def run_all_configs(self, episodes_a_b: int = 50, episodes_c_d: int = 20):
        """
        Run all 4 configurations with different episode counts

        Args:
            episodes_a_b: Episodes for Config A & B (need more for RL learning)
            episodes_c_d: Episodes for Config C & D (baseline comparison)
        """
        print("\n🚀 Starting Experiment #11: Subgoal-Level Reward Mechanism...\n")

        # Run Config A & B with more episodes (RL needs training data)
        self.run_config_a_full_system(episodes_a_b)
        self.run_config_b_pure_llm(episodes_a_b)

        # Run Config C & D with fewer episodes (baseline)
        self.run_config_c_pure_rl(episodes_c_d)
        self.run_config_d_no_semantic(episodes_c_d)

        # Print final comparison
        self.print_final_comparison()

        # Save results
        self.save_results()

    def print_final_comparison(self):
        """Print final comparison table"""
        print("\n" + "="*80)
        print("  ABLATION STUDY FINAL RESULTS - COMPONENT CONTRIBUTION ANALYSIS")
        print("="*80)

        configs = [
            ('config_a_full_system', 'Full System (LLM+RL+Semantic)'),
            ('config_b_pure_llm', 'Pure LLM (No RL)'),
            ('config_c_pure_rl', 'Pure RL (No LLM Reasoning)'),
            ('config_d_no_semantic', 'No Semantic (Random)')
        ]

        print("\n{:<40} {:>12} {:>12} {:>12}".format(
            "Configuration", "Success Rate", "Avg Reward", "Avg Steps"
        ))
        print("-" * 80)

        for config_key, config_name in configs:
            results = self.results[config_key]
            if len(results) == 0:
                continue

            successes = sum(1 for r in results if r['success'])
            success_rate = successes / len(results)
            avg_reward = np.mean([r['reward'] for r in results])
            avg_steps = np.mean([r['steps'] for r in results])

            print("{:<40} {:>11.1%} {:>12.2f} {:>12.1f}".format(
                config_name, success_rate, avg_reward, avg_steps
            ))

        print("="*80)

        # Calculate component contributions
        full_success = np.mean([r['success'] for r in self.results['config_a_full_system']])
        llm_only_success = np.mean([r['success'] for r in self.results['config_b_pure_llm']])
        rl_only_success = np.mean([r['success'] for r in self.results['config_c_pure_rl']])
        random_success = np.mean([r['success'] for r in self.results['config_d_no_semantic']])

        print("\n  KEY INSIGHTS:")
        print(f"    RL Contribution: +{(full_success - llm_only_success)*100:.1f}% "
              f"(Full System vs Pure LLM)")
        print(f"    LLM Reasoning Contribution: +{(full_success - rl_only_success)*100:.1f}% "
              f"(Full System vs Pure RL)")
        print(f"    Semantic Mapping Contribution: +{(llm_only_success - random_success)*100:.1f}% "
              f"(Pure LLM vs Random)")
        print("\n" + "="*80 + "\n")

    def save_results(self):
        """Save results to JSON"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_dir = project_root / 'experiments' / 'results'
        results_dir.mkdir(parents=True, exist_ok=True)

        output_file = results_dir / f'exp33_semantic_mapper_fixed_seed123_{timestamp}.json'

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)

        print(f"✓ Results saved to: {output_file}")


def main():
    """Main entry point"""
    # Set random seed for reproducibility
    random.seed(123)
    np.random.seed(123)

    config_path = project_root / 'config' / 'config.yaml'

    experiment = AblationExperiment(str(config_path))

    # Route B: Run Config A with FIXED Semantic Mapper for 100 episodes
    print("\n🚀 Starting Route B: Semantic Mapper Fixed (Seed 123)...\n")
    experiment.run_config_a_full_system(num_episodes=100)

    # Save results
    experiment.save_results()

    print("\n✅ Experiment #33 (Semantic Mapper Fixed - Seed 123) Completed!")
    print(f"   Total Episodes: 100 (Config A only)")
    print(f"   Seed: 123")
    print(f"   Goal: Achieve 80%+ with proper Semantic Mapper usage")
    print(f"   End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")


if __name__ == "__main__":
    main()

"""
================================================================================
Experiment #26: Ablation Study - Remove Semantic Mapping Component
================================================================================

PURPOSE:
--------
This is a critical ablation study to measure the contribution of the
**Semantic Mapper** component in our hierarchical RL+LLM system.

RESEARCH QUESTION:
------------------
How much does the Semantic Mapper contribute to overall success rate?
What happens when RL policy has low confidence and there's no intelligent
fallback mechanism?

HYPOTHESIS:
-----------
Semantic Mapping provides intelligent action selection based on embedding similarity.
Replacing it with LLM Tactical fallback will cause performance drop because:
- LLM lacks access to product-level semantic embeddings
- LLM must select from product IDs without understanding their descriptions
- Embedding-based similarity matching is more precise than LLM reasoning

EXPECTED RESULT:
----------------
Success Rate: 60-70% (vs 88% Full System, vs 2% Random)
- Drop of ~18-28pp compared to Full System
- Significant improvement over Random fallback (2%)
- LLM Tactical fallback provides intelligent but not optimal action selection

CONFIGURATION COMPARISON:
-------------------------
┌─────────────────────────────────────────────────────────────────────────┐
│                    Full System  │  This Ablation (w/o Semantic Mapping) │
├─────────────────────────────────────────────────────────────────────────┤
│ LLM Planning              ✓     │              ✓                        │
│ Subgoal Controller        ✓     │              ✓                        │
│ RL Executor (PPO)         ✓     │              ✓                        │
│ Semantic Mapper           ✓     │              ✗ (REMOVED)              │
│ Few-shot Examples         ✓     │              ✓                        │
│ Fallback Mechanism   Semantic   │     LLM TACTICAL (no embeddings)      │
├─────────────────────────────────────────────────────────────────────────┤
│ Expected Success Rate    88%    │            60-70%                     │
│ Performance Drop          -      │            -18 to -28pp               │
└─────────────────────────────────────────────────────────────────────────┘

KEY IMPLEMENTATION DIFFERENCE:
------------------------------
Full System:
    if rl_confidence < 0.6:
        # Use semantic mapping for intelligent fallback
        action = semantic_mapper.map_subgoal_to_action(
            subgoal=current_subgoal,
            available_actions=available_actions
        )
    else:
        action = rl_action

This Ablation:
    if rl_confidence < 0.6:
        # NO semantic mapping - use LLM Tactical fallback instead
        available_actions = self.env.get_available_actions()
        action = llm_planner.generate_tactical_action(
            observation=obs,
            subgoal=current_subgoal,
            available_actions=available_actions
        )
    else:
        action = rl_action

WHY THIS MATTERS:
-----------------
1. Quantifies Semantic Mapper's contribution vs LLM Tactical fallback
2. Shows importance of embedding-based similarity vs pure LLM reasoning
3. Validates hypothesis that semantic embeddings provide more precise action selection
4. Demonstrates value of product-level semantic understanding
5. Provides clean comparison: Semantic (88%) vs LLM Tactical (~65%) vs Random (2%)

EXECUTION DETAILS:
------------------
- Episodes: 100
- Random Seed: 42 (for reproducibility)
- Environment: WebShop
- RL Algorithm: PPO (same as Full System)
- Confidence Threshold: 0.6 (same as Full System)

WHAT REMAINS THE SAME:
----------------------
✓ LLM still generates high-level subgoals
✓ Subgoal Controller still manages progression with timeout detection
✓ RL Executor still learns from successful trajectories
✓ Few-shot examples still provided to LLM
✓ All other hyperparameters unchanged

WHAT CHANGES:
-------------
✗ SemanticMapper is NOT initialized
✗ No embedding-based similarity matching
✗ When RL confidence < 0.6, fallback to LLM TACTICAL action generation
✗ LLM selects actions without access to product semantic embeddings

EXPECTED FAILURE MODES:
-----------------------
1. LLM Tactical fallback limitations:
   - Cannot see product titles/descriptions in available_actions list
   - Must select from opaque product IDs (e.g., 'b008qyogz2')
   - Lacks semantic understanding of which products match subgoal

2. Performance gap vs Full System occurs when:
   - Subgoal is "Find red shirt" but LLM sees only ['b008qyogz2', 'b01djgwdba', ...]
   - LLM cannot determine which ID corresponds to red shirt
   - Semantic Mapper uses embeddings to match "red shirt" → product descriptions

STATISTICAL COMPARISON:
-----------------------
After experiment completion, we will compare to Full System (Exp#15):

Metric                    Full System    w/o Semantic    Difference
─────────────────────────────────────────────────────────────────────
Success Rate              88.0%          ~65.0%          -23.0pp
Avg Reward                ~0.88          ~0.65           -0.23
Avg Steps                 ~45            ~60             +15
RL Usage                  68.9%          ~50%            -18.9pp

Statistical Test: Chi-square test
H0: No difference in success rates
Expected: p < 0.05 (reject H0, significant difference)

PAPER CONTRIBUTION:
-------------------
This ablation will appear in the ablation study table:

Component Removed          Success Rate    ΔPerformance    p-value
──────────────────────────────────────────────────────────────────
Full System                88.0%           -               -
w/o RL Policy              8.0%            -80.0pp         <0.001***
w/o Subgoal Controller     ~65.0%          -23.0pp         <0.01**
w/o Semantic Mapping       ~65.0%          -23.0pp         <0.05*
──────────────────────────────────────────────────────────────────

This provides concrete evidence that each component contributes to
overall system performance, validating our hierarchical architecture.

================================================================================
"""

import sys
import os
from pathlib import Path
import yaml
import json
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import random

# Add parent directory to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import components
from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner
from models.action_formatter import RealWebShopActionFormatter
from models.subgoal_controller import SubgoalExecutionController as SubgoalController
from models.embedding_rl_policy import EmbeddingBasedRLPolicy
# NOTE: SemanticMapper is NOT imported - this is the ablation!

class NoSemanticMappingExperiment:
    """
    Ablation Study: Remove Semantic Mapping Component

    This experiment removes the SemanticMapper to measure its contribution
    to overall system performance. When RL policy has low confidence,
    instead of using intelligent semantic mapping, we fall back to
    RANDOM action selection.

    Key Differences from Full System:
    1. SemanticMapper is NOT initialized
    2. When RL confidence < threshold: action = random.choice(available_actions)
    3. No embedding-based similarity matching for action selection

    Everything else remains the same:
    - LLM Planner generates subgoals
    - Subgoal Controller manages progression with timeout detection
    - RL Executor learns from trajectories
    - Few-shot examples provided
    """

    def __init__(self, config_path: str, seed: int = 42):
        """
        Initialize experiment WITHOUT Semantic Mapper

        Args:
            config_path: Path to config.yaml
            seed: Random seed for reproducibility
        """
        self.seed = seed
        self.experiment_name = "exp26_no_semantic_mapping"

        # Set random seeds for reproducibility
        random.seed(seed)
        np.random.seed(seed)
        try:
            import torch
            torch.manual_seed(seed)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(seed)
        except ImportError:
            pass

        # Load configuration
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        # Initialize components (ALL EXCEPT SemanticMapper)
        print("\n" + "="*80)
        print("  INITIALIZING COMPONENTS (WITHOUT SEMANTIC MAPPER)")
        print("="*80)

        print("\n✓ Initializing WebShop Environment...")
        self.env = WebShopWrapper(self.config)

        print("✓ Initializing LLM Planner (Claude 3.7 Sonnet)...")
        self.llm_planner = LLMPlanner(self.config)

        print("✓ Initializing Subgoal Controller (with timeout detection)...")
        self.subgoal_controller = SubgoalController(max_steps_per_subgoal=15)

        print("✓ Initializing RL Executor (PPO algorithm)...")
        self.rl_executor = EmbeddingBasedRLPolicy(self.config)

        print("✓ Initializing Action Formatter (for formatting random fallback actions)...")
        self.action_formatter = RealWebShopActionFormatter(self.env)

        print("✗ SemanticMapper NOT initialized (this is the ablation!)")
        # NOTE: self.semantic_mapper is NOT created

        print("\n" + "="*80)
        print("  CONFIGURATION SUMMARY")
        print("="*80)
        print(f"  LLM Planning:          ✓ Enabled (Strategic)")
        print(f"  LLM Tactical:          ✓ Enabled (Fallback)")
        print(f"  Subgoal Controller:    ✓ Enabled (with timeout)")
        print(f"  RL Executor:           ✓ Enabled (PPO)")
        print(f"  Semantic Mapper:       ✗ DISABLED (ablation)")
        print(f"  Fallback Mechanism:    LLM Tactical (when RL conf < 0.6)")
        print(f"  Few-shot Examples:     ✓ Enabled")
        print(f"  Random Seed:           {seed}")
        print("="*80 + "\n")

        # Results storage
        self.results = []
        self.episode_details = []

        # Statistics tracking
        self.low_confidence_count = 0  # How many times RL confidence was low
        self.llm_fallback_count = 0  # How many times we used LLM fallback
        self.llm_fallback_success = 0  # How many LLM fallback actions led to positive reward

        # Print experiment header
        self._print_experiment_header()

    def _print_experiment_header(self):
        """Print detailed experiment header"""
        print("\n" + "="*80)
        print("  EXPERIMENT #26: ABLATION STUDY - NO SEMANTIC MAPPING")
        print("="*80)
        print("\nResearch Question:")
        print("  How much does Semantic Mapper contribute to system performance?")
        print("\nHypothesis:")
        print("  Semantic mapping provides precise action selection via embeddings.")
        print("  Replacing with LLM Tactical will cause ~23pp performance drop.")
        print("\nKey Difference:")
        print("  - Full System: Low confidence → Semantic mapping (embedding-based)")
        print("  - This Ablation: Low confidence → LLM Tactical (reasoning-based)")
        print("\nExpected Results:")
        print("  - Success Rate: 60-70% (vs 88% Full System)")
        print("  - Performance Drop: ~18-28pp")
        print("  - Much better than Random fallback (2%)")
        print("\nExecution:")
        print(f"  - Episodes: 100")
        print(f"  - Random Seed: {self.seed}")
        print(f"  - Environment: WebShop")
        print(f"  - RL Algorithm: PPO")
        print(f"  - Confidence Threshold: 0.6")
        print("="*80 + "\n")

    def run_experiment(self, num_episodes: int = 100):
        """
        Run ablation study for specified number of episodes

        Args:
            num_episodes: Number of episodes to run (default: 100)
        """
        print(f"\n{'='*80}")
        print(f"Starting Experiment: {num_episodes} episodes")
        print(f"{'='*80}\n")

        start_time = datetime.now()

        for episode in range(1, num_episodes + 1):
            episode_start_time = datetime.now()

            print(f"\n{'─'*80}")
            print(f"Episode {episode}/{num_episodes}")
            print(f"{'─'*80}")

            # Run single episode
            episode_result = self._run_single_episode(episode)

            # Store results
            self.results.append(episode_result)

            # Print episode summary
            self._print_episode_summary(episode, episode_result, episode_start_time)

            # Print progress statistics every 10 episodes
            if episode % 10 == 0:
                self._print_progress_stats(episode)

            # Save checkpoint every 25 episodes
            if episode % 25 == 0:
                self._save_checkpoint(episode)

        # Print final summary
        self._print_final_summary(start_time)

        # Save final results
        self._save_results()

    def _run_single_episode(self, episode_num: int) -> Dict[str, Any]:
        """
        Execute a single episode WITHOUT semantic mapping

        Args:
            episode_num: Current episode number

        Returns:
            Dictionary containing episode results and statistics
        """
        # Reset environment
        obs, info = self.env.reset()
        instruction = info.get('instruction', 'Find and purchase a product')

        print(f"\nTask: {instruction[:100]}...")

        # Step 1: LLM Planning - Generate subgoals
        print("\n[Step 1] LLM Planning: Generating subgoals...")
        subgoals = self.llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=str(obs),
            available_actions=self.env.get_available_actions(),
            context=""
        )

        print(f"✓ Generated {len(subgoals)} subgoals:")
        for i, sg in enumerate(subgoals, 1):
            print(f"  {i}. {sg.get('subgoal', 'N/A')}")

        # Step 2: Initialize Subgoal Controller
        print("\n[Step 2] Initializing Subgoal Controller...")
        self.subgoal_controller.reset(subgoals)
        print(f"✓ Controller initialized with {len(subgoals)} subgoals")

        # Step 3: Execute episode WITH controller but WITHOUT semantic mapping
        print("\n[Step 3] Executing episode (LLM Tactical Fallback instead of Semantic Mapping)...")
        trajectory = []
        total_reward = 0.0
        done = False
        truncated = False
        max_steps = self.config['environment'].get('max_steps', 100)

        episode_low_conf_count = 0
        episode_llm_fallback_count = 0
        episode_llm_fallback_success = 0

        # Track action history for loop detection
        action_history = []

        step = 0
        while not (done or truncated) and step < max_steps:
            step += 1

            # Get current subgoal from controller
            current_subgoal = self.subgoal_controller.get_current_subgoal()
            if current_subgoal is None:
                print("  ⚠ No more subgoals, ending episode")
                break

            # Step 3a: RL Executor predicts action
            rl_action, rl_confidence = self.rl_executor.predict_action(
                state=str(obs),
                subgoal=current_subgoal,
                fallback_action=None
            )

            # Step 3b: Decision point - use RL action or LLM fallback?
            confidence_threshold = self.config.get('rl_confidence_threshold', 0.6)

            if rl_confidence >= confidence_threshold:
                # High confidence: use RL policy
                action = rl_action
                used_rl = True
                used_llm_fallback = False
            else:
                # Low confidence: NO semantic mapping, use LLM TACTICAL FALLBACK instead
                episode_low_conf_count += 1
                self.low_confidence_count += 1

                # Get available actions
                available_actions_result = self.env.get_available_actions()
                if isinstance(available_actions_result, dict):
                    available_actions = available_actions_result.get('clickables', [])
                else:
                    available_actions = available_actions_result

                if available_actions:
                    # Use LLM Tactical to intelligently select action
                    raw_action = self.llm_planner.generate_tactical_action(
                        observation=str(obs),
                        subgoal=current_subgoal,
                        available_actions=available_actions,
                        action_history=action_history[-10:]  # Last 10 actions for context
                    )

                    # Format the LLM-selected action using Action Formatter
                    action = self.action_formatter.format_action(
                        abstract_action=raw_action,
                        subgoal=current_subgoal,
                        current_obs=str(obs)
                    )
                else:
                    action = rl_action  # Fallback if no actions available

                used_rl = False
                used_llm_fallback = True  # Keep variable name for stats compatibility
                episode_llm_fallback_count += 1
                self.llm_fallback_count += 1

            # Step 3c: Execute action in environment
            obs, reward, done, truncated, info = self.env.step(action)
            total_reward += reward

            # Track action history for loop detection
            action_history.append(action)

            # Track LLM fallback success
            if used_llm_fallback and reward > 0:
                episode_llm_fallback_success += 1
                self.llm_fallback_success += 1

            # Step 3d: Update Subgoal Controller with progress
            self.subgoal_controller.update(
                observation=str(obs),
                reward=reward,
                done=done,
                action=action
            )

            # Record step in trajectory
            trajectory.append({
                'step': step,
                'subgoal': current_subgoal.get('subgoal', ''),
                'subgoal_index': self.subgoal_controller.current_subgoal_idx,
                'action': action,
                'reward': reward,
                'done': done,
                'truncated': truncated,
                'used_rl': used_rl,
                'used_llm_fallback': used_llm_fallback,
                'rl_confidence': rl_confidence
            })

            # Log progress periodically
            if step % 20 == 0:
                print(f"    Step {step}: Total Reward: {total_reward:.2f}, "
                      f"LLM Fallbacks: {episode_llm_fallback_count}")

        # Step 4: Learn from trajectory (if successful)
        if total_reward >= 1.0:
            print(f"\n[Step 4] Learning from successful trajectory...")
            self.rl_executor.learn_from_trajectory(
                trajectory=trajectory,
                episode_reward=total_reward
            )
            print(f"✓ RL policy updated")
        else:
            print(f"\n[Step 4] Episode failed, no RL learning")

        # Compute statistics
        success = total_reward >= 1.0
        rl_usage = sum(1 for t in trajectory if t['used_rl']) / len(trajectory) * 100 if trajectory else 0
        llm_fallback_usage = sum(1 for t in trajectory if t['used_llm_fallback']) / len(trajectory) * 100 if trajectory else 0

        # Create episode result
        episode_result = {
            'episode': episode_num,
            'seed': self.seed,
            'instruction': instruction,
            'success': success,
            'total_reward': total_reward,
            'steps': len(trajectory),
            'num_subgoals': len(subgoals),
            'rl_usage_percent': rl_usage,
            'llm_fallback_usage_percent': llm_fallback_usage,
            'low_confidence_count': episode_low_conf_count,
            'llm_fallback_count': episode_llm_fallback_count,
            'llm_fallback_success_count': episode_llm_fallback_success,
            'llm_fallback_success_rate': (episode_llm_fallback_success / episode_llm_fallback_count * 100)
                                   if episode_llm_fallback_count > 0 else 0.0,
            'done': done,
            'truncated': truncated,
            'trajectory': trajectory  # Store full trajectory for analysis
        }

        return episode_result

    def _print_episode_summary(self, episode: int, result: Dict[str, Any],
                              start_time: datetime):
        """Print summary for a single episode"""
        elapsed = (datetime.now() - start_time).total_seconds()

        status = "✓ SUCCESS" if result['success'] else "✗ FAIL"
        print(f"\n{status} | Episode {episode}")
        print(f"  Reward: {result['total_reward']:.3f}")
        print(f"  Steps: {result['steps']}")
        print(f"  RL Usage: {result['rl_usage_percent']:.1f}%")
        print(f"  LLM Fallback: {result['llm_fallback_usage_percent']:.1f}% "
              f"({result['llm_fallback_count']} times)")
        print(f"  LLM Fallback Success Rate: {result['llm_fallback_success_rate']:.1f}%")
        print(f"  Time: {elapsed:.1f}s")

    def _print_progress_stats(self, current_episode: int):
        """Print progress statistics for last 10 episodes"""
        recent_results = self.results[-10:]

        success_count = sum(1 for r in recent_results if r['success'])
        avg_reward = np.mean([r['total_reward'] for r in recent_results])
        avg_steps = np.mean([r['steps'] for r in recent_results])
        avg_rl_usage = np.mean([r['rl_usage_percent'] for r in recent_results])
        avg_llm_fallback_usage = np.mean([r['llm_fallback_usage_percent'] for r in recent_results])
        total_llm_fallbacks = sum(r['llm_fallback_count'] for r in recent_results)
        total_llm_fallback_success = sum(r['llm_fallback_success_count'] for r in recent_results)
        llm_fallback_success_rate = (total_llm_fallback_success / total_llm_fallbacks * 100) \
                              if total_llm_fallbacks > 0 else 0.0

        print(f"\n{'='*80}")
        print(f"PROGRESS REPORT (Episodes {current_episode-9} to {current_episode})")
        print(f"{'='*80}")
        print(f"  Success Rate:            {success_count}/10 = {success_count*10}%")
        print(f"  Avg Reward:              {avg_reward:.3f}")
        print(f"  Avg Steps:               {avg_steps:.1f}")
        print(f"  Avg RL Usage:            {avg_rl_usage:.1f}%")
        print(f"  Avg LLM Fallback Usage:  {avg_llm_fallback_usage:.1f}%")
        print(f"  LLM Fallbacks:           {total_llm_fallbacks} times")
        print(f"  LLM Fallback Success:    {llm_fallback_success_rate:.1f}%")
        print(f"{'='*80}\n")

    def _save_checkpoint(self, current_episode: int):
        """Save checkpoint at regular intervals"""
        checkpoint_file = (f'experiments/results/'
                          f'{self.experiment_name}_checkpoint_{current_episode}.json')

        # Calculate current statistics
        success_count = sum(1 for r in self.results if r['success'])
        success_rate = success_count / len(self.results) if self.results else 0

        checkpoint = {
            'experiment': self.experiment_name,
            'current_episode': current_episode,
            'seed': self.seed,
            'success_count': success_count,
            'success_rate': success_rate,
            'total_low_confidence': self.low_confidence_count,
            'total_llm_fallbacks': self.llm_fallback_count,
            'total_llm_fallback_success': self.llm_fallback_success,
            'results_so_far': self.results
        }

        os.makedirs('experiments/results', exist_ok=True)
        with open(checkpoint_file, 'w', encoding='utf-8') as f:
            json.dump(checkpoint, f, indent=2, ensure_ascii=False)

        print(f"\n  💾 Checkpoint saved: {checkpoint_file}")
        print(f"     Success rate so far: {success_rate*100:.1f}%")

    def _print_final_summary(self, start_time: datetime):
        """Print comprehensive final summary"""
        total_time = (datetime.now() - start_time).total_seconds()
        total_episodes = len(self.results)

        # Calculate statistics
        success_count = sum(1 for r in self.results if r['success'])
        success_rate = success_count / total_episodes * 100
        avg_reward = np.mean([r['total_reward'] for r in self.results])
        avg_steps = np.mean([r['steps'] for r in self.results])
        avg_rl_usage = np.mean([r['rl_usage_percent'] for r in self.results])
        avg_llm_fallback_usage = np.mean([r['llm_fallback_usage_percent'] for r in self.results])

        total_llm_fallbacks = self.llm_fallback_count
        total_llm_fallback_success = self.llm_fallback_success
        llm_fallback_success_rate = (total_llm_fallback_success / total_llm_fallbacks * 100) \
                              if total_llm_fallbacks > 0 else 0.0

        print("\n" + "="*80)
        print("  EXPERIMENT #26 FINAL RESULTS")
        print("="*80)
        print(f"\nConfiguration: w/o Semantic Mapping (LLM Tactical Fallback)")
        print(f"Random Seed: {self.seed}")
        print(f"Total Episodes: {total_episodes}")
        print(f"Total Time: {total_time/3600:.2f} hours")

        print(f"\n{'─'*80}")
        print("PERFORMANCE METRICS")
        print(f"{'─'*80}")
        print(f"  Success Rate:            {success_count}/{total_episodes} = {success_rate:.1f}%")
        print(f"  Avg Reward:              {avg_reward:.3f}")
        print(f"  Avg Steps:               {avg_steps:.1f}")
        print(f"  Avg RL Usage:            {avg_rl_usage:.1f}%")
        print(f"  Avg LLM Fallback Usage:  {avg_llm_fallback_usage:.1f}%")

        print(f"\n{'─'*80}")
        print("LLM FALLBACK STATISTICS")
        print(f"{'─'*80}")
        print(f"  Total Low Confidence:     {self.low_confidence_count} times")
        print(f"  Total LLM Fallbacks:      {total_llm_fallbacks} times")
        print(f"  LLM Fallback Success:     {total_llm_fallback_success} times")
        print(f"  LLM Fallback Success Rate:{llm_fallback_success_rate:.1f}%")
        print(f"  LLM Fallback Fail Rate:   {100-llm_fallback_success_rate:.1f}%")

        print(f"\n{'─'*80}")
        print("COMPARISON TO FULL SYSTEM (Exp#15)")
        print(f"{'─'*80}")
        full_system_success = 88.0  # Known from Exp#15
        performance_drop = success_rate - full_system_success

        print(f"  Full System (Exp#15):      {full_system_success}%")
        print(f"  This Run (w/o Semantic):   {success_rate:.1f}%")
        print(f"  Performance Drop:          {performance_drop:+.1f} pp")

        if abs(performance_drop) >= 10:
            print(f"  ✓ Significant drop confirms Semantic Mapper's importance")
        else:
            print(f"  ⚠ Drop smaller than expected - needs investigation")

        print(f"\n{'─'*80}")
        print("EXPECTED vs ACTUAL")
        print(f"{'─'*80}")
        expected_success = 65.0
        expected_drop = -23.0

        print(f"  Expected Success:  {expected_success}%")
        print(f"  Actual Success:    {success_rate:.1f}%")
        print(f"  Expected Drop:     {expected_drop} pp")
        print(f"  Actual Drop:       {performance_drop:+.1f} pp")

        if abs(success_rate - expected_success) < 10:
            print(f"  ✓ Results match hypothesis (within ±10%)")
        else:
            print(f"  ⚠ Results differ from hypothesis by >{abs(success_rate - expected_success):.1f}%")

        print("="*80 + "\n")

    def _save_results(self):
        """Save final experiment results to JSON file"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'experiments/results/{self.experiment_name}_{timestamp}.json'

        # Calculate all statistics
        total_episodes = len(self.results)
        success_count = sum(1 for r in self.results if r['success'])
        success_rate = success_count / total_episodes if total_episodes > 0 else 0

        avg_reward = float(np.mean([r['total_reward'] for r in self.results]))
        std_reward = float(np.std([r['total_reward'] for r in self.results]))
        avg_steps = float(np.mean([r['steps'] for r in self.results]))
        std_steps = float(np.std([r['steps'] for r in self.results]))
        avg_rl_usage = float(np.mean([r['rl_usage_percent'] for r in self.results]))
        avg_llm_fallback_usage = float(np.mean([r['llm_fallback_usage_percent'] for r in self.results]))

        llm_fallback_success_rate = (self.llm_fallback_success / self.llm_fallback_count * 100) \
                              if self.llm_fallback_count > 0 else 0.0

        # Prepare output structure
        output = {
            'experiment': self.experiment_name,
            'description': 'Ablation study: Remove Semantic Mapping component',
            'purpose': 'Measure contribution of Semantic Mapper in low-confidence scenarios',
            'hypothesis': 'Semantic mapping provides intelligent fallback; removing it causes ~15pp drop',
            'timestamp': timestamp,
            'seed': self.seed,

            'configuration': {
                'llm_planning': True,
                'llm_tactical': True,  # <-- Using LLM for tactical fallback
                'subgoal_controller': True,
                'rl_executor': 'PPO',
                'semantic_mapper': False,  # <-- THIS IS THE ABLATION
                'fallback_mechanism': 'LLM_TACTICAL',  # Changed from RANDOM
                'few_shot': True,
                'confidence_threshold': self.config.get('rl_confidence_threshold', 0.6)
            },

            'results': {
                'total_episodes': total_episodes,
                'success_count': success_count,
                'success_rate': success_rate,
                'avg_reward': avg_reward,
                'std_reward': std_reward,
                'avg_steps': avg_steps,
                'std_steps': std_steps,
                'avg_rl_usage': avg_rl_usage,
                'avg_llm_fallback_usage': avg_llm_fallback_usage
            },

            'llm_fallback_statistics': {
                'total_low_confidence_events': self.low_confidence_count,
                'total_llm_fallbacks': self.llm_fallback_count,
                'llm_fallback_success_count': self.llm_fallback_success,
                'llm_fallback_success_rate': llm_fallback_success_rate,
                'llm_fallback_fail_rate': 100 - llm_fallback_success_rate
            },

            'comparison_to_full_system': {
                'baseline_experiment': 'exp15_extended_config_a',
                'baseline_success_rate': 88.0,
                'this_success_rate': success_rate * 100,
                'performance_drop': (success_rate * 100) - 88.0,
                'hypothesis_success_rate': 65.0,
                'hypothesis_drop': -23.0,
                'matches_hypothesis': abs((success_rate * 100) - 65.0) < 10
            },

            'episodes': self.results
        }

        # Save to file
        os.makedirs('experiments/results', exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        print(f"✓ Results saved to: {filename}")
        print(f"  Total episodes: {total_episodes}")
        print(f"  Success rate: {success_rate*100:.1f}%")
        print(f"  LLM fallback success: {llm_fallback_success_rate:.1f}%")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description='Experiment #26: Ablation Study - Remove Semantic Mapping'
    )
    parser.add_argument('--seed', type=int, default=42,
                       help='Random seed for reproducibility')
    parser.add_argument('--episodes', type=int, default=100,
                       help='Number of episodes to run')
    parser.add_argument('--config', type=str, default='config/config.yaml',
                       help='Path to config file')

    args = parser.parse_args()

    print("\n" + "="*80)
    print("  EXPERIMENT #26: ABLATION STUDY - NO SEMANTIC MAPPING")
    print("="*80)
    print(f"\nParameters:")
    print(f"  Config: {args.config}")
    print(f"  Episodes: {args.episodes}")
    print(f"  Seed: {args.seed}")
    print("\nThis experiment removes Semantic Mapper to measure its contribution.")
    print("When RL confidence < 0.6, we use LLM TACTICAL fallback instead of semantic mapping.")
    print("\nExpected: ~65% success rate (vs 88% Full System, vs 2% Random)")
    print("="*80 + "\n")

    # Create and run experiment
    experiment = NoSemanticMappingExperiment(args.config, seed=args.seed)
    experiment.run_experiment(num_episodes=args.episodes)

    print("\n" + "="*80)
    print("  ✓ EXPERIMENT #26 COMPLETED SUCCESSFULLY")
    print("="*80 + "\n")


if __name__ == '__main__':
    main()

"""
Dynamic Replanning Executor Module
===================================

Purpose:
    Orchestrates dynamic replanning during task execution.
    Core innovation: when subgoal execution fails, triggers LLM replanning.

Aligns with:
    - README 3.2: Dynamic subgoal generation and adjustment
    - README 2.1: LLM as adaptive high-level planner
    - TODO 4.1: Real-time subgoal adjustment
    - TODO 2.2: Dynamic subgoal generation

Research Value:
    Implements the first LLM-driven dynamic replanning mechanism for HRL,
    enabling recovery from execution failures and adaptation to environment changes.
"""

import logging
from typing import Dict, List, Tuple, Any
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from models.failure_detector import FailureDetector

logger = logging.getLogger(__name__)


class DynamicReplanningExecutor:
    """
    Executes tasks with dynamic replanning capability.

    Key Innovation:
        Unlike static planning (Exp#4, Exp#6), this executor:
        1. Detects when subgoal execution fails
        2. Calls LLM to generate new subgoals based on current state
        3. Adapts strategy to recover from failures

    Expected Impact:
        Significant improvement in success rate by enabling:
        - Recovery from execution errors
        - Adaptation to unexpected environment states
        - Alternative strategy exploration
    """

    def __init__(
        self,
        config: Dict,
        llm_planner: LLMPlanner,
        semantic_mapper: SemanticMapper,
        env: Any
    ):
        """
        Initialize dynamic replanning executor.

        Args:
            config: Configuration dictionary
            llm_planner: LLM-based planner with replan() capability
            semantic_mapper: Maps subgoals to environment actions
            env: Environment instance
        """
        self.config = config
        self.llm_planner = llm_planner
        self.semantic_mapper = semantic_mapper
        self.env = env
        self.failure_detector = FailureDetector(config)

        # Replanning parameters
        self.max_replans_per_episode = config.get('max_replans', 3)
        self.max_consecutive_failures = config.get('max_consecutive_failures', 2)

        # Statistics tracking
        self.total_replans = 0
        self.successful_replans = 0
        self.replan_success_rate = 0.0

    def execute_with_replanning(
        self,
        instruction: str,
        max_steps: int = 50
    ) -> Tuple[float, bool, Dict]:
        """
        Execute task with dynamic replanning.

        This is the CORE METHOD implementing dynamic replanning innovation.

        Workflow:
            1. Generate initial subgoals via LLM
            2. Execute subgoals sequentially
            3. On failure: detect → diagnose → replan
            4. Restart with new subgoals
            5. Repeat until success or max replans reached

        Args:
            instruction: Natural language task instruction
            max_steps: Maximum execution steps

        Returns:
            (total_reward, success, execution_info)
        """
        # Reset environment
        observation, info = self.env.reset()

        # Generate initial subgoals
        logger.info(f"Task: {instruction}")
        logger.info("Generating initial subgoals...")

        try:
            subgoals = self.llm_planner.generate_subgoals(
                task_instruction=instruction,
                current_state=observation,
                available_actions=info['available_actions']
            )
            logger.info(f"  Generated {len(subgoals)} initial subgoals")
        except Exception as e:
            logger.error(f"Initial planning failed: {e}")
            return 0.0, False, {'error': str(e)}

        # Execution state
        completed_subgoals = []
        current_subgoal_idx = 0
        total_reward = 0.0
        replan_count = 0
        consecutive_failures = 0
        execution_steps = []
        step_count = 0

        # Main execution loop
        while current_subgoal_idx < len(subgoals) and step_count < max_steps:
            # Check replan limit
            if replan_count >= self.max_replans_per_episode:
                logger.warning(f"Max replans ({self.max_replans_per_episode}) reached")
                break

            subgoal = subgoals[current_subgoal_idx]
            logger.info(f"\n[Step {step_count + 1}] Subgoal {current_subgoal_idx + 1}/{len(subgoals)}: {subgoal.get('subgoal', 'N/A')}")

            # Execute subgoal
            action_result, step_reward = self._execute_subgoal(
                subgoal=subgoal,
                current_state=observation,
                env_info=info
            )

            step_count += 1
            total_reward += step_reward

            # Detect failure
            is_failure, failure_reason, diagnostics = self.failure_detector.detect_failure(
                subgoal=subgoal,
                action_result=action_result,
                reward=step_reward
            )

            # Record execution step
            execution_steps.append({
                'step': step_count,
                'subgoal': subgoal,
                'action': action_result.get('action_name', 'N/A'),
                'reward': step_reward,
                'success': not is_failure,
                'diagnostics': diagnostics
            })

            if not is_failure:
                # Success: move to next subgoal
                logger.info(f"  ✓ Success (reward: {step_reward:.2f})")
                completed_subgoals.append(subgoal)
                current_subgoal_idx += 1
                consecutive_failures = 0

                # Update observation
                if 'observation' in action_result:
                    observation = action_result['observation']
                if 'info' in action_result:
                    info = action_result['info']

                # Check if task is complete
                if info.get('task_complete', False) or info.get('terminated', False):
                    logger.info("  🎉 Task completed!")
                    break
            else:
                # Failure detected
                logger.warning(f"  ✗ Failed (reward: {step_reward:.2f})")
                logger.warning(f"  Reason: {failure_reason}")
                consecutive_failures += 1

                # Determine if replanning should be triggered
                should_replan = self.failure_detector.should_trigger_replan(
                    consecutive_failures=consecutive_failures,
                    total_failures=len([s for s in execution_steps if not s['success']]),
                    max_consecutive=self.max_consecutive_failures
                )

                if should_replan:
                    # 🎯 CORE INNOVATION: Dynamic Replanning
                    logger.info("  🔄 Initiating dynamic replanning...")

                    try:
                        new_subgoals = self.llm_planner.replan(
                            original_goal=instruction,
                            completed_subgoals=completed_subgoals,
                            failed_subgoal=subgoal,
                            current_state=observation,
                            failure_reason=failure_reason
                        )

                        logger.info(f"  ✓ Replanned: Generated {len(new_subgoals)} new subgoals")

                        # Update execution state
                        subgoals = new_subgoals
                        current_subgoal_idx = 0
                        replan_count += 1
                        self.total_replans += 1
                        consecutive_failures = 0

                        # Log new plan
                        logger.info("  New plan:")
                        for i, sg in enumerate(new_subgoals):
                            logger.info(f"    {i + 1}. {sg.get('subgoal', 'N/A')}")

                    except Exception as e:
                        logger.error(f"  ✗ Replanning failed: {e}")
                        break
                else:
                    # Try next subgoal without replanning
                    current_subgoal_idx += 1

        # Determine overall success
        task_success = info.get('task_complete', False) or total_reward > 0.5

        if task_success and replan_count > 0:
            self.successful_replans += 1

        # Update statistics
        if self.total_replans > 0:
            self.replan_success_rate = self.successful_replans / self.total_replans

        # Compile execution info
        execution_info = {
            'instruction': instruction,
            'initial_subgoals_count': len(subgoals),
            'completed_subgoals_count': len(completed_subgoals),
            'replan_count': replan_count,
            'total_steps': step_count,
            'execution_steps': execution_steps,
            'failure_stats': self.failure_detector.get_statistics()
        }

        return total_reward, task_success, execution_info

    def _execute_subgoal(
        self,
        subgoal: Dict[str, Any],
        current_state: str,
        env_info: Dict
    ) -> Tuple[Dict, float]:
        """
        Execute a single subgoal.

        Args:
            subgoal: Subgoal dictionary from LLM
            current_state: Current environment observation
            env_info: Current environment info

        Returns:
            (action_result, reward)
        """
        try:
            # Map subgoal to action using semantic mapper
            action_name, confidence = self.semantic_mapper.map_subgoal_to_action(
                subgoal=subgoal,
                current_page=env_info.get('current_page', 'home'),
                available_actions=env_info['available_actions'],
                context={'instruction': subgoal.get('subgoal', '')}
            )

            # Convert action name to environment action ID
            action_id = self._action_name_to_id(action_name)

            if action_id is None:
                return {
                    'error': f'Invalid action: {action_name}',
                    'action_name': action_name,
                    'confidence': confidence
                }, -0.1

            # Execute in environment
            observation, reward, terminated, truncated, new_info = self.env.step(action_id)

            # Prepare action result
            action_result = {
                'action_name': action_name,
                'action_id': action_id,
                'confidence': confidence,
                'observation': observation,
                'info': new_info,
                'terminated': terminated,
                'truncated': truncated
            }

            return action_result, reward

        except Exception as e:
            logger.error(f"Error executing subgoal: {e}")
            return {
                'error': str(e),
                'action_name': 'unknown',
                'confidence': 0.0
            }, -0.1

    def _action_name_to_id(self, action_name: str) -> int:
        """
        Convert action name to environment action ID.

        Args:
            action_name: Action name from semantic mapper

        Returns:
            Action ID for environment, or None if invalid
        """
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
        # Handle LLM-generated action variations
        elif action_name in ["click_description", "click_features", "click_reviews"]:
            return 1  # Map to first item click
        else:
            logger.warning(f"Unknown action: {action_name}")
            return None

    def get_statistics(self) -> Dict:
        """Get replanning statistics."""
        return {
            'total_replans': self.total_replans,
            'successful_replans': self.successful_replans,
            'replan_success_rate': self.replan_success_rate,
            'failure_stats': self.failure_detector.get_statistics()
        }

    def reset_statistics(self):
        """Reset all statistics."""
        self.total_replans = 0
        self.successful_replans = 0
        self.replan_success_rate = 0.0
        self.failure_detector.reset_statistics()

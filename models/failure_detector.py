"""
Failure Detection Module for Dynamic Replanning
================================================

Purpose:
    Detects when subgoal execution has failed and provides failure diagnostics.

Aligns with:
    - README 3.2: Dynamic subgoal adjustment
    - TODO 4.1: Real-time subgoal adjustment based on execution feedback

Research Value:
    Provides the failure signal necessary for triggering dynamic replanning,
    a core innovation distinguishing this work from static planning approaches.
"""

import logging
from typing import Dict, Tuple, Any

logger = logging.getLogger(__name__)


class FailureDetector:
    """
    Detects subgoal execution failures and provides diagnostic information.

    Failure Criteria:
        1. Negative or zero reward from action execution
        2. Environment error or exception
        3. No progress toward task goal
        4. Invalid action mapping
    """

    def __init__(self, config: Dict = None):
        """
        Initialize failure detector.

        Args:
            config: Configuration dictionary (optional)
        """
        self.config = config or {}
        self.failure_threshold = self.config.get('failure_threshold', 0.0)

        # Statistics
        self.total_detections = 0
        self.failure_types = {
            'negative_reward': 0,
            'invalid_action': 0,
            'environment_error': 0,
            'no_progress': 0
        }

    def detect_failure(
        self,
        subgoal: Dict[str, Any],
        action_result: Dict[str, Any],
        reward: float
    ) -> Tuple[bool, str, Dict]:
        """
        Detect if subgoal execution failed.

        Args:
            subgoal: The subgoal that was attempted
            action_result: Result from action execution
            reward: Reward received from environment

        Returns:
            (is_failure, failure_reason, diagnostics)
        """
        is_failure = False
        failure_reason = ""
        diagnostics = {}

        # Check 1: Invalid action mapping
        if 'error' in action_result and 'Invalid action' in action_result['error']:
            is_failure = True
            failure_reason = f"Invalid action mapping: {action_result['error']}"
            self.failure_types['invalid_action'] += 1
            diagnostics['type'] = 'invalid_action'
            diagnostics['details'] = action_result['error']

        # Check 2: Environment error
        elif 'error' in action_result and 'Invalid action' not in action_result['error']:
            is_failure = True
            failure_reason = f"Environment error: {action_result['error']}"
            self.failure_types['environment_error'] += 1
            diagnostics['type'] = 'environment_error'
            diagnostics['details'] = action_result['error']

        # Check 3: Negative or zero reward (no progress)
        elif reward <= self.failure_threshold:
            is_failure = True
            failure_reason = f"No progress: reward = {reward:.3f}"
            self.failure_types['negative_reward'] += 1
            diagnostics['type'] = 'negative_reward'
            diagnostics['reward'] = reward

        # Check 4: Task terminated early without success
        elif action_result.get('terminated', False) and not action_result.get('info', {}).get('task_complete', False):
            is_failure = True
            failure_reason = "Task terminated without completion"
            self.failure_types['no_progress'] += 1
            diagnostics['type'] = 'early_termination'

        if is_failure:
            self.total_detections += 1
            logger.debug(f"Failure detected: {failure_reason}")

        diagnostics['subgoal'] = subgoal.get('subgoal', 'N/A')
        diagnostics['action'] = action_result.get('action_name', 'N/A')
        diagnostics['reward'] = reward

        return is_failure, failure_reason, diagnostics

    def should_trigger_replan(
        self,
        consecutive_failures: int,
        total_failures: int,
        max_consecutive: int = 2,
        max_total: int = 5
    ) -> bool:
        """
        Determine if failures warrant triggering replanning.

        Args:
            consecutive_failures: Number of consecutive failures
            total_failures: Total failures in current plan
            max_consecutive: Max consecutive failures before replanning
            max_total: Max total failures before replanning

        Returns:
            True if replanning should be triggered
        """
        if consecutive_failures >= max_consecutive:
            logger.info(f"Triggering replan: {consecutive_failures} consecutive failures")
            return True

        if total_failures >= max_total:
            logger.info(f"Triggering replan: {total_failures} total failures")
            return True

        return False

    def get_statistics(self) -> Dict:
        """Get failure detection statistics."""
        return {
            'total_detections': self.total_detections,
            'failure_types': self.failure_types.copy()
        }

    def reset_statistics(self):
        """Reset statistics counters."""
        self.total_detections = 0
        self.failure_types = {k: 0 for k in self.failure_types}

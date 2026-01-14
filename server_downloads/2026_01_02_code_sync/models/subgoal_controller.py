"""
Subgoal Execution Controller
Manages the sequential execution of LLM-generated subgoals with progress tracking

Key Responsibilities:
1. Track which subgoal is currently being executed
2. Detect subgoal completion based on environment feedback
3. Advance to next subgoal when appropriate
4. Prevent infinite loops by limiting steps per subgoal
"""

from typing import Dict, List, Any, Optional
import re


class SubgoalExecutionController:
    """
    Controller for managing subgoal execution progress

    This controller ensures that subgoals are executed sequentially
    and prevents the system from getting stuck in loops.
    """

    def __init__(self, max_steps_per_subgoal: int = 15):
        """
        Initialize the controller

        Args:
            max_steps_per_subgoal: Maximum steps allowed per subgoal (防止卡住)
        """
        self.subgoals: List[Dict[str, Any]] = []
        self.current_subgoal_idx: int = 0
        self.step_count_for_current_subgoal: int = 0
        self.max_steps_per_subgoal = max_steps_per_subgoal

        # Track completion signals
        self.last_reward = 0.0
        self.last_observation = ""
        self.no_progress_count = 0  # Count how many steps with no progress

    def reset(self, subgoals: List[Dict[str, Any]]):
        """
        Reset controller with new subgoals

        Args:
            subgoals: List of subgoal dicts from LLM Planner
        """
        self.subgoals = subgoals
        self.current_subgoal_idx = 0
        self.step_count_for_current_subgoal = 0
        self.last_reward = 0.0
        self.last_observation = ""
        self.no_progress_count = 0

    def get_current_subgoal(self) -> Optional[Dict[str, Any]]:
        """
        Get the current subgoal to execute

        Returns:
            Current subgoal dict, or None if all completed
        """
        if self.current_subgoal_idx < len(self.subgoals):
            return self.subgoals[self.current_subgoal_idx]

        # ✅ CRITICAL FIX: When all subgoals completed, return None
        # Fallback will be handled at experiment level
        return None

    def get_current_subgoal_index(self) -> int:
        """Get current subgoal index"""
        return self.current_subgoal_idx

    def update(self, observation: str, reward: float, done: bool, action: str) -> bool:
        """
        Update controller state and check if should advance

        Args:
            observation: Current observation from environment
            reward: Reward received
            done: Whether episode is done
            action: Action that was taken

        Returns:
            True if advanced to next subgoal, False otherwise
        """
        self.step_count_for_current_subgoal += 1

        # Check if observation changed significantly
        if self._is_observation_similar(observation, self.last_observation):
            self.no_progress_count += 1
        else:
            self.no_progress_count = 0  # Reset if observation changed

        self.last_observation = observation
        self.last_reward = reward

        # Check if should advance to next subgoal
        if self._should_advance_subgoal(observation, reward, done, action):
            return self.advance_to_next_subgoal()

        return False

    def _should_advance_subgoal(
        self,
        observation: str,
        reward: float,
        done: bool,
        action: str
    ) -> bool:
        """
        Determine if we should advance to the next subgoal

        Conditions for advancing:
        1. Stuck detection: Same observation for 5+ steps
        2. Timeout: Exceeded max_steps_per_subgoal
        3. Completion signal: Specific keywords in observation
        4. Positive reward received (indicates progress)
        """
        current_subgoal = self.get_current_subgoal()
        if current_subgoal is None:
            return False

        action_type = current_subgoal.get('action_type', '').lower()

        # Condition 1: Stuck detection - no progress for too long
        if self.no_progress_count >= 5:
            return True

        # Condition 2: Timeout - too many steps for this subgoal
        if self.step_count_for_current_subgoal >= self.max_steps_per_subgoal:
            return True

        # Condition 3: Completion signals based on action type
        if action_type == 'search':
            # Search complete if we see search results
            if 'back to search' in observation.lower() or \
               re.search(r'b[0-9a-z]{9}', observation.lower()):  # ASIN pattern
                return True

        elif action_type == 'click':
            # Click complete if page changed
            if 'features' in observation.lower() or \
               'description' in observation.lower() or \
               'buy now' in observation.lower():
                return True

        elif action_type == 'add_to_cart':
            # Add to cart complete if we see cart confirmation
            if 'cart' in observation.lower() or 'added' in observation.lower():
                return True

        elif action_type == 'checkout':
            # Checkout complete if episode ends or we get reward
            if done or reward > 0.01:
                return True

        # Condition 4: Positive reward (general progress indicator)
        if reward > 0.01:
            return True

        return False

    def _is_observation_similar(self, obs1: str, obs2: str) -> bool:
        """
        Check if two observations are similar (indicating no progress)

        Uses simple string matching - could be improved with embeddings
        """
        if not obs1 or not obs2:
            return False

        # Simple heuristic: if first 200 characters match, consider similar
        return obs1[:200] == obs2[:200]

    def advance_to_next_subgoal(self) -> bool:
        """
        Advance to the next subgoal

        Returns:
            True if advanced, False if already at last subgoal
        """
        if self.current_subgoal_idx < len(self.subgoals) - 1:
            self.current_subgoal_idx += 1
            self.step_count_for_current_subgoal = 0
            self.no_progress_count = 0
            return True
        return False

    def get_progress_stats(self) -> Dict[str, Any]:
        """
        Get current progress statistics

        Returns:
            Dict with progress info
        """
        return {
            'total_subgoals': len(self.subgoals),
            'current_index': self.current_subgoal_idx,
            'steps_for_current': self.step_count_for_current_subgoal,
            'no_progress_count': self.no_progress_count,
            'progress_pct': (self.current_subgoal_idx / len(self.subgoals) * 100)
                           if self.subgoals else 0
        }

"""
Subgoal Generator Module
Handles parsing LLM outputs, mapping to actions, verification, and hierarchical reward shaping
"""

from enum import IntEnum
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass
import json
import re


class WebShopAction(IntEnum):
    """
    WebShop action enumeration
    Maps action names to integer action IDs
    """
    SEARCH = 0
    CLICK_ITEM_0 = 1
    CLICK_ITEM_1 = 2
    CLICK_ITEM_2 = 3
    CLICK_ITEM_3 = 4
    CLICK_ITEM_4 = 5
    CLICK_ITEM_5 = 6
    CLICK_ITEM_6 = 7
    CLICK_ITEM_7 = 8
    CLICK_ITEM_8 = 9
    CLICK_ITEM_9 = 10
    CLICK_DESCRIPTION = 20
    CLICK_FEATURES = 21
    CLICK_REVIEWS = 22
    CLICK_ATTRIBUTES = 23
    CLICK_BACK = 30
    CLICK_PREV = 31
    CLICK_NEXT = 32
    CLICK_OPTIONS = 40
    ADD_TO_CART = 50
    CHECKOUT = 60
    BUY_NOW = 61


@dataclass
class Subgoal:
    """
    Structured representation of a subgoal
    """
    description: str
    action_type: str
    priority: int
    reasoning: str = ""
    parameters: Dict[str, Any] = None

    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}

    def __str__(self):
        return f"Subgoal(type={self.action_type}, desc='{self.description[:50]}...', priority={self.priority})"


class SubgoalGenerator:
    """
    Parses LLM outputs and converts to structured Subgoal objects
    """

    def __init__(self):
        self.subgoal_history = []

    def parse_llm_output(self, llm_output: List[Dict[str, Any]]) -> List[Subgoal]:
        """
        Parse LLM output into structured Subgoal objects

        Args:
            llm_output: List of dicts from LLM (already parsed JSON)

        Returns:
            List of Subgoal objects
        """
        subgoals = []

        for item in llm_output:
            try:
                subgoal = Subgoal(
                    description=item.get('subgoal', ''),
                    action_type=item.get('action_type', 'unknown'),
                    priority=item.get('priority', 5),
                    reasoning=item.get('reasoning', ''),
                    parameters=item.get('parameters', {})
                )
                subgoals.append(subgoal)
            except Exception as e:
                print(f"Error parsing subgoal item {item}: {e}")
                continue

        self.subgoal_history.extend(subgoals)
        return subgoals

    def validate_subgoal(
        self,
        subgoal: Subgoal,
        env_state: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """
        Validate if a subgoal is feasible given current environment state

        Args:
            subgoal: Subgoal to validate
            env_state: Current environment state

        Returns:
            (is_valid, reason)
        """
        current_page = env_state.get('current_page', 'home')
        num_search_results = env_state.get('num_search_results', 0)
        cart_size = env_state.get('cart_size', 0)

        # Validate based on action type
        if subgoal.action_type == 'search':
            if current_page != 'home' and current_page != 'search_results':
                return False, "Cannot search from current page"
            return True, "Valid"

        elif subgoal.action_type == 'click':
            if current_page == 'home':
                return False, "No items to click on home page"
            if current_page == 'search_results' and num_search_results == 0:
                return False, "No search results to click"
            return True, "Valid"

        elif subgoal.action_type == 'add_to_cart':
            if current_page != 'item_page':
                return False, "Can only add to cart from item page"
            return True, "Valid"

        elif subgoal.action_type == 'checkout':
            if cart_size == 0:
                return False, "Cart is empty, cannot checkout"
            return True, "Valid"

        else:
            # Unknown action type, allow it
            return True, "Unknown action type, allowing"

    def reset(self):
        """Reset subgoal history"""
        self.subgoal_history = []


class SubgoalMapper:
    """
    Maps abstract subgoals to concrete action sequences
    """

    def __init__(self):
        self.mapping_history = []

    def map_to_actions(
        self,
        subgoal: Subgoal,
        env_state: Dict[str, Any]
    ) -> List[int]:
        """
        Map a subgoal to a sequence of executable actions

        Args:
            subgoal: Subgoal to map
            env_state: Current environment state

        Returns:
            List of action IDs
        """
        actions = []

        if subgoal.action_type == 'search':
            # Search action
            actions = [WebShopAction.SEARCH]

        elif subgoal.action_type == 'click':
            # Click item action
            item_index = subgoal.parameters.get('item_index', 0)

            # Ensure item_index is within valid range
            if item_index < 0:
                item_index = 0
            elif item_index > 9:
                item_index = 9

            click_action = WebShopAction.CLICK_ITEM_0 + item_index
            actions = [click_action]

        elif subgoal.action_type == 'click_description':
            actions = [WebShopAction.CLICK_DESCRIPTION]

        elif subgoal.action_type == 'click_features':
            actions = [WebShopAction.CLICK_FEATURES]

        elif subgoal.action_type == 'click_reviews':
            actions = [WebShopAction.CLICK_REVIEWS]

        elif subgoal.action_type == 'click_back':
            actions = [WebShopAction.CLICK_BACK]

        elif subgoal.action_type == 'add_to_cart':
            # Add to cart action
            actions = [WebShopAction.ADD_TO_CART]

        elif subgoal.action_type == 'checkout':
            # Checkout action
            actions = [WebShopAction.CHECKOUT]

        elif subgoal.action_type == 'buy_now':
            # Buy now action
            actions = [WebShopAction.BUY_NOW]

        else:
            # Default: try to interpret from description
            actions = self._infer_actions_from_description(subgoal.description)

        # Record mapping
        self.mapping_history.append({
            'subgoal': subgoal,
            'actions': actions,
            'env_state': env_state
        })

        return actions

    def _infer_actions_from_description(self, description: str) -> List[int]:
        """
        Infer actions from subgoal description text

        Args:
            description: Subgoal description

        Returns:
            List of action IDs
        """
        description_lower = description.lower()

        if 'search' in description_lower:
            return [WebShopAction.SEARCH]
        elif 'click' in description_lower and 'item' in description_lower:
            return [WebShopAction.CLICK_ITEM_0]
        elif 'add' in description_lower and 'cart' in description_lower:
            return [WebShopAction.ADD_TO_CART]
        elif 'checkout' in description_lower or 'buy' in description_lower:
            return [WebShopAction.CHECKOUT]
        elif 'back' in description_lower:
            return [WebShopAction.CLICK_BACK]
        else:
            # Default to search
            return [WebShopAction.SEARCH]

    def reset(self):
        """Reset mapping history"""
        self.mapping_history = []


class SubgoalVerifier:
    """
    Verifies subgoal completion based on trajectory and environment state
    """

    def __init__(self):
        self.completion_history = []

    def is_completed(
        self,
        subgoal: Subgoal,
        trajectory: List[Tuple],
        final_state: Dict[str, Any]
    ) -> Tuple[bool, str, float]:
        """
        Verify if a subgoal has been completed

        Args:
            subgoal: Subgoal to verify
            trajectory: List of (obs, action, reward, done, truncated, info) tuples
            final_state: Final environment state after executing subgoal

        Returns:
            (is_completed, reason, confidence)
        """
        if len(trajectory) == 0:
            return False, "No actions executed", 0.0

        # Check based on action type
        if subgoal.action_type == 'search':
            # Search is complete if we have search results
            num_results = final_state.get('num_search_results', 0)
            if num_results > 0:
                return True, f"Search completed with {num_results} results", 0.9
            else:
                return False, "Search returned no results", 0.3

        elif subgoal.action_type == 'click':
            # Click is complete if page changed
            current_page = final_state.get('current_page', '')
            if current_page == 'item_page':
                return True, "Successfully navigated to item page", 0.9
            else:
                return False, "Did not reach item page", 0.3

        elif subgoal.action_type == 'add_to_cart':
            # Add to cart is complete if cart size increased
            cart_size = final_state.get('cart_size', 0)
            if cart_size > 0:
                return True, "Item added to cart", 1.0
            else:
                return False, "Cart still empty", 0.0

        elif subgoal.action_type == 'checkout':
            # Checkout is complete if we got positive reward
            total_reward = sum(t[2] for t in trajectory)  # t[2] is reward
            if total_reward > 0:
                return True, "Checkout successful", 1.0
            else:
                return False, "Checkout did not complete", 0.0

        else:
            # For unknown action types, check if any reward was received
            total_reward = sum(t[2] for t in trajectory)
            if total_reward > 0:
                return True, "Positive reward received", 0.5
            else:
                return False, "No progress detected", 0.2

    def reset(self):
        """Reset completion history"""
        self.completion_history = []


class HierarchicalRewardShaper:
    """
    Shapes rewards based on subgoal completion and hierarchical structure
    """

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}

        # Reward shaping parameters
        self.subgoal_completion_bonus = self.config.get('subgoal_completion_bonus', 1.0)
        self.progress_reward_weight = self.config.get('progress_reward_weight', 0.1)
        self.env_reward_weight = self.config.get('env_reward_weight', 1.0)

    def shape_reward(
        self,
        env_reward: float,
        subgoal: Subgoal,
        trajectory: List[Tuple],
        final_state: Dict[str, Any]
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Shape reward based on subgoal progress

        Args:
            env_reward: Original environment reward
            subgoal: Current subgoal being executed
            trajectory: Trajectory of actions taken
            final_state: Current environment state

        Returns:
            (shaped_reward, reward_info)
        """
        shaped_reward = env_reward * self.env_reward_weight
        reward_info = {
            'env_reward': env_reward,
            'subgoal_bonus': 0.0,
            'progress_bonus': 0.0
        }

        # Add progress reward based on subgoal type
        progress_bonus = self._compute_progress_bonus(subgoal, final_state)
        shaped_reward += progress_bonus * self.progress_reward_weight
        reward_info['progress_bonus'] = progress_bonus

        # Add completion bonus if subgoal is complete
        verifier = SubgoalVerifier()
        is_complete, reason, confidence = verifier.is_completed(subgoal, trajectory, final_state)

        if is_complete:
            completion_bonus = self.subgoal_completion_bonus * confidence
            shaped_reward += completion_bonus
            reward_info['subgoal_bonus'] = completion_bonus

        return shaped_reward, reward_info

    def _compute_progress_bonus(
        self,
        subgoal: Subgoal,
        state: Dict[str, Any]
    ) -> float:
        """
        Compute progress bonus for partial subgoal completion

        Args:
            subgoal: Current subgoal
            state: Current state

        Returns:
            Progress bonus value
        """
        if subgoal.action_type == 'search':
            # Reward for having search results
            num_results = state.get('num_search_results', 0)
            return 0.1 if num_results > 0 else 0.0

        elif subgoal.action_type == 'click':
            # Reward for being on item page
            current_page = state.get('current_page', '')
            return 0.1 if current_page == 'item_page' else 0.0

        elif subgoal.action_type == 'add_to_cart':
            # Reward for having items in cart
            cart_size = state.get('cart_size', 0)
            return 0.2 if cart_size > 0 else 0.0

        else:
            return 0.0

"""
LLM High-Level Planner
Uses large language models to generate high-level subgoals for hierarchical RL
"""

import os
from typing import List, Dict, Any, Optional
import openai
from openai import OpenAI


class LLMPlanner:
    """
    LLM High-Level Planner
    Generates subgoals based on task instructions and environment state
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize LLM Planner

        Args:
            config: Configuration dict with LLM parameters
        """
        self.config = config
        self.temperature = config.get('temperature', 0.7)
        self.max_tokens = config.get('max_tokens', 2048)
        self.chain_of_thought = config.get('chain_of_thought', True)

        # Get provider configuration
        self.provider = config.get('provider', 'claude')
        provider_config = config.get(self.provider, {})

        self.api_key = provider_config.get('api_key', '')
        self.model_name = provider_config.get('model', 'claude-3-7-sonnet-20250219')
        self.base_url = config.get('base_url', 'https://tbnx.plus7.plus/v1')

        # Initialize OpenAI-compatible client
        if self.api_key:
            self.client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            self.api_available = True
            print(f"LLM Planner initialized with {self.provider} ({self.model_name})")
        else:
            print(f"Warning: API key not found for {self.provider}. LLM planner will use mock mode.")
            self.client = None
            self.api_available = False

        # Conversation history
        self.conversation_history = []

    def generate_subgoals(
        self,
        task_instruction: str,
        current_state: str,
        available_actions: List[str],
        context: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate subgoals based on task and current state

        Args:
            task_instruction: Task instruction (e.g., "Buy a red T-shirt under $50")
            current_state: Current environment state description
            available_actions: List of available actions
            context: Additional context information

        Returns:
            List of subgoals, each containing:
            - subgoal: Subgoal description
            - action_type: Action type
            - priority: Priority level
            - reasoning: Reasoning process (if Chain-of-Thought is enabled)
        """
        if not self.api_available:
            return self._generate_mock_subgoals(task_instruction)

        # Build prompt
        prompt = self._build_prompt(
            task_instruction,
            current_state,
            available_actions,
            context
        )

        try:
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )

            # Parse response
            subgoals = self._parse_llm_response(response.choices[0].message.content)

            # Record conversation history
            self.conversation_history.append({
                "task": task_instruction,
                "state": current_state,
                "subgoals": subgoals
            })

            return subgoals

        except Exception as e:
            print(f"Error calling LLM API: {e}")
            return self._generate_mock_subgoals(task_instruction)

    def _build_prompt(
        self,
        task_instruction: str,
        current_state: str,
        available_actions: List[str],
        context: Optional[str]
    ) -> str:
        """Build prompt for LLM"""
        prompt_parts = [
            f"Task Instruction: {task_instruction}",
            f"\nCurrent State: {current_state}",
            f"\nAvailable Actions: {', '.join(available_actions)}"
        ]

        if context:
            prompt_parts.append(f"\nAdditional Context: {context}")

        if self.chain_of_thought:
            prompt_parts.append(
                "\nThink step-by-step and generate subgoals as a JSON array."
                "\n\nIMPORTANT: Return ONLY valid JSON. Each subgoal MUST be an object with these fields:"
                "\n- subgoal: string (description)"
                "\n- action_type: string (must be one of: search, click, click_description, click_features, click_reviews, click_back, add_to_cart, checkout)"
                "\n- priority: integer (1-10)"
                "\n- reasoning: string (why needed)"
                "\n\nExample format:"
                '\n[{"subgoal": "Search for product", "action_type": "search", "priority": 10, "reasoning": "Find items"}]'
                "\n\nDo NOT return plain text. Return ONLY the JSON array."
            )
        else:
            prompt_parts.append(
                "\nGenerate subgoals as a JSON array with objects containing: subgoal, action_type, priority, reasoning fields."
                "\nReturn ONLY valid JSON."
            )

        return "\n".join(prompt_parts)

    def _get_system_prompt(self) -> str:
        """Get system prompt"""
        return """You are an intelligent task planner for an AI agent navigating a web shopping environment.

Your role is to:
1. Analyze the given task instruction
2. Understand the current environment state
3. Generate a sequence of actionable subgoals that will lead to task completion
4. Consider the available actions when planning

Key principles:
- Break down complex tasks into simple, executable subgoals
- Ensure subgoals are ordered logically
- Each subgoal should be specific and actionable
- Consider edge cases and potential failures
- Provide clear reasoning for each subgoal

IMPORTANT: You MUST use ONLY these action types:
- "search": Search for products (first step)
- "click": Click on items, links, or filters
- "click_description": View product description
- "click_features": View product features
- "click_reviews": View product reviews
- "click_back": Go back to previous page
- "add_to_cart": Add item to shopping cart
- "checkout": Complete purchase

Output format: JSON array of subgoal objects. Each object MUST have these exact fields:
{
  "subgoal": "clear description of what to do",
  "action_type": "one of the action types above (REQUIRED)",
  "priority": 10,  // integer 1-10 (higher = more important)
  "reasoning": "explanation of why this subgoal is needed"
}

Example:
[
  {
    "subgoal": "Search for red t-shirt",
    "action_type": "search",
    "priority": 10,
    "reasoning": "First need to find matching products"
  },
  {
    "subgoal": "Click on first search result",
    "action_type": "click",
    "priority": 9,
    "reasoning": "Need to view product details"
  },
  {
    "subgoal": "Add selected item to cart",
    "action_type": "add_to_cart",
    "priority": 8,
    "reasoning": "Prepare for purchase"
  }
]
"""

    def _parse_llm_response(self, response_text: str) -> List[Dict[str, Any]]:
        """
        Parse LLM response text into structured subgoal list

        Args:
            response_text: Raw text returned by LLM

        Returns:
            Parsed subgoal list
        """
        import json
        import re

        try:
            # Try to parse JSON directly
            # Find JSON array
            json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                subgoals = json.loads(json_str)
                return subgoals
            else:
                raise ValueError("No JSON array found in response")

        except Exception as e:
            print(f"Error parsing LLM response: {e}")
            print(f"Response text: {response_text}")
            # Return default subgoal
            return [{
                "subgoal": "Search for the target item",
                "action_type": "search",
                "priority": 10,
                "reasoning": "First step is to find the item"
            }]

    def _generate_mock_subgoals(self, task_instruction: str) -> List[Dict[str, Any]]:
        """
        Generate mock subgoals (used when API is not available)

        Args:
            task_instruction: Task instruction

        Returns:
            Mock subgoal list
        """
        # Simple heuristic rule to generate subgoals
        mock_subgoals = [
            {
                "subgoal": "Search for the target item",
                "action_type": "search",
                "priority": 10,
                "reasoning": "Need to find the item first"
            },
            {
                "subgoal": "Review search results and select matching item",
                "action_type": "click",
                "priority": 9,
                "reasoning": "Need to examine available options"
            },
            {
                "subgoal": "Verify item details match requirements",
                "action_type": "click",
                "priority": 8,
                "reasoning": "Ensure item meets all criteria"
            },
            {
                "subgoal": "Add item to shopping cart",
                "action_type": "add_to_cart",
                "priority": 7,
                "reasoning": "Prepare for purchase"
            },
            {
                "subgoal": "Complete checkout process",
                "action_type": "checkout",
                "priority": 10,
                "reasoning": "Finalize the purchase"
            }
        ]

        return mock_subgoals

    def adjust_subgoals(
        self,
        current_subgoals: List[Dict[str, Any]],
        feedback: str,
        new_state: str
    ) -> List[Dict[str, Any]]:
        """
        Dynamically adjust subgoals based on execution feedback

        Args:
            current_subgoals: Current subgoal list
            feedback: Execution feedback (success/failure/partial)
            new_state: New environment state

        Returns:
            Adjusted subgoal list
        """
        if not self.api_available:
            # Simple heuristic adjustment
            return current_subgoals[1:]  # Remove first subgoal

        try:
            prompt = f"""Current subgoals: {current_subgoals}

Execution feedback: {feedback}
New state: {new_state}

Based on this feedback, should we:
1. Continue with the current plan
2. Modify remaining subgoals
3. Generate new subgoals

Provide updated subgoals as a JSON array."""

            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )

            adjusted_subgoals = self._parse_llm_response(
                response.choices[0].message.content
            )
            return adjusted_subgoals

        except Exception as e:
            print(f"Error adjusting subgoals: {e}")
            return current_subgoals[1:]  # Fallback: remove first subgoal

    def reset(self):
        """Reset planner state"""
        self.conversation_history = []

    def get_history(self) -> List[Dict[str, Any]]:
        """Get conversation history"""
        return self.conversation_history

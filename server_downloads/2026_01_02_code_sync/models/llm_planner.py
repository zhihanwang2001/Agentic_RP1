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

        # Get LLM configuration
        llm_config = config.get('llm', {})
        self.temperature = llm_config.get('temperature', 0.7)
        self.max_tokens = llm_config.get('max_tokens', 2048)
        self.chain_of_thought = llm_config.get('chain_of_thought', True)

        # Get provider configuration
        self.provider = llm_config.get('provider', 'claude')
        provider_config = llm_config.get(self.provider, {})

        self.api_key = provider_config.get('api_key', '')
        self.model_name = provider_config.get('model', 'claude-3-7-sonnet-20250219')
        self.base_url = llm_config.get('base_url', 'https://tbnx.plus7.plus/v1')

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
                "\n- action_type: string (MUST be one of: search, click, add_to_cart, checkout, back)"
                "\n  * search: search for products"
                "\n  * click: click on a product from search results"
                "\n  * add_to_cart: add current product to cart"
                "\n  * checkout: complete the purchase"
                "\n  * back: go back to previous page"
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
        """Get system prompt (optimized with Few-shot examples for improved consistency)"""
        return """You are an intelligent task planner for an AI agent navigating a web shopping environment.

CHAIN-OF-THOUGHT PLANNING (对齐README.md § 2.2):
Before generating subgoals, think step-by-step:
1. What is the final goal? (e.g., "buy a red t-shirt under $30 with good reviews")
2. What constraints exist? (price, attributes, ratings)
3. What are the necessary stages? (search → filter → examine → verify → purchase)
4. What could go wrong? (no results, wrong item, out of stock)

Key principles:
- ALWAYS break down tasks into 5-8 executable subgoals (NEVER just 1-2!)
- Even simple tasks need multiple verification and purchase steps
- Ensure subgoals form a COMPLETE plan: search → select → verify → add to cart → checkout
- Each subgoal should be specific, actionable, and verifiable
- Use Chain-of-Thought: explain WHY each subgoal is necessary

IMPORTANT: You MUST use ONLY these action types:
- "search": Search for products (first step)
- "click": Click on items, links, or filters
- "click_description": View product description
- "click_features": View product features
- "click_reviews": View product reviews
- "click_back": Go back to previous page
- "add_to_cart": Add item to shopping cart
- "checkout": Complete purchase

Output format: JSON array with EXACTLY 5-8 subgoal objects. Each object MUST have these exact fields:
{
  "subgoal": "clear description of what to do",
  "action_type": "one of the action types above (REQUIRED)",
  "priority": 10,  // integer 1-10 (higher = more important)
  "reasoning": "explanation of why this subgoal is needed"
}

FEW-SHOT EXAMPLES (FOLLOW THIS PATTERN):

Example 1 - Simple task:
Task: "Find a red cotton t-shirt under $30 with at least 4-star reviews"
Output (6 subgoals):
[
  {
    "subgoal": "Search for red cotton t-shirt",
    "action_type": "search",
    "priority": 10,
    "reasoning": "Need to find products matching the color and material"
  },
  {
    "subgoal": "Filter results by price under $30",
    "action_type": "click",
    "priority": 9,
    "reasoning": "Narrow down options to budget-friendly items"
  },
  {
    "subgoal": "Select a product with good ratings",
    "action_type": "click",
    "priority": 8,
    "reasoning": "Choose a product that meets the 4-star requirement"
  },
  {
    "subgoal": "Check product reviews to verify quality",
    "action_type": "click_reviews",
    "priority": 7,
    "reasoning": "Confirm the product actually has good reviews"
  },
  {
    "subgoal": "Add selected t-shirt to cart",
    "action_type": "add_to_cart",
    "priority": 6,
    "reasoning": "Prepare the item for purchase"
  },
  {
    "subgoal": "Complete checkout to finalize purchase",
    "action_type": "checkout",
    "priority": 5,
    "reasoning": "Complete the transaction"
  }
]

Example 2 - Medium complexity task:
Task: "Find blue jeans in size 32x32, straight fit, made of denim under $60"
Output (7 subgoals):
[
  {
    "subgoal": "Search for blue jeans",
    "action_type": "search",
    "priority": 10,
    "reasoning": "Initial search to find jeans products"
  },
  {
    "subgoal": "Filter by size 32x32",
    "action_type": "click",
    "priority": 9,
    "reasoning": "Narrow down to the requested size"
  },
  {
    "subgoal": "Filter by straight fit style",
    "action_type": "click",
    "priority": 8,
    "reasoning": "Ensure the fit matches requirements"
  },
  {
    "subgoal": "Select a product under $60",
    "action_type": "click",
    "priority": 7,
    "reasoning": "Choose a product within budget"
  },
  {
    "subgoal": "View product description to verify denim material",
    "action_type": "click_description",
    "priority": 6,
    "reasoning": "Confirm the material is denim as required"
  },
  {
    "subgoal": "Add jeans to shopping cart",
    "action_type": "add_to_cart",
    "priority": 5,
    "reasoning": "Prepare for purchase"
  },
  {
    "subgoal": "Proceed to checkout",
    "action_type": "checkout",
    "priority": 4,
    "reasoning": "Finalize the purchase"
  }
]

Example 3 - Complex task:
Task: "I want a facial cleanser for sensitive skin, fragrance-free, 8oz bottle under $20"
Output (8 subgoals):
[
  {
    "subgoal": "Search for facial cleanser for sensitive skin",
    "action_type": "search",
    "priority": 10,
    "reasoning": "Find products in the facial cleanser category for sensitive skin"
  },
  {
    "subgoal": "Filter results for fragrance-free options",
    "action_type": "click",
    "priority": 9,
    "reasoning": "Fragrance-free is critical for sensitive skin"
  },
  {
    "subgoal": "Filter by price under $20",
    "action_type": "click",
    "priority": 8,
    "reasoning": "Stay within budget constraint"
  },
  {
    "subgoal": "Select a product that appears to meet criteria",
    "action_type": "click",
    "priority": 7,
    "reasoning": "Choose a promising candidate"
  },
  {
    "subgoal": "Check product features to verify 8oz size",
    "action_type": "click_features",
    "priority": 6,
    "reasoning": "Confirm the bottle size matches requirement"
  },
  {
    "subgoal": "Read product description to ensure fragrance-free",
    "action_type": "click_description",
    "priority": 5,
    "reasoning": "Double-check fragrance-free claim"
  },
  {
    "subgoal": "Add cleanser to cart",
    "action_type": "add_to_cart",
    "priority": 4,
    "reasoning": "Prepare for checkout"
  },
  {
    "subgoal": "Complete checkout process",
    "action_type": "checkout",
    "priority": 3,
    "reasoning": "Finalize purchase"
  }
]

CRITICAL REMINDER:
- ALWAYS generate 5-8 subgoals, NEVER just 1-2
- ALWAYS include the final checkout step
- ALWAYS include verification steps (check description/features/reviews)
- Follow the pattern shown in examples above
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

    def replan(
        self,
        original_goal: str,
        completed_subgoals: List[Dict[str, Any]],
        failed_subgoal: Dict[str, Any],
        current_state: str,
        failure_reason: str = ""
    ) -> List[Dict[str, Any]]:
        """
        🎯 CORE INNOVATION #1: Dynamic Replanning

        When a subgoal fails, generate NEW subgoals based on:
        - Original task goal
        - What has been completed
        - What failed and why
        - Current environment state

        This is the KEY difference from Exp#6 (static planning).

        Args:
            original_goal: The original task instruction
            completed_subgoals: List of successfully completed subgoals
            failed_subgoal: The subgoal that just failed
            current_state: Current environment observation
            failure_reason: Why the subgoal failed

        Returns:
            New list of subgoals to achieve the original goal
        """
        if not self.api_available:
            print("Warning: Replanning requires LLM API. Using fallback.")
            return self._fallback_replan(original_goal, completed_subgoals)

        try:
            # Construct replan prompt
            completed_str = "\n".join([
                f"{i+1}. {sg.get('subgoal', 'N/A')} ({sg.get('action_type', 'N/A')}) - ✓ COMPLETED"
                for i, sg in enumerate(completed_subgoals)
            ])

            failed_str = f"{failed_subgoal.get('subgoal', 'N/A')} ({failed_subgoal.get('action_type', 'N/A')}) - ✗ FAILED"
            if failure_reason:
                failed_str += f"\nReason: {failure_reason}"

            prompt = f"""DYNAMIC REPLANNING TASK

Original Goal: {original_goal}

Execution History:
{completed_str if completed_str else "(No subgoals completed yet)"}

Failed Subgoal:
{failed_str}

Current State:
{current_state}

TASK: Generate NEW subgoals to achieve the original goal, considering:
1. What has already been completed
2. Why the last subgoal failed
3. The current environment state
4. Alternative approaches to achieve the goal

Generate 3-6 NEW subgoals as a JSON array, starting from the current state.
Each subgoal should include:
- "subgoal": clear description
- "action_type": MUST be one of [search, click, add_to_cart, checkout, back]
  * search: search for products
  * click: click on a product from search results
  * add_to_cart: add current product to cart
  * checkout: complete the purchase
  * back: go back to previous page
- "priority": 1-5
- "reasoning": why this subgoal helps recover from failure

CRITICAL:
- DO NOT repeat failed actions
- Consider alternative products if the current one doesn't match
- ALWAYS end with checkout if task requires purchase
- Be adaptive based on current state

Return ONLY the JSON array."""

            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )

            new_subgoals = self._parse_llm_response(
                response.choices[0].message.content
            )

            print(f"✓ Replanned: Generated {len(new_subgoals)} new subgoals")
            return new_subgoals

        except Exception as e:
            print(f"Error during replanning: {e}")
            return self._fallback_replan(original_goal, completed_subgoals)

    def _fallback_replan(
        self,
        original_goal: str,
        completed_subgoals: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Fallback replanning when LLM is not available

        Simple strategy:
        1. Try alternative product (click_item_1 instead of click_item_0)
        2. Add checkout if not completed
        """
        fallback_subgoals = [
            {
                "subgoal": "Try alternative product",
                "action_type": "click",
                "priority": 3,
                "reasoning": "Previous product may not match, try next option"
            },
            {
                "subgoal": "Check product details",
                "action_type": "click_description",
                "priority": 2,
                "reasoning": "Verify product matches requirements"
            },
            {
                "subgoal": "Add to cart",
                "action_type": "add_to_cart",
                "priority": 1,
                "reasoning": "Add selected product to cart"
            },
            {
                "subgoal": "Complete purchase",
                "action_type": "checkout",
                "priority": 1,
                "reasoning": "Finalize the purchase"
            }
        ]
        return fallback_subgoals

    def generate_tactical_action(
        self,
        observation: str,
        subgoal: str,
        available_actions: List[str],
        action_history: Optional[List[str]] = None
    ) -> str:
        """
        🎯 TACTICAL LLM: Generate single action for current step

        This is used as an intelligent fallback when RL confidence is low.
        Unlike strategic planning (generate_subgoals), this generates ONE action
        for the CURRENT state to achieve the CURRENT subgoal.

        Args:
            observation: Current environment observation
            subgoal: Current subgoal to achieve
            available_actions: List of available actions (e.g., product IDs, clickable elements)
            action_history: Recent actions taken (for loop detection)

        Returns:
            Single action string (e.g., "click[b008qyogz2]" or "search[red t-shirt]")
        """
        if not self.api_available:
            # Fallback: return first available action
            if available_actions:
                return available_actions[0]
            return "search"

        try:
            # Extract subgoal text if it's a dict
            if isinstance(subgoal, dict):
                subgoal_text = subgoal.get('subgoal', str(subgoal))
            else:
                subgoal_text = str(subgoal)

            # Build tactical action prompt
            prompt_parts = [
                f"Current Observation:\n{observation[:1000]}",  # Limit length
                f"\nCurrent Subgoal: {subgoal_text}",
                f"\nAvailable Actions:\n{chr(10).join(available_actions[:20])}"  # Show up to 20 actions
            ]

            if action_history:
                recent_actions = action_history[-5:]  # Last 5 actions
                prompt_parts.append(f"\nRecent Actions:\n{chr(10).join(recent_actions)}")

            prompt_parts.append("""
Task: Select ONE action from the available actions list that BEST helps achieve the current subgoal.

CRITICAL RULES:
1. Your response MUST be EXACTLY one of the available actions listed above
2. Choose the action most semantically related to the subgoal
3. DO NOT make up new actions - only select from the list
4. DO NOT repeat recent actions if they didn't work
5. For search subgoals: Look for 'search' actions
6. For product selection: Choose product IDs that match the description
7. For navigation: Choose 'prev'/'next'/'back' actions
8. For purchase: Choose 'buy' or 'add to cart' actions

Return ONLY the action string, nothing else. No explanation, no JSON, just the action.

Example responses:
- click[b008qyogz2]
- search[red cotton t-shirt]
- buy_now
- prev
""")

            prompt = "\n".join(prompt_parts)

            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are a tactical action selector. Select the single best action from available options."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,  # Lower temperature for more deterministic selection
                max_tokens=50  # We only need a short action string
            )

            # Parse response - extract the action
            action_text = response.choices[0].message.content.strip()

            # Validate that the action is in available_actions
            # Clean up the response (remove quotes, extra whitespace)
            action_text = action_text.strip('"\'')

            # If the LLM returned a valid action from the list, use it
            if action_text in available_actions:
                return action_text

            # Otherwise, try to find the closest match (fuzzy matching)
            for avail_action in available_actions:
                if action_text.lower() in avail_action.lower() or avail_action.lower() in action_text.lower():
                    return avail_action

            # If no match found, return the first available action as fallback
            print(f"Warning: LLM returned invalid action '{action_text}', using first available action")
            return available_actions[0] if available_actions else "search"

        except Exception as e:
            print(f"Error generating tactical action: {e}")
            # Fallback: return first available action
            return available_actions[0] if available_actions else "search"

    def reset(self):
        """Reset planner state"""
        self.conversation_history = []

    def get_history(self) -> List[Dict[str, Any]]:
        """Get conversation history"""
        return self.conversation_history

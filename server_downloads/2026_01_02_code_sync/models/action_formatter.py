"""
Real WebShop Action Formatter
Converts abstract actions to Real WebShop's expected format

Key Responsibilities:
1. Extract search query from LLM subgoal text
2. Map click_item_X to actual ASIN codes from available actions
3. Convert abstract action types to WebShop-compatible formats
4. Bridge the gap between our action generation system and WebShop API
"""

from typing import Dict, List, Any, Optional, Tuple
import re


class RealWebShopActionFormatter:
    """
    Formats abstract actions to Real WebShop's expected format

    Action Format Mapping:
    - 'search' → 'search[query extracted from subgoal]'
    - 'click_item_0' → 'click[ASIN]' or 'click[item - product name]'
    - 'add_to_cart' → 'click[add to cart]'
    - 'checkout' → 'click[buy now]'
    - 'back' → 'click[< prev]' or 'click[back to search]'
    """

    def __init__(self, env):
        """
        Initialize Action Formatter

        Args:
            env: WebShop environment instance (for get_available_actions())
        """
        self.env = env

        # Action prefixes to remove when extracting queries
        self.search_prefixes = [
            'search for ', 'find ', 'look for ', 'search ',
            'locate ', 'browse for ', 'get '
        ]

    def format_action(
        self,
        abstract_action: str,
        subgoal: Dict[str, Any],
        current_obs: str = "",
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Convert abstract action to Real WebShop format

        Args:
            abstract_action: Abstract action from RL/semantic mapper
                           (e.g., 'search', 'click_item_0', 'checkout')
            subgoal: LLM subgoal dict containing semantic information
            current_obs: Current observation (for context-aware formatting)
            context: Additional context like task instruction

        Returns:
            Formatted action string for Real WebShop

        Examples:
            format_action('search', {'subgoal': 'Search for red t-shirt'})
            → 'search[red t-shirt]'

            format_action('click_item_0', {...}, available=['B07XYZ123', ...])
            → 'click[B07XYZ123]'

            format_action('checkout', {...})
            → 'click[buy now]'
        """
        context = context or {}

        # Get available actions from environment (if Real WebShop)
        available_actions = []
        if hasattr(self.env, 'get_available_actions'):
            try:
                result = self.env.get_available_actions()
                # WebShop returns dict: {'has_search_bar': bool, 'clickables': list}
                if isinstance(result, dict) and 'clickables' in result:
                    available_actions = result['clickables']
                elif isinstance(result, list):
                    available_actions = result
                else:
                    available_actions = []
            except:
                available_actions = []

        # --- Format based on action type ---

        if abstract_action == 'search':
            return self._format_search(subgoal, context)

        elif abstract_action.startswith('click_item_'):
            return self._format_click_item(abstract_action, available_actions)

        elif abstract_action == 'add_to_cart':
            return self._format_add_to_cart(available_actions)

        elif abstract_action == 'checkout':
            return self._format_checkout(available_actions)

        elif abstract_action == 'back':
            return self._format_back(available_actions)

        elif abstract_action == 'click':
            # 🔧 FIX: Handle generic 'click' action - try to find appropriate target
            return self._format_generic_click(subgoal, available_actions, current_obs)

        else:
            # Unknown action - try to pass through or use best guess
            # For Real WebShop, most actions need click[] wrapper
            if '[' not in abstract_action and ']' not in abstract_action:
                # Doesn't have brackets, add them
                return f'click[{abstract_action}]'
            return abstract_action

    def _format_search(self, subgoal: Dict[str, Any], context: Dict[str, Any]) -> str:
        """
        Format search action: 'search' → 'search[query]'

        Extracts query from subgoal text or task instruction
        """
        query = self._extract_search_query(subgoal, context)
        return f'search[{query}]'

    def _extract_search_query(self, subgoal: Dict[str, Any], context: Dict[str, Any]) -> str:
        """
        Extract search query from subgoal text

        Strategy:
        1. Get subgoal text: "Search for red cotton t-shirt"
        2. Remove action verb prefix: "red cotton t-shirt"
        3. Clean and validate query
        4. Fallback to task instruction if needed
        """
        subgoal_text = subgoal.get('subgoal', '')

        # Remove action verb prefixes
        query = subgoal_text.lower()
        for prefix in self.search_prefixes:
            if query.startswith(prefix):
                query = query[len(prefix):]
                break

        query = query.strip()

        # If query is empty or too short, try to extract from task instruction
        if not query or len(query) < 3:
            task = context.get('instruction', '')
            if task:
                query = self._extract_product_keywords(task)

        # If still empty, use a generic fallback
        if not query:
            query = 'product'

        return query

    def _extract_product_keywords(self, task: str) -> str:
        """
        Extract concise product keywords from task instruction

        WebShop's search engine splits queries by spaces, so we need to keep
        queries short (2-5 words) to avoid overwhelming the search with too
        many keywords.

        Strategy:
        1. Remove greetings and filler words
        2. Remove common instruction prefixes
        3. Split on clause separators to get first clause only
        4. Remove qualifiers (for X, with Y, under $Z)
        5. Extract core product name + key attributes
        6. Limit to 5 words maximum

        Examples:
        Input: "hello, i'm looking for pair of cargo pants for everyday casual wear"
        Output: "cargo pants"

        Input: "I want a red cotton t-shirt with good reviews under $30"
        Output: "red cotton t-shirt"

        Input: "Find me orange hiking boots for mountain climbing"
        Output: "orange hiking boots"
        """
        task_lower = task.lower().strip()

        # 1 & 2. Remove greetings AND prefixes iteratively (handles any combination like "Instruction: hello, i'm looking for...")
        prefixes = [
            "instruction: ",  # WebShop format prefix
            "i'm looking for ",
            "i am looking for ",
            "looking for ",
            "find me ",
            "get me ",
            "i want ",
            "i need ",
            "search for ",
            "i would like "
        ]
        greetings = ['hello,', 'hi,', 'hey,', 'hello', 'hi', 'hey']

        # Keep removing prefixes AND greetings until none match
        # This handles cases like "Instruction: hello, i'm looking for..." by removing all three
        changed = True
        while changed:
            changed = False

            # Try to remove prefixes
            for prefix in prefixes:
                if task_lower.startswith(prefix):
                    task_lower = task_lower[len(prefix):].strip()
                    changed = True
                    break

            # If no prefix removed, try to remove greetings
            if not changed:
                for greeting in greetings:
                    if task_lower.startswith(greeting):
                        task_lower = task_lower[len(greeting):].lstrip(',').strip()
                        changed = True
                        break

        # 3. Split on clause separators to get first clause only
        # This removes "but also X", "also Y", "however Z" type additions
        clause_separators = [
            ' but ', ' also ', ' however ', ' additionally ',
            ', and ', ' and ', '?', '.'
        ]
        for sep in clause_separators:
            if sep in task_lower:
                task_lower = task_lower.split(sep)[0]
                break

        # 4. Remove qualifiers and constraints using regex
        # These patterns match verbose modifiers that don't help search
        qualifier_patterns = [
            r'\s+for\s+[^,]+(?:wear|use|occasion|climbing|hiking|running|work)',  # "for everyday wear"
            r'\s+with\s+[^,]+(?:reviews|ratings|quality|stars)',                  # "with good reviews"
            r'\s+under\s+\$\d+',                                                   # "under $30"
            r'\s+and\s+price\s+[^,]+',                                             # "and price lower than"
            r'\s+that\s+(?:is|are)\s+[^,]+',                                       # "that is comfortable"
        ]
        for pattern in qualifier_patterns:
            task_lower = re.sub(pattern, '', task_lower)

        # 5. Clean up articles and common filler words
        task_lower = re.sub(r'\b(a |an |the |pair of |set of )\b', '', task_lower)

        # 6. Clean up extra whitespace and punctuation
        task_lower = re.sub(r'[,?!.]', '', task_lower)  # Remove punctuation
        task_lower = ' '.join(task_lower.split())        # Normalize whitespace

        # 7. Extract first 5 words max (to prevent overly long queries)
        # WebShop's search splits by space, so limiting words = limiting search terms
        words = task_lower.split()[:5]
        keywords = ' '.join(words)

        # 8. Fallback to generic search if extraction failed
        return keywords.strip() if keywords else 'product'

    def _format_click_item(self, abstract_action: str, available_actions: List[str]) -> str:
        """
        Format click item action: 'click_item_0' → 'click[ASIN]'

        Maps abstract index to actual ASIN from available actions

        IMPORTANT: WebShop expects format 'click[value]', not just 'value'
        """
        # Extract item index
        try:
            item_idx = int(abstract_action.split('_')[-1])
        except:
            item_idx = 0

        # Find ASIN or clickable item from available actions
        asin = self._get_asin_by_index(item_idx, available_actions)

        if asin:
            # If asin already has click[] wrapper, return as-is
            if asin.startswith('click['):
                return asin
            # WebShop requires click[] wrapper for ALL clickable elements
            return f'click[{asin}]'

        # Fallback: return generic click on first item
        return self._fallback_click(available_actions)

    def _get_asin_by_index(self, index: int, available_actions: List[str]) -> Optional[str]:
        """
        Get ASIN code from available actions by index

        Real WebShop provides clickable ASINs or 'item - product_name' format
        """
        if not available_actions:
            return None

        # Filter for ASIN-like patterns or item names
        # WebShop ASINs usually start with 'B0' followed by alphanumeric (case-insensitive)
        clickables = []
        for action in available_actions:
            # Look for ASIN patterns (B0XXXXXXX) or 'item - name' format
            # Use case-insensitive match for ASINs (e.g., 'b099231v35')
            if re.match(r'^[Bb]0[A-Za-z0-9]+$', action):
                clickables.append(action)
            elif action.startswith('item - '):
                clickables.append(action)

        # Return the one at the specified index
        if index < len(clickables):
            return clickables[index]

        # If index out of range, return last available
        if clickables:
            return clickables[-1]

        return None

    def _format_add_to_cart(self, available_actions: List[str]) -> str:
        """
        Format add to cart action: 'add_to_cart' → 'click[add to cart]'

        IMPORTANT: Returns format 'click[value]' as required by WebShop
        """
        # Search for 'add to cart' in available actions
        for action in available_actions:
            action_lower = action.lower()
            if 'add to cart' in action_lower or 'add_to_cart' in action_lower:
                # Check if already wrapped in click[]
                if action.startswith('click['):
                    return action
                return f'click[{action}]'

        # Fallback to standard format
        return 'click[add to cart]'

    def _format_checkout(self, available_actions: List[str]) -> str:
        """
        Format checkout action: 'checkout' → 'click[buy now]'

        IMPORTANT: Returns format 'click[value]' as required by WebShop
        """
        # Search for 'buy now' or 'checkout' in available actions
        for action in available_actions:
            action_lower = action.lower()
            if 'buy now' in action_lower:
                if action.startswith('click['):
                    return action
                return f'click[{action}]'
            if 'checkout' in action_lower:
                if action.startswith('click['):
                    return action
                return f'click[{action}]'

        # Fallback to standard format
        return 'click[buy now]'

    def _format_back(self, available_actions: List[str]) -> str:
        """
        Format back action: 'back' → 'click[< prev]' or 'click[back to search]'

        IMPORTANT: Returns format 'click[value]' as required by WebShop
        """
        # Search for back button in available actions
        for action in available_actions:
            action_lower = action.lower()
            if 'prev' in action_lower or 'back' in action_lower:
                if action.startswith('click['):
                    return action
                return f'click[{action}]'

        # Fallback to standard format
        return 'click[< prev]'

    def _fallback_click(self, available_actions: List[str]) -> str:
        """
        Fallback: click first available clickable item

        IMPORTANT: Returns format 'click[value]' as required by WebShop
        """
        # Look for any clickable that might be a product
        for action in available_actions:
            # Use case-insensitive match for ASINs (e.g., 'b099231v35')
            if re.match(r'^[Bb]0[A-Za-z0-9]+$', action) or action.startswith('item - '):
                return f'click[{action}]'

        # Last resort: return first available action (wrapped in click[])
        if available_actions:
            action = available_actions[0]
            if action.startswith('click['):
                return action  # Already formatted
            return f'click[{action}]'

        # Absolute last resort
        return 'click[item]'

    def _format_generic_click(
        self,
        subgoal: Dict[str, Any],
        available_actions: List[str],
        current_obs: str
    ) -> str:
        """
        🔧 FIX: Handle generic 'click' action when LLM doesn't specify target

        Strategy:
        1. Check if subgoal mentions specific product/item to click
        2. Look for available clickable items in current page
        3. Fallback to first available product

        This fixes the bug where action_type='click' was generating 'click[click]'
        """
        subgoal_text = subgoal.get('subgoal', '').lower()

        # Try to find product ASIN or "item -" pattern in available actions
        for action in available_actions:
            # Look for ASIN codes (B0XXXXXXX format)
            if re.match(r'^[Bb]0[A-Za-z0-9]+$', action):
                return f'click[{action}]'
            # Look for "item - product name" format
            if action.startswith('item - '):
                return f'click[{action}]'

        # Check for special WebShop controls
        for action in available_actions:
            # If subgoal mentions details/features/description
            if any(word in subgoal_text for word in ['detail', 'feature', 'description', 'examine']):
                if 'features' in action or 'description' in action:
                    return f'click[{action}]'

        # Fallback: use first clickable action
        if available_actions:
            action = available_actions[0]
            if action.startswith('click['):
                return action  # Already formatted
            return f'click[{action}]'

        # Last resort: generic click
        return 'click[item]'

    def is_real_webshop_mode(self) -> bool:
        """Check if environment is using Real WebShop (not mock)"""
        if hasattr(self.env, 'webshop_available'):
            return self.env.webshop_available
        return False

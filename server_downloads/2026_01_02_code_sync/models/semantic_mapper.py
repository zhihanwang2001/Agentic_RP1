"""
Semantic Subgoal Mapper
Maps natural language subgoals to concrete actions using semantic similarity

Core Research Point: TODO 2.3 - Intelligent subgoal mapping
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from openai import OpenAI


class SemanticMapper:
    """
    Semantic-based subgoal-to-action mapper
    Uses embedding similarity to find the most appropriate action for each subgoal
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Semantic Mapper

        Args:
            config: Configuration dict with LLM/embedding parameters
        """
        self.config = config
        self.use_embeddings = config.get('use_semantic_mapping', True)

        # Initialize OpenAI client for embeddings
        if self.use_embeddings:
            # Try to get from llm config structure first
            llm_config = config.get('llm', {})

            # Priority 1: Use alibaba_cloud config for embeddings
            if 'alibaba_cloud' in llm_config:
                alibaba_config = llm_config.get('alibaba_cloud', {})
                self.api_key = alibaba_config.get('api_key', '')
                self.base_url = alibaba_config.get('base_url', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
                self.embedding_model = alibaba_config.get('embedding_model', 'text-embedding-v4')
            # Priority 2: Try top-level alibaba_cloud
            elif 'alibaba_cloud' in config:
                alibaba_config = config.get('alibaba_cloud', {})
                self.api_key = alibaba_config.get('api_key', '')
                self.base_url = alibaba_config.get('base_url', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
                self.embedding_model = alibaba_config.get('embedding_model', 'text-embedding-v4')
            # Priority 3: Fallback to provider-based config
            else:
                provider = llm_config.get('provider', 'claude')
                provider_config = llm_config.get(provider, {})
                self.api_key = provider_config.get('api_key', '')
                self.base_url = llm_config.get('base_url', 'https://tbnx.plus7.plus/v1')
                self.embedding_model = 'text-embedding-3-small'  # OpenAI default

            if self.api_key:
                self.client = OpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url
                )
                self.embeddings_available = True
                print(f"Semantic Mapper initialized with {self.embedding_model}")
            else:
                print("Warning: No API key found. Falling back to rule-based mapping.")
                self.embeddings_available = False
        else:
            self.embeddings_available = False
            print("Semantic Mapper initialized with rule-based matching (no embeddings)")

        # Action semantic descriptions for WebShop environment
        self.action_descriptions = self._build_action_descriptions()

        # Cache for embeddings (avoid redundant API calls)
        self.embedding_cache = {}

    def _build_action_descriptions(self) -> Dict[str, str]:
        """
        Build semantic descriptions ONLY for WebShop-supported actions

        FIXED: Removed unsupported actions (sort_*, click_price_*, etc.)
        Only includes actions that map to WebShop's 5 base actions:
          - search (0)
          - click_item_X (1-50)
          - add_to_cart (50)
          - checkout (51)
          - back (52)

        Returns:
            Dict mapping action names to natural language descriptions
        """
        descriptions = {
            # Base action: search (0)
            'search': "search for products using keywords",

            # Base action: back (52)
            'back': "go back to previous page or return to search results",

            # Base action: click_item_X (1-50)
            # Only including 0-9 as commonly used in search results
            'click_item_0': "click on the first product in search results",
            'click_item_1': "click on the second product in search results",
            'click_item_2': "click on the third product in search results",
            'click_item_3': "click on the fourth product in search results",
            'click_item_4': "click on the fifth product in search results",
            'click_item_5': "click on the sixth product in search results",
            'click_item_6': "click on the seventh product in search results",
            'click_item_7': "click on the eighth product in search results",
            'click_item_8': "click on the ninth product in search results",
            'click_item_9': "click on the tenth product in search results",

            # Base action: add_to_cart (50)
            'add_to_cart': "add the currently viewed product to shopping cart",

            # Base action: checkout (51)
            'checkout': "proceed to checkout and complete purchase",
        }

        return descriptions

    def get_embedding(self, text: str) -> np.ndarray:
        """
        Get embedding vector for text using OpenAI API

        Args:
            text: Text to embed

        Returns:
            Embedding vector (numpy array)
        """
        # Validate input text (Bug #20 fix)
        if text is None or not text or not text.strip():
            print(f"Warning: Empty/null text provided to get_embedding(), using fallback")
            return self._simple_embedding("default placeholder text")

        # Check cache first
        if text in self.embedding_cache:
            return self.embedding_cache[text]

        if not self.embeddings_available:
            # Fallback: simple bag-of-words representation
            return self._simple_embedding(text)

        try:
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=text.strip()[:8000]  # Limit text length, strip whitespace
            )
            embedding = np.array(response.data[0].embedding)

            # Cache the result
            self.embedding_cache[text] = embedding

            return embedding

        except Exception as e:
            print(f"Error getting embedding for '{text[:50] if text else 'empty'}...': {e}")
            return self._simple_embedding(text if text else "default")

    def _simple_embedding(self, text: str) -> np.ndarray:
        """
        Simple bag-of-words embedding fallback (when API unavailable)

        Args:
            text: Text to embed

        Returns:
            Simple embedding vector
        """
        # Keyword-based simple embedding
        keywords = ['search', 'click', 'filter', 'sort', 'view', 'add', 'buy',
                   'size', 'color', 'price', 'rating', 'review', 'description',
                   'features', 'cart', 'checkout', 'back']

        text_lower = text.lower()
        vector = np.array([1.0 if kw in text_lower else 0.0 for kw in keywords])

        # Normalize
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm

        return vector

    def cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Compute cosine similarity between two vectors

        Args:
            vec1: First vector
            vec2: Second vector

        Returns:
            Cosine similarity score (0 to 1)
        """
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    def map_subgoal_to_action(
        self,
        subgoal: Dict[str, Any],
        current_page: str,
        available_actions: List[str],
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, float]:
        """
        Map a single subgoal to the most appropriate action using semantic similarity

        Args:
            subgoal: Subgoal dict with 'subgoal', 'action_type', 'reasoning'
            current_page: Current page state ('search_results', 'product_detail', etc.)
            available_actions: List of currently available action names
            context: Additional context (search query, selected product, etc.)

        Returns:
            Tuple of (action_name, confidence_score)
        """
        subgoal_text = subgoal.get('subgoal', '')
        action_type = subgoal.get('action_type', '').lower()
        reasoning = subgoal.get('reasoning', '')

        # Combine subgoal text and reasoning for better semantic matching
        full_text = f"{subgoal_text}. {reasoning}"

        # Filter candidate actions based on current page and action_type
        candidate_actions = self._filter_candidates(
            action_type=action_type,
            current_page=current_page,
            available_actions=available_actions,
            context=context
        )

        if not candidate_actions:
            # Fallback to basic mapping
            return self._fallback_mapping(action_type), 0.5

        # Get embedding for subgoal
        subgoal_embedding = self.get_embedding(full_text)

        # Compute similarity with each candidate action
        best_action = None
        best_score = -1.0

        for action in candidate_actions:
            if action not in self.action_descriptions:
                continue

            action_desc = self.action_descriptions[action]
            action_embedding = self.get_embedding(action_desc)

            similarity = self.cosine_similarity(subgoal_embedding, action_embedding)

            if similarity > best_score:
                best_score = similarity
                best_action = action

        if best_action is None:
            # No good match found, use fallback
            return self._fallback_mapping(action_type), 0.3

        return best_action, best_score

    def _filter_candidates(
        self,
        action_type: str,
        current_page: str,
        available_actions: List[str],
        context: Optional[Dict[str, Any]]
    ) -> List[str]:
        """
        Filter candidate actions based on page context and action type

        Args:
            action_type: LLM-generated action type
            current_page: Current page state
            available_actions: Available actions
            context: Additional context

        Returns:
            List of candidate action names
        """
        candidates = []

        # Rule 1: Filter by action_type
        if action_type == 'search':
            candidates = ['search']

        elif action_type == 'click_back':
            candidates = ['back']

        elif action_type == 'add_to_cart':
            candidates = ['add_to_cart']

        elif action_type == 'checkout':
            candidates = ['checkout', 'buy_now']

        elif action_type in ['click', 'click_description', 'click_features', 'click_reviews']:
            # Rule 2: Filter by current page
            if current_page == 'search_results':
                # On search results page, can click items or filters
                candidates = [f'click_item_{i}' for i in range(10)]
                candidates += ['click_size_small', 'click_size_medium', 'click_size_large',
                              'click_color_red', 'click_color_blue', 'click_color_black',
                              'click_rating_4plus', 'sort_rating_desc', 'sort_price_asc']

            elif current_page == 'product_detail':
                # On product detail page, can view different sections
                candidates = ['click_description', 'click_features', 'click_reviews',
                            'click_options', 'add_to_cart', 'buy_now', 'back']

        # Rule 3: Only keep actions that are in available_actions (if provided)
        if available_actions:
            candidates = [a for a in candidates if a in available_actions or a in self.action_descriptions]

        return candidates if candidates else list(self.action_descriptions.keys())

    def _fallback_mapping(self, action_type: str) -> str:
        """
        Fallback rule-based mapping when semantic matching fails

        Args:
            action_type: LLM action type

        Returns:
            Mapped action name
        """
        fallback_map = {
            'search': 'search',
            'click': 'click_item_0',
            'click_description': 'click_description',
            'click_features': 'click_features',
            'click_reviews': 'click_reviews',
            'click_back': 'back',
            'add_to_cart': 'add_to_cart',
            'checkout': 'checkout'
        }

        return fallback_map.get(action_type, 'click_item_0')

    def map_subgoals_to_actions(
        self,
        subgoals: List[Dict[str, Any]],
        initial_page: str = 'home',
        available_actions: List[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[str, float]]:
        """
        Map a sequence of subgoals to actions

        Args:
            subgoals: List of subgoal dicts
            initial_page: Initial page state
            available_actions: Available actions
            context: Additional context

        Returns:
            List of (action_name, confidence_score) tuples
        """
        mapped_actions = []
        current_page = initial_page

        for i, subgoal in enumerate(subgoals):
            # Map subgoal to action
            action, confidence = self.map_subgoal_to_action(
                subgoal=subgoal,
                current_page=current_page,
                available_actions=available_actions,
                context=context
            )

            mapped_actions.append((action, confidence))

            # Update page state based on action (simple simulation)
            current_page = self._predict_next_page(action, current_page)

        return mapped_actions

    def _predict_next_page(self, action: str, current_page: str) -> str:
        """
        Predict next page state after taking an action

        Args:
            action: Action taken
            current_page: Current page

        Returns:
            Predicted next page state
        """
        if action == 'search':
            return 'search_results'
        elif action.startswith('click_item_'):
            return 'product_detail'
        elif action == 'back':
            return 'search_results' if current_page == 'product_detail' else 'home'
        elif action in ['add_to_cart', 'buy_now']:
            return 'cart'
        elif action == 'checkout':
            return 'checkout'
        else:
            return current_page  # No page change

    def get_mapping_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the mapping process

        Returns:
            Statistics dict
        """
        return {
            'embedding_cache_size': len(self.embedding_cache),
            'embeddings_available': self.embeddings_available,
            'num_action_types': len(self.action_descriptions)
        }

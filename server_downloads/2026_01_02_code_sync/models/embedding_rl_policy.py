"""
Embedding-based RL Policy
Uses semantic embeddings for state/subgoal representation and similarity-based action selection

Core Innovation: Solves cold-start and generalization problems of frequency-based policy
- Semantic similarity enables transfer learning across similar tasks
- Weighted voting based on similarity and reward
- ε-greedy exploration for diverse experience collection
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from collections import defaultdict
from openai import OpenAI


class EmbeddingBasedRLPolicy:
    """
    RL Policy using embedding-based state representation

    Key improvements over SimpleRLPolicy:
    1. Semantic generalization: Similar states/subgoals use similar experiences
    2. Smooth confidence: Weighted by similarity instead of binary seen/unseen
    3. Exploration: ε-greedy for diverse data collection
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Embedding-based RL Policy

        Args:
            config: Configuration dict with LLM/embedding parameters
        """
        self.config = config

        # Initialize OpenAI client for embeddings (using Alibaba Cloud DashScope)
        # Priority: Use alibaba_cloud config if available, otherwise fall back to current provider
        alibaba_config = config.get('alibaba_cloud', {})
        if alibaba_config and alibaba_config.get('api_key'):
            # Use dedicated Alibaba Cloud embedding configuration
            self.api_key = alibaba_config.get('api_key', '')
            self.base_url = alibaba_config.get('base_url', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
            self.embedding_model = alibaba_config.get('embedding_model', 'text-embedding-v4')
            self.embedding_dimension = alibaba_config.get('embedding_dimension', 1024)
        else:
            # Fallback: try to get from llm config structure
            llm_config = config.get('llm', {})
            # Check if alibaba_cloud is in llm config
            if 'alibaba_cloud' in llm_config:
                alibaba_config = llm_config.get('alibaba_cloud', {})
                self.api_key = alibaba_config.get('api_key', '')
                self.base_url = alibaba_config.get('base_url', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
                self.embedding_model = alibaba_config.get('embedding_model', 'text-embedding-v4')
                self.embedding_dimension = alibaba_config.get('embedding_dimension', 1024)
            else:
                # Last resort: try provider-based lookup (backward compatibility)
                provider = llm_config.get('provider', 'claude')
                provider_config = llm_config.get(provider, {})
                self.api_key = provider_config.get('api_key', '')
                self.base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
                self.embedding_model = "text-embedding-v4"
                self.embedding_dimension = 1024

        if self.api_key:
            self.client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
                timeout=30.0,  # ✅ Set 30 second timeout for API calls
                max_retries=2   # ✅ Retry up to 2 times on failure
            )
            self.embeddings_available = True
            print(f"✓ Embedding-based RL Policy initialized with Alibaba Cloud {self.embedding_model}")
            print(f"  - Base URL: {self.base_url}")
            print(f"  - Dimension: {self.embedding_dimension}")
        else:
            print("Warning: No API key found. Falling back to simple policy.")
            self.embeddings_available = False

        # Experience storage: List of {state_emb, subgoal_emb, action, reward}
        self.experiences = []

        # Parameters
        self.similarity_threshold = config.get('similarity_threshold', 0.65)
        self.epsilon = config.get('exploration_rate', 0.1)  # Exploration rate
        self.subgoal_weight = config.get('subgoal_weight', 0.6)  # Subgoal importance

        # Cache for embeddings (avoid redundant API calls)
        self.embedding_cache = {}

        print(f"  - Similarity threshold: {self.similarity_threshold}")
        print(f"  - Exploration rate (ε): {self.epsilon}")
        print(f"  - Subgoal weight: {self.subgoal_weight}")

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
            print(f"Warning: Embedding API error for '{text[:50]}...': {e}")
            return self._simple_embedding(text)

    def _simple_embedding(self, text: str) -> np.ndarray:
        """
        Simple bag-of-words embedding fallback (when API unavailable)

        Args:
            text: Text to embed

        Returns:
            Simple embedding vector
        """
        keywords = ['search', 'click', 'filter', 'sort', 'view', 'add', 'buy',
                   'size', 'color', 'price', 'rating', 'review', 'description',
                   'features', 'cart', 'checkout', 'back', 'product', 'item']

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

        similarity = dot_product / (norm1 * norm2)
        # Clamp to [0, 1] range
        return max(0.0, min(1.0, similarity))

    def learn_from_trajectory(
        self,
        trajectory: List[Dict[str, Any]],
        episode_reward: float
    ):
        """
        Learn from trajectory by storing experiences

        Args:
            trajectory: List of {state, subgoal, action, reward} dicts
            episode_reward: Total episode reward
        """
        # Only learn from successful episodes
        if episode_reward < 1.0:
            return

        # Store all steps from successful trajectory
        for step in trajectory:
            state_text = step.get('state', '')

            # Extract string from subgoal dict (handle both dict and string)
            subgoal_obj = step.get('subgoal', {})
            if isinstance(subgoal_obj, dict):
                subgoal_text = subgoal_obj.get('subgoal', '')
            else:
                subgoal_text = str(subgoal_obj) if subgoal_obj else ''

            action = step.get('action', '')
            step_reward = step.get('reward', 0.0)

            # Validate text inputs before embedding (Bug #21 fix: dimension mismatch)
            if not state_text or not state_text.strip():
                print(f"Warning: Skipping experience with empty state text")
                continue
            if not subgoal_text or not subgoal_text.strip():
                print(f"Warning: Skipping experience with empty subgoal text")
                continue

            # Get embeddings
            state_emb = self.get_embedding(state_text)
            subgoal_emb = self.get_embedding(subgoal_text)

            # Double-check embedding dimensions (defensive programming)
            if len(state_emb) != self.embedding_dimension or len(subgoal_emb) != self.embedding_dimension:
                print(f"Warning: Skipping experience due to embedding dimension mismatch")
                print(f"  State embedding: {len(state_emb)}D, Subgoal embedding: {len(subgoal_emb)}D, Expected: {self.embedding_dimension}D")
                continue

            # Store experience
            self.experiences.append({
                'state_embedding': state_emb,
                'subgoal_embedding': subgoal_emb,
                'action': action,
                'reward': step_reward,
                'episode_reward': episode_reward
            })

        # Print learning progress
        if len(self.experiences) % 20 == 0:
            print(f"  Policy learned from {len(self.experiences)} total experiences")

    def predict_action(
        self,
        state: str,
        subgoal: str,
        fallback_action: Optional[str] = None
    ) -> Tuple[str, float]:
        """
        Predict action based on similar experiences

        Args:
            state: Current state observation
            subgoal: Current subgoal text (can be dict or string)
            fallback_action: Action to use if no similar experiences found

        Returns:
            Tuple of (action, confidence_score)
        """
        # Extract string from subgoal if it's a dict
        if isinstance(subgoal, dict):
            subgoal_text = subgoal.get('subgoal', '')
        else:
            subgoal_text = str(subgoal) if subgoal else ''

        # If no experiences yet, use fallback
        if len(self.experiences) == 0:
            return fallback_action or 'search', 0.0

        # ε-greedy exploration: with probability ε, use fallback for exploration
        if np.random.random() < self.epsilon:
            return fallback_action or 'search', 0.0

        # Get embeddings for current state/subgoal
        state_emb = self.get_embedding(state)
        subgoal_emb = self.get_embedding(subgoal_text)

        # Find similar experiences and compute weighted votes
        action_scores = defaultdict(float)
        total_similarity = 0.0

        for exp in self.experiences:
            # Compute similarity (combined state + subgoal)
            state_sim = self.cosine_similarity(state_emb, exp['state_embedding'])
            subgoal_sim = self.cosine_similarity(subgoal_emb, exp['subgoal_embedding'])

            # Combined similarity (subgoal more important for task specification)
            combined_sim = (1 - self.subgoal_weight) * state_sim + self.subgoal_weight * subgoal_sim

            # Only consider experiences above threshold
            if combined_sim < self.similarity_threshold:
                continue

            # Weight by similarity and reward
            # Higher similarity + higher reward = higher weight
            reward_factor = max(0.1, exp['reward'])  # Ensure positive weight
            weight = combined_sim * reward_factor

            action_scores[exp['action']] += weight
            total_similarity += combined_sim

        # If no similar experiences found, use fallback
        if len(action_scores) == 0:
            return fallback_action or 'search', 0.0

        # Select action with highest weighted score
        best_action = max(action_scores.items(), key=lambda x: x[1])

        # Confidence = normalized score
        total_weight = sum(action_scores.values())
        confidence = best_action[1] / total_weight if total_weight > 0 else 0.0

        # Boost confidence based on average similarity
        avg_similarity = total_similarity / len(action_scores) if len(action_scores) > 0 else 0.0
        confidence = (confidence + avg_similarity) / 2  # Average of score and similarity

        return best_action[0], confidence

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get policy statistics

        Returns:
            Statistics dict
        """
        # Count unique actions
        actions = [exp['action'] for exp in self.experiences]
        unique_actions = set(actions)

        # Average reward per action
        action_rewards = defaultdict(list)
        for exp in self.experiences:
            action_rewards[exp['action']].append(exp['reward'])

        avg_rewards = {
            action: np.mean(rewards)
            for action, rewards in action_rewards.items()
        }

        return {
            'total_experiences': len(self.experiences),
            'unique_actions': len(unique_actions),
            'action_distribution': dict(zip(*np.unique(actions, return_counts=True))),
            'avg_rewards_per_action': avg_rewards,
            'embedding_cache_size': len(self.embedding_cache)
        }

    def save_policy(self, filepath: str):
        """
        Save policy to file

        Args:
            filepath: Path to save policy
        """
        import pickle

        # Save experiences and cache
        data = {
            'experiences': self.experiences,
            'embedding_cache': self.embedding_cache,
            'config': {
                'similarity_threshold': self.similarity_threshold,
                'epsilon': self.epsilon,
                'subgoal_weight': self.subgoal_weight
            }
        }

        with open(filepath, 'wb') as f:
            pickle.dump(data, f)

        print(f"✓ Policy saved to {filepath}")

    def load_policy(self, filepath: str):
        """
        Load policy from file

        Args:
            filepath: Path to load policy from
        """
        import pickle

        with open(filepath, 'rb') as f:
            data = pickle.load(f)

        self.experiences = data['experiences']
        self.embedding_cache = data['embedding_cache']

        # Load config if available
        if 'config' in data:
            self.similarity_threshold = data['config'].get('similarity_threshold', self.similarity_threshold)
            self.epsilon = data['config'].get('epsilon', self.epsilon)
            self.subgoal_weight = data['config'].get('subgoal_weight', self.subgoal_weight)

        print(f"✓ Policy loaded from {filepath}")
        print(f"  - {len(self.experiences)} experiences")
        print(f"  - {len(self.embedding_cache)} cached embeddings")

"""
Few-Shot Example Manager for Co-Evolution Training

Manages a library of successful/failed episodes and dynamically selects
the most relevant examples for in-context learning.

Core Innovation: Enables LLM to "learn" without fine-tuning through intelligent
example selection based on semantic similarity, recency, and diversity.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import numpy as np
from collections import defaultdict


@dataclass
class TrainingExample:
    """Represents a single episode example for in-context learning"""

    # Task information
    instruction: str                    # Original task instruction
    subgoals: List[str]                 # LLM-generated subgoal sequence

    # Execution trajectory
    trajectory: List[Dict[str, Any]]    # Full execution trajectory
    actions_taken: List[str]            # Sequence of actions executed

    # Outcome
    success: bool                       # Whether episode succeeded
    reward: float                       # Total episode reward
    num_steps: int                      # Total steps taken

    # Meta information
    episode_id: int                     # Episode number
    strategy: str                       # LLM strategy used
    timestamp: datetime                 # When this was collected

    # RL feedback
    rl_usage_rate: float                # RL usage percentage
    rl_avg_confidence: float            # Average RL confidence
    replan_count: int                   # Number of replans

    # Embedding (cached for efficiency)
    instruction_embedding: Optional[np.ndarray] = None


class FewShotExampleManager:
    """
    Manages few-shot examples for LLM in-context learning

    Key features:
    1. Semantic similarity-based example selection
    2. Success-weighted ranking
    3. Temporal decay (prefer recent examples)
    4. Strategy diversity (cover different planning approaches)
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize example manager

        Args:
            config: Configuration dict with embedding/selection parameters
        """
        self.config = config
        self.examples: List[TrainingExample] = []

        # Selection parameters
        self.max_examples = config.get('max_examples', 100)
        self.similarity_weight = config.get('similarity_weight', 0.5)
        self.success_weight = config.get('success_weight', 0.3)
        self.recency_weight = config.get('recency_weight', 0.1)
        self.diversity_weight = config.get('diversity_weight', 0.1)

        # Embedding client (reuse from RL policy)
        from models.embedding_rl_policy import EmbeddingBasedRLPolicy
        self.embedding_policy = EmbeddingBasedRLPolicy(config)

        print(f"✓ Few-Shot Example Manager initialized")
        print(f"  - Max examples: {self.max_examples}")
        print(f"  - Weights: similarity={self.similarity_weight}, success={self.success_weight}, "
              f"recency={self.recency_weight}, diversity={self.diversity_weight}")

    def add_example(self, episode_result: Dict[str, Any]) -> TrainingExample:
        """
        Add a new episode as an example

        Args:
            episode_result: Episode result dict from experiment

        Returns:
            Created TrainingExample object
        """
        # Create example object
        example = TrainingExample(
            instruction=episode_result.get('instruction', ''),
            subgoals=episode_result.get('subgoals', []),
            trajectory=episode_result.get('trajectory', []),
            actions_taken=[step['action'] for step in episode_result.get('trajectory', [])],
            success=episode_result.get('success', False),
            reward=episode_result.get('reward', 0.0),
            num_steps=len(episode_result.get('trajectory', [])),
            episode_id=episode_result.get('episode', 0),
            strategy=episode_result.get('strategy', 'default'),
            timestamp=datetime.now(),
            rl_usage_rate=episode_result.get('rl_usage_rate', 0.0),
            rl_avg_confidence=episode_result.get('rl_avg_confidence', 0.0),
            replan_count=episode_result.get('replan_count', 0)
        )

        # Compute and cache embedding
        example.instruction_embedding = self.embedding_policy.get_embedding(example.instruction)

        # Add to library
        self.examples.append(example)

        # Prune if exceeds capacity (keep best examples)
        if len(self.examples) > self.max_examples:
            self._prune_examples()

        return example

    def select_examples(
        self,
        current_instruction: str,
        k: int = 3,
        strategy_hint: Optional[str] = None
    ) -> List[TrainingExample]:
        """
        Select k most relevant examples for in-context learning

        Args:
            current_instruction: Current task instruction
            k: Number of examples to select
            strategy_hint: Optional strategy preference (e.g., 'conservative', 'aggressive')

        Returns:
            List of k selected examples, ordered by relevance
        """
        if len(self.examples) == 0:
            return []

        # Get embedding for current instruction
        current_embedding = self.embedding_policy.get_embedding(current_instruction)

        # Compute scores for all examples
        scores = []
        for example in self.examples:
            score = self._compute_example_score(
                example,
                current_embedding,
                strategy_hint
            )
            scores.append((score, example))

        # Sort by score and return top-k
        scores.sort(reverse=True, key=lambda x: x[0])
        selected = [example for score, example in scores[:k]]

        return selected

    def _compute_example_score(
        self,
        example: TrainingExample,
        current_embedding: np.ndarray,
        strategy_hint: Optional[str] = None
    ) -> float:
        """
        Compute relevance score for an example

        Score components:
        1. Semantic similarity (how similar is the task?)
        2. Success bonus (prefer successful examples)
        3. Recency bonus (prefer recent examples)
        4. Diversity bonus (prefer examples with different strategies)
        """
        # 1. Semantic similarity
        similarity = self.embedding_policy.cosine_similarity(
            current_embedding,
            example.instruction_embedding
        )

        # 2. Success component
        if example.success:
            # Bonus for successful examples, scaled by reward
            success_score = min(1.0, example.reward / 3.0)  # Normalize reward to [0, 1]
        else:
            # Small penalty for failed examples (but still useful for learning)
            success_score = 0.2

        # 3. Recency component (exponential decay)
        time_diff = (datetime.now() - example.timestamp).total_seconds()
        hours_elapsed = time_diff / 3600
        recency_score = np.exp(-hours_elapsed / 24)  # Half-life of 1 day

        # 4. Diversity component (strategy matching)
        if strategy_hint and example.strategy == strategy_hint:
            diversity_score = 1.0
        elif strategy_hint:
            diversity_score = 0.5  # Partial credit for different strategy
        else:
            diversity_score = 0.7  # Neutral

        # Weighted combination
        total_score = (
            self.similarity_weight * similarity +
            self.success_weight * success_score +
            self.recency_weight * recency_score +
            self.diversity_weight * diversity_score
        )

        return total_score

    def _prune_examples(self):
        """
        Prune example library to max_examples capacity

        Strategy: Keep top examples based on:
        - Success rate
        - Reward
        - Recency
        """
        # Sort by composite quality score
        scored_examples = []
        for example in self.examples:
            quality_score = (
                0.5 * (1.0 if example.success else 0.0) +
                0.3 * min(1.0, example.reward / 3.0) +
                0.2 * np.exp(-(datetime.now() - example.timestamp).total_seconds() / (24 * 3600))
            )
            scored_examples.append((quality_score, example))

        # Keep top max_examples
        scored_examples.sort(reverse=True, key=lambda x: x[0])
        self.examples = [example for score, example in scored_examples[:self.max_examples]]

        print(f"  Pruned example library to {len(self.examples)} examples")

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about example library

        Returns:
            Statistics dict
        """
        if len(self.examples) == 0:
            return {
                'total_examples': 0,
                'success_rate': 0.0,
                'avg_reward': 0.0,
                'strategy_distribution': {}
            }

        num_successes = sum(1 for ex in self.examples if ex.success)
        total_reward = sum(ex.reward for ex in self.examples)

        strategy_counts = defaultdict(int)
        for ex in self.examples:
            strategy_counts[ex.strategy] += 1

        return {
            'total_examples': len(self.examples),
            'success_rate': num_successes / len(self.examples),
            'avg_reward': total_reward / len(self.examples),
            'strategy_distribution': dict(strategy_counts),
            'num_successes': num_successes,
            'num_failures': len(self.examples) - num_successes
        }

    def get_success_patterns(self, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Extract common success patterns from examples

        Args:
            top_k: Number of patterns to return

        Returns:
            List of success pattern dicts
        """
        successful_examples = [ex for ex in self.examples if ex.success]

        if len(successful_examples) == 0:
            return []

        # Extract subgoal sequences from successful examples
        subgoal_sequences = defaultdict(list)
        for ex in successful_examples:
            # Convert subgoal list to tuple (hashable)
            seq_key = tuple(ex.subgoals)
            subgoal_sequences[seq_key].append(ex.reward)

        # Rank by frequency and average reward
        patterns = []
        for seq, rewards in subgoal_sequences.items():
            patterns.append({
                'subgoals': list(seq),
                'frequency': len(rewards),
                'avg_reward': np.mean(rewards),
                'max_reward': max(rewards)
            })

        # Sort by frequency and reward
        patterns.sort(key=lambda x: (x['frequency'], x['avg_reward']), reverse=True)

        return patterns[:top_k]

    def format_for_prompt(self, examples: List[TrainingExample]) -> str:
        """
        Format selected examples for LLM prompt

        Args:
            examples: List of selected examples

        Returns:
            Formatted string for prompt inclusion
        """
        if len(examples) == 0:
            return ""

        formatted = "Here are some successful examples to learn from:\n\n"

        for i, ex in enumerate(examples, 1):
            success_marker = "✓" if ex.success else "✗"
            formatted += f"Example {i} {success_marker} (Reward: {ex.reward:.1f}):\n"
            formatted += f"Task: {ex.instruction}\n"

            # Extract subgoal strings from dict objects
            subgoal_strs = []
            for sg in ex.subgoals:
                if isinstance(sg, dict):
                    subgoal_strs.append(sg.get('subgoal', str(sg)))
                else:
                    subgoal_strs.append(str(sg))

            formatted += f"Subgoals: {' → '.join(subgoal_strs)}\n"
            if not ex.success:
                formatted += f"(Failed - avoid this pattern)\n"
            formatted += "\n"

        return formatted

    def save_examples(self, filepath: str):
        """
        Save example library to file

        Args:
            filepath: Path to save file
        """
        import pickle

        # Convert examples to serializable format
        data = {
            'examples': [asdict(ex) for ex in self.examples],
            'config': {
                'similarity_weight': self.similarity_weight,
                'success_weight': self.success_weight,
                'recency_weight': self.recency_weight,
                'diversity_weight': self.diversity_weight
            }
        }

        with open(filepath, 'wb') as f:
            pickle.dump(data, f)

        print(f"✓ Saved {len(self.examples)} examples to {filepath}")

    def load_examples(self, filepath: str):
        """
        Load example library from file

        Args:
            filepath: Path to load from
        """
        import pickle

        with open(filepath, 'rb') as f:
            data = pickle.load(f)

        # Reconstruct examples
        self.examples = [
            TrainingExample(**ex_data)
            for ex_data in data['examples']
        ]

        print(f"✓ Loaded {len(self.examples)} examples from {filepath}")

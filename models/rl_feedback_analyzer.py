"""
RL Feedback Analyzer for Co-Evolution Training

Analyzes RL execution results and provides optimization suggestions for LLM planning.

Core Innovation: Creates bidirectional feedback loop by extracting actionable insights
from RL performance to guide LLM's planning strategy adaptation.
"""

from typing import List, Dict, Any, Tuple
from collections import defaultdict
import numpy as np
from dataclasses import dataclass


@dataclass
class RLFeedback:
    """Aggregated RL feedback from recent episodes"""

    # Subgoal-level analysis
    subgoal_success_rate: Dict[str, float]      # Success rate per subgoal type
    subgoal_avg_steps: Dict[str, float]         # Average steps per subgoal
    subgoal_confidence: Dict[str, float]        # RL confidence per subgoal

    # Action-level analysis
    rl_usage_rate: float                        # Overall RL usage rate
    fallback_rate: float                        # Overall fallback rate
    avg_confidence: float                       # Average RL confidence

    # Failure pattern analysis
    failure_patterns: List[Dict[str, Any]]      # Common failure patterns

    # Temporal trends
    recent_success_trend: str                   # "improving", "stable", "degrading"
    recent_avg_reward: float                    # Average reward (recent N episodes)


class RLFeedbackAnalyzer:
    """
    Analyzes RL execution feedback to guide LLM optimization

    Key functions:
    1. Track subgoal-level success rates
    2. Identify RL strengths and weaknesses
    3. Extract failure patterns
    4. Generate LLM optimization suggestions
    """

    def __init__(self, window_size: int = 10):
        """
        Initialize feedback analyzer

        Args:
            window_size: Number of recent episodes to analyze
        """
        self.window_size = window_size
        self.episode_history: List[Dict[str, Any]] = []

        # Cumulative statistics
        self.subgoal_stats = defaultdict(lambda: {'successes': 0, 'total': 0, 'steps': [], 'confidences': []})
        self.failure_pattern_counts = defaultdict(int)

        print(f"✓ RL Feedback Analyzer initialized (window={window_size})")

    def add_episode(self, episode_result: Dict[str, Any]):
        """
        Add episode result for analysis

        Args:
            episode_result: Episode result dict
        """
        self.episode_history.append(episode_result)

        # Keep only recent window
        if len(self.episode_history) > self.window_size * 2:
            self.episode_history = self.episode_history[-self.window_size * 2:]

        # Update cumulative stats
        self._update_statistics(episode_result)

    def _update_statistics(self, episode_result: Dict[str, Any]):
        """
        Update cumulative statistics from episode

        Args:
            episode_result: Episode result dict
        """
        trajectory = episode_result.get('trajectory', [])
        success = episode_result.get('success', False)

        # Track subgoal-level stats
        for step in trajectory:
            subgoal_obj = step.get('subgoal', {})
            # Extract string from subgoal dict (handle both dict and string)
            if isinstance(subgoal_obj, dict):
                subgoal_str = subgoal_obj.get('subgoal', 'unknown')
            else:
                subgoal_str = str(subgoal_obj) if subgoal_obj else 'unknown'

            self.subgoal_stats[subgoal_str]['total'] += 1

            if success:
                self.subgoal_stats[subgoal_str]['successes'] += 1

            # Track steps and confidence if RL was used
            if step.get('used_rl', False):
                confidence = step.get('rl_confidence', 0.0)
                self.subgoal_stats[subgoal_str]['confidences'].append(confidence)

        # Track failure patterns
        if not success:
            pattern = self._extract_failure_pattern(trajectory)
            if pattern:
                self.failure_pattern_counts[pattern] += 1

    def _extract_failure_pattern(self, trajectory: List[Dict[str, Any]]) -> str:
        """
        Extract failure pattern from trajectory

        Args:
            trajectory: Failed episode trajectory

        Returns:
            Pattern string (e.g., "search → click → [fail]")
        """
        if len(trajectory) == 0:
            return ""

        # Get last 3 subgoals before failure
        recent_subgoals = []
        for step in trajectory[-3:]:
            subgoal_obj = step.get('subgoal', {})
            # Extract string from subgoal dict (handle both dict and string)
            if isinstance(subgoal_obj, dict):
                subgoal_str = subgoal_obj.get('subgoal', 'unknown')
            else:
                subgoal_str = str(subgoal_obj) if subgoal_obj else 'unknown'
            recent_subgoals.append(subgoal_str)

        pattern = ' → '.join(recent_subgoals) + ' → [fail]'
        return pattern

    def analyze(self, recent_n: int = None) -> RLFeedback:
        """
        Analyze recent episodes and generate feedback

        Args:
            recent_n: Number of recent episodes to analyze (default: window_size)

        Returns:
            RLFeedback object with analysis results
        """
        if recent_n is None:
            recent_n = self.window_size

        recent_episodes = self.episode_history[-recent_n:]

        if len(recent_episodes) == 0:
            return RLFeedback(
                subgoal_success_rate={},
                subgoal_avg_steps={},
                subgoal_confidence={},
                rl_usage_rate=0.0,
                fallback_rate=1.0,
                avg_confidence=0.0,
                failure_patterns=[],
                recent_success_trend="unknown",
                recent_avg_reward=0.0
            )

        # 1. Subgoal-level analysis
        subgoal_success_rate = {}
        subgoal_avg_steps = {}
        subgoal_confidence = {}

        for subgoal, stats in self.subgoal_stats.items():
            if stats['total'] > 0:
                subgoal_success_rate[subgoal] = stats['successes'] / stats['total']

            if len(stats['confidences']) > 0:
                subgoal_confidence[subgoal] = np.mean(stats['confidences'])

        # 2. RL usage analysis
        total_steps = sum(len(ep.get('trajectory', [])) for ep in recent_episodes)
        rl_steps = sum(ep.get('rl_usage_count', 0) for ep in recent_episodes)

        rl_usage_rate = rl_steps / total_steps if total_steps > 0 else 0.0
        fallback_rate = 1.0 - rl_usage_rate

        # Average confidence across all RL predictions
        all_confidences = []
        for ep in recent_episodes:
            for step in ep.get('trajectory', []):
                if step.get('used_rl', False):
                    all_confidences.append(step.get('rl_confidence', 0.0))

        avg_confidence = np.mean(all_confidences) if len(all_confidences) > 0 else 0.0

        # 3. Failure patterns
        failure_patterns = self._get_top_failure_patterns(top_k=5)

        # 4. Temporal trends
        trend, avg_reward = self._analyze_trend(recent_episodes)

        return RLFeedback(
            subgoal_success_rate=subgoal_success_rate,
            subgoal_avg_steps=subgoal_avg_steps,
            subgoal_confidence=subgoal_confidence,
            rl_usage_rate=rl_usage_rate,
            fallback_rate=fallback_rate,
            avg_confidence=avg_confidence,
            failure_patterns=failure_patterns,
            recent_success_trend=trend,
            recent_avg_reward=avg_reward
        )

    def _get_top_failure_patterns(self, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Get most common failure patterns

        Args:
            top_k: Number of patterns to return

        Returns:
            List of failure pattern dicts
        """
        patterns = [
            {
                'pattern': pattern,
                'frequency': count,
                'analysis': self._analyze_pattern(pattern)
            }
            for pattern, count in self.failure_pattern_counts.items()
        ]

        patterns.sort(key=lambda x: x['frequency'], reverse=True)
        return patterns[:top_k]

    def _analyze_pattern(self, pattern: str) -> str:
        """
        Analyze what might be causing the failure pattern

        Args:
            pattern: Failure pattern string

        Returns:
            Analysis string
        """
        # Simple heuristics for common issues
        if 'search' in pattern and 'click' in pattern:
            return "RL may be clicking incorrect items after search"
        elif 'click' in pattern and '[fail]' in pattern:
            return "RL struggling with item selection or navigation"
        elif pattern.count('→') > 3:
            return "Task taking too many steps, may need better planning"
        else:
            return "General execution issue"

    def _analyze_trend(self, recent_episodes: List[Dict[str, Any]]) -> Tuple[str, float]:
        """
        Analyze success rate trend

        Args:
            recent_episodes: Recent episodes

        Returns:
            Tuple of (trend_description, average_reward)
        """
        if len(recent_episodes) < 5:
            avg_reward = np.mean([ep.get('reward', 0.0) for ep in recent_episodes])
            return "insufficient_data", avg_reward

        # Split into first half and second half
        mid = len(recent_episodes) // 2
        first_half = recent_episodes[:mid]
        second_half = recent_episodes[mid:]

        first_success_rate = sum(1 for ep in first_half if ep.get('success', False)) / len(first_half)
        second_success_rate = sum(1 for ep in second_half if ep.get('success', False)) / len(second_half)

        avg_reward = np.mean([ep.get('reward', 0.0) for ep in recent_episodes])

        # Determine trend
        if second_success_rate > first_success_rate + 0.1:
            trend = "improving"
        elif second_success_rate < first_success_rate - 0.1:
            trend = "degrading"
        else:
            trend = "stable"

        return trend, avg_reward

    def generate_llm_suggestions(self, feedback: RLFeedback) -> Dict[str, Any]:
        """
        Generate optimization suggestions for LLM based on RL feedback

        Args:
            feedback: RLFeedback object from analysis

        Returns:
            Dict with suggested optimizations for LLM
        """
        suggestions = {
            'recommended_strategy': None,
            'prioritize_subgoals': [],
            'avoid_subgoals': [],
            'decompose_further': [],
            'reasoning': []
        }

        # 1. Strategy recommendation based on performance trend
        if feedback.recent_success_trend == "improving":
            # Keep current strategy, maybe become more aggressive
            if feedback.rl_usage_rate > 0.4 and feedback.avg_confidence > 0.6:
                suggestions['recommended_strategy'] = "rl_guided"
                suggestions['reasoning'].append(
                    f"RL performing well (usage={feedback.rl_usage_rate:.1%}, "
                    f"confidence={feedback.avg_confidence:.2f}), lean into it"
                )
            else:
                suggestions['recommended_strategy'] = "exploratory"
                suggestions['reasoning'].append("Performance improving, continue exploration")

        elif feedback.recent_success_trend == "degrading":
            # Switch to more conservative strategy
            suggestions['recommended_strategy'] = "conservative"
            suggestions['reasoning'].append(
                f"Performance degrading (trend={feedback.recent_success_trend}), "
                "use safer planning"
            )

        else:  # stable
            if feedback.recent_avg_reward > 2.0:
                suggestions['recommended_strategy'] = "aggressive"
                suggestions['reasoning'].append(
                    f"Performance stable and good (reward={feedback.recent_avg_reward:.2f}), "
                    "optimize for efficiency"
                )
            else:
                suggestions['recommended_strategy'] = "balanced"
                suggestions['reasoning'].append("Performance stable, maintain current approach")

        # 2. Identify RL-friendly subgoals (high confidence, high success)
        for subgoal, confidence in feedback.subgoal_confidence.items():
            success_rate = feedback.subgoal_success_rate.get(subgoal, 0.0)

            if confidence > 0.7 and success_rate > 0.7:
                suggestions['prioritize_subgoals'].append({
                    'subgoal': subgoal,
                    'confidence': confidence,
                    'success_rate': success_rate,
                    'reason': "RL handles this well"
                })

        # 3. Identify problematic subgoals (low success rate)
        for subgoal, success_rate in feedback.subgoal_success_rate.items():
            if success_rate < 0.5:
                suggestions['avoid_subgoals'].append({
                    'subgoal': subgoal,
                    'success_rate': success_rate,
                    'reason': "High failure rate"
                })

                # Suggest decomposition for complex subgoals
                if len(subgoal.split()) > 5:  # Long subgoal description
                    suggestions['decompose_further'].append({
                        'subgoal': subgoal,
                        'reason': "Complex subgoal with low success, needs breakdown"
                    })

        # 4. Address failure patterns
        if len(feedback.failure_patterns) > 0:
            top_failure = feedback.failure_patterns[0]
            suggestions['reasoning'].append(
                f"Common failure: {top_failure['pattern']} "
                f"(freq={top_failure['frequency']}) - {top_failure['analysis']}"
            )

        return suggestions

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get analyzer statistics

        Returns:
            Statistics dict
        """
        return {
            'total_episodes_tracked': len(self.episode_history),
            'unique_subgoals_seen': len(self.subgoal_stats),
            'total_failure_patterns': len(self.failure_pattern_counts),
            'subgoal_stats': dict(self.subgoal_stats)
        }

    def reset(self):
        """Reset all statistics"""
        self.episode_history.clear()
        self.subgoal_stats.clear()
        self.failure_pattern_counts.clear()
        print("✓ RL Feedback Analyzer reset")

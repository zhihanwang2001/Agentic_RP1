"""
Adaptive Prompt Optimizer for Co-Evolution Training

Dynamically adjusts LLM planning strategy based on RL feedback and performance trends.

Core Innovation: Enables LLM to "learn" through prompt strategy switching and
in-context learning, without requiring expensive fine-tuning.
"""

from typing import Dict, List, Any, Optional
from collections import deque
import numpy as np


# Planning Strategy Library
PLANNING_STRATEGIES = {
    "conservative": {
        "name": "Conservative Planning",
        "description": "Generate safe, step-by-step subgoals with redundant verification",
        "prompt_template": """
You are a conservative planner. Generate detailed, safe subgoals that:
- Break down complex tasks into small, verifiable steps
- Include verification steps (e.g., "verify product matches requirements")
- Prefer exploration over quick decisions
- Add backup plans for critical steps

Example approach: search → verify results → click carefully → double-check → proceed
""",
        "适用场景": "失败率高或初期探索阶段"
    },

    "aggressive": {
        "name": "Aggressive/Efficient Planning",
        "description": "Generate direct, minimal subgoals to maximize efficiency",
        "prompt_template": """
You are an efficiency-focused planner. Generate minimal, direct subgoals that:
- Skip redundant verification when confidence is high
- Combine related steps (e.g., "search and click top result")
- Prioritize speed over caution
- Trust RL executor to handle details

Example approach: search → click → buy (minimal steps)
""",
        "适用场景": "成功率稳定且高时，优化执行速度"
    },

    "exploratory": {
        "name": "Exploratory Planning",
        "description": "Generate diverse subgoals that gather information before deciding",
        "prompt_template": """
You are an exploratory planner. Generate information-gathering subgoals that:
- Explore multiple options before deciding
- Compare alternatives (e.g., "view top 3 products and compare")
- Collect comprehensive information
- Make informed decisions based on complete data

Example approach: search → browse multiple → compare → select best
""",
        "适用场景": "RL反馈不确定性高，需要更多信息"
    },

    "rl_guided": {
        "name": "RL-Guided Planning",
        "description": "Generate subgoals that align with RL policy strengths",
        "prompt_template": """
You are an RL-aware planner. Generate subgoals that:
- Prioritize actions the RL policy handles well
- Avoid subgoals that frequently fail in RL execution
- Structure tasks to match RL's learned patterns
- Trust RL for familiar scenarios, guide it through novel ones

Example: Use RL for standard patterns, provide detailed guidance for edge cases
""",
        "适用场景": "RL策略已训练充分，可依赖其判断"
    },

    "balanced": {
        "name": "Balanced Planning",
        "description": "Generate moderate subgoals balancing safety and efficiency",
        "prompt_template": """
You are a balanced planner. Generate reasonable subgoals that:
- Balance thoroughness with efficiency
- Include key verification but avoid over-planning
- Adapt complexity to task difficulty
- Mix trust in RL with strategic guidance

Example: search → verify key requirements → click → confirm → proceed
""",
        "适用场景": "性能稳定，维持现状"
    }
}


class AdaptivePromptOptimizer:
    """
    Optimizes LLM planning strategy based on performance feedback

    Key features:
    1. Strategy selection based on performance trends
    2. Automatic strategy switching when performance degrades
    3. Integration with RL feedback for informed decisions
    """

    def __init__(self, initial_strategy: str = "conservative"):
        """
        Initialize prompt optimizer

        Args:
            initial_strategy: Starting strategy name
        """
        self.current_strategy = initial_strategy
        self.strategy_history = deque(maxlen=50)  # Track strategy changes

        # Performance tracking per strategy
        self.strategy_performance = {
            strategy: {
                'episodes': 0,
                'successes': 0,
                'total_reward': 0.0,
                'avg_success_rate': 0.0
            }
            for strategy in PLANNING_STRATEGIES.keys()
        }

        # Recent performance window for trend analysis
        self.recent_performance = deque(maxlen=10)

        print(f"✓ Adaptive Prompt Optimizer initialized")
        print(f"  - Initial strategy: {initial_strategy}")
        print(f"  - Available strategies: {list(PLANNING_STRATEGIES.keys())}")

    def get_current_strategy(self) -> Dict[str, Any]:
        """
        Get current planning strategy details

        Returns:
            Strategy dict with name, description, and prompt template
        """
        return PLANNING_STRATEGIES[self.current_strategy]

    def build_planning_prompt(
        self,
        instruction: str,
        state: str,
        few_shot_examples: str = "",
        rl_suggestions: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Build complete planning prompt with current strategy

        Args:
            instruction: Task instruction
            state: Current environment state
            few_shot_examples: Formatted few-shot examples
            rl_suggestions: Optional RL feedback suggestions

        Returns:
            Complete prompt for LLM
        """
        strategy = self.get_current_strategy()

        prompt = f"""# Task Planning for WebShop Environment

## Current Strategy: {strategy['name']}
{strategy['prompt_template']}

{few_shot_examples}

## RL Executor Feedback:
"""

        # Add RL suggestions if available
        if rl_suggestions:
            if rl_suggestions.get('prioritize_subgoals'):
                prompt += "\nRL is confident with these subgoal types:\n"
                for item in rl_suggestions['prioritize_subgoals'][:3]:
                    prompt += f"  - {item['subgoal']} (confidence: {item['confidence']:.2f})\n"

            if rl_suggestions.get('avoid_subgoals'):
                prompt += "\nRL struggles with these subgoal types (avoid if possible):\n"
                for item in rl_suggestions['avoid_subgoals'][:3]:
                    prompt += f"  - {item['subgoal']} (success rate: {item['success_rate']:.1%})\n"

            if rl_suggestions.get('reasoning'):
                prompt += f"\nPerformance insight: {rl_suggestions['reasoning'][0]}\n"

        prompt += f"""
## Your Task:
Instruction: {instruction}

Current State: {state}

Generate a clear sequence of subgoals to accomplish this task.
Return ONLY the subgoal list, one per line, prefixed with numbers.

Example format:
1. Search for [product]
2. Click on matching item
3. Add to cart
4. Checkout

Your subgoal plan:
"""

        return prompt

    def update_strategy(
        self,
        recent_performance: List[Dict[str, Any]],
        rl_suggestions: Optional[Dict[str, Any]] = None
    ):
        """
        Update strategy based on recent performance and RL feedback

        Args:
            recent_performance: List of recent episode results
            rl_suggestions: RL feedback analyzer suggestions
        """
        if len(recent_performance) < 5:
            # Not enough data to make informed decision
            return

        # Analyze recent performance
        recent_success_rate = sum(1 for ep in recent_performance if ep.get('success', False)) / len(recent_performance)
        recent_avg_reward = np.mean([ep.get('reward', 0.0) for ep in recent_performance])

        # Update current strategy's performance
        current_stats = self.strategy_performance[self.current_strategy]
        current_stats['episodes'] += len(recent_performance)
        current_stats['successes'] += sum(1 for ep in recent_performance if ep.get('success', False))
        current_stats['total_reward'] += sum(ep.get('reward', 0.0) for ep in recent_performance)
        current_stats['avg_success_rate'] = current_stats['successes'] / current_stats['episodes']

        # Store performance
        self.recent_performance.append({
            'strategy': self.current_strategy,
            'success_rate': recent_success_rate,
            'avg_reward': recent_avg_reward
        })

        # Decide if strategy change is needed
        new_strategy = self._select_optimal_strategy(
            recent_success_rate,
            recent_avg_reward,
            rl_suggestions
        )

        if new_strategy != self.current_strategy:
            print(f"\n{'='*60}")
            print(f"  STRATEGY SWITCH: {self.current_strategy} → {new_strategy}")
            print(f"  Reason: Recent performance ({recent_success_rate:.1%} success, "
                  f"{recent_avg_reward:.2f} reward)")
            print(f"{'='*60}\n")

            self.current_strategy = new_strategy
            self.strategy_history.append({
                'episode': len(self.strategy_history),
                'old_strategy': self.current_strategy,
                'new_strategy': new_strategy,
                'performance': {
                    'success_rate': recent_success_rate,
                    'avg_reward': recent_avg_reward
                }
            })

    def _select_optimal_strategy(
        self,
        recent_success_rate: float,
        recent_avg_reward: float,
        rl_suggestions: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Select optimal strategy based on performance and RL feedback

        Args:
            recent_success_rate: Recent success rate
            recent_avg_reward: Recent average reward
            rl_suggestions: RL feedback suggestions

        Returns:
            Selected strategy name
        """
        # Priority 1: Use RL suggestion if available and strong
        if rl_suggestions and rl_suggestions.get('recommended_strategy'):
            recommended = rl_suggestions['recommended_strategy']

            # Trust recommendation if it's in our strategy library
            if recommended in PLANNING_STRATEGIES:
                # But not if current strategy is doing very well
                if recent_success_rate < 0.85:  # Only switch if not already excellent
                    return recommended

        # Priority 2: Performance-based selection
        if recent_success_rate >= 0.85 and recent_avg_reward >= 2.0:
            # Excellent performance - try aggressive for efficiency
            return "aggressive"

        elif recent_success_rate >= 0.70 and recent_avg_reward >= 1.5:
            # Good performance - maintain balanced approach
            return "balanced"

        elif recent_success_rate >= 0.50:
            # Moderate performance - use RL guidance if available
            if rl_suggestions and rl_suggestions.get('rl_usage_rate', 0) > 0.4:
                return "rl_guided"
            else:
                return "exploratory"

        else:
            # Poor performance - return to conservative
            return "conservative"

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get optimizer statistics

        Returns:
            Statistics dict
        """
        return {
            'current_strategy': self.current_strategy,
            'strategy_switches': len(self.strategy_history),
            'strategy_performance': self.strategy_performance,
            'recent_performance_trend': list(self.recent_performance)
        }

    def format_strategy_summary(self) -> str:
        """
        Format strategy performance summary for logging

        Returns:
            Formatted summary string
        """
        summary = "\n" + "="*60 + "\n"
        summary += "  STRATEGY PERFORMANCE SUMMARY\n"
        summary += "="*60 + "\n"

        for strategy, stats in self.strategy_performance.items():
            if stats['episodes'] > 0:
                marker = " ← CURRENT" if strategy == self.current_strategy else ""
                summary += f"\n{strategy.upper()}{marker}:\n"
                summary += f"  Episodes: {stats['episodes']}\n"
                summary += f"  Success Rate: {stats['avg_success_rate']:.1%}\n"
                summary += f"  Avg Reward: {stats['total_reward']/stats['episodes']:.2f}\n"

        summary += "\n" + "="*60 + "\n"
        return summary

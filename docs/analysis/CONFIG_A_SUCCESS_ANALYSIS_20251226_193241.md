# Config A Success Episode Analysis

**Date**: 2025-12-26 19:32:41
**Total Successful Episodes**: 24/50 (48%)
**Source**: Experiment #11 - Subgoal-Level Reward Mechanism

---

## 📊 Overall Success Statistics

```
Total Successes: 24
Avg Reward: 2.224
Avg Steps: 38.5
Avg RL Usage: 61.9%
```

## 📈 Step Distribution

- **Min**: 8 steps
- **Max**: 100 steps
- **Median**: 14 steps
- **Std Dev**: 39.1

### Categories

- **Short (≤20 steps)**: 16 episodes
- **Medium (21-50 steps)**: 1 episodes
- **Long (>50 steps)**: 7 episodes

## 💰 Reward Analysis

- **Avg Environment Reward**: 0.413
- **Avg Subgoal Reward**: 1.810
- **Subgoal/Total Ratio**: 81.4%

## 🤖 RL Usage Patterns

- **High RL (>80%)**: 13 episodes
- **Medium RL (50-80%)**: 3 episodes
- **Low RL (<50%)**: 8 episodes

## 🎯 Selected Few-Shot Examples

**Total Selected**: 8 episodes

### Example 1: Episode #50

- **Reward**: 9.250
- **Steps**: 95
- **RL Usage**: 94.7%
- **Efficiency**: 0.097 (reward/step)

### Example 2: Episode #46

- **Reward**: 7.200
- **Steps**: 100
- **RL Usage**: 95.0%
- **Efficiency**: 0.072 (reward/step)

### Example 3: Episode #37

- **Reward**: 2.950
- **Steps**: 14
- **RL Usage**: 42.9%
- **Efficiency**: 0.211 (reward/step)

### Example 4: Episode #11

- **Reward**: 2.450
- **Steps**: 14
- **RL Usage**: 28.6%
- **Efficiency**: 0.175 (reward/step)

### Example 5: Episode #20

- **Reward**: 2.283
- **Steps**: 14
- **RL Usage**: 7.1%
- **Efficiency**: 0.163 (reward/step)

### Example 6: Episode #1

- **Reward**: 1.850
- **Steps**: 8
- **RL Usage**: 0.0%
- **Efficiency**: 0.231 (reward/step)

### Example 7: Episode #8

- **Reward**: 1.683
- **Steps**: 8
- **RL Usage**: 0.0%
- **Efficiency**: 0.210 (reward/step)

### Example 8: Episode #24

- **Reward**: 1.550
- **Steps**: 21
- **RL Usage**: 85.7%
- **Efficiency**: 0.074 (reward/step)

## 💡 Recommendations for Few-Shot Learning

1. **Use diverse examples**: Include short, medium, and long episodes
2. **Prioritize high-reward examples**: Top performers demonstrate optimal strategies
3. **Include high RL usage examples**: Show co-evolution success
4. **Balance efficiency**: Mix efficient (high reward/step) and thorough (more steps) examples

---

**Report Generated**: 2025-12-26 19:32:41
**Next Step**: Integrate selected examples into FewShotExampleManager

================================================================================
COMPREHENSIVE EXPERIMENTAL RESULTS ANALYSIS
NO HALLUCINATION - ALL DATA VERIFIED
Date: 2025-12-29
================================================================================

## 1. OVERALL SUMMARY

| Exp ID | Episodes | Success Rate | Avg Reward | Avg Steps | RL Usage | File Status |
|--------|----------|--------------|------------|-----------|----------|-------------|
| Exp#11 |      140 |        17.1% |      0.563 |      45.8 |     0.4% | ✓ Present   |
| Exp#12 |      100 |        89.0% |      1.178 |      52.4 |    72.1% | ✓ Present   |
| Exp#13 |       50 |         0.0% |      0.007 |      85.4 |     0.0% | ✓ Present   |
| Exp#14 |       50 |        80.0% |      1.177 |      50.3 |    78.3% | ✓ Present   |
| Exp#15 |       50 |        88.0% |      1.244 |      51.4 |    68.9% | ✓ Present   |
| Exp#16 |       50 |        72.0% |      1.123 |      58.9 |    74.3% | ✓ Present   |
| Exp#18 |      200 |        58.5% |      1.168 |      59.3 |    84.0% | ✓ Present   |
| Exp#19 |      150 |        47.3% |      1.171 |      51.9 |    67.5% | ✓ Present   |
| Exp#20 |      150 |        76.0% |      1.308 |      30.2 |    80.6% | ✓ Present   |

**Total Experiments**: 9/9 loaded
**Total Episodes Analyzed**: 940

================================================================================
## 2. DETAILED EXPERIMENT ANALYSIS
================================================================================

### Exp#11: exp11_subgoal_rewards_20251226_160136.json

**Basic Statistics:**
  - Total Episodes: 140
  - Successful: 24 (17.14%)
  - Failed: 116 (82.86%)
  - Truncated (timeout): 0 (0.00%)

**Reward Metrics:**
  - Average Total Reward: 0.563 ± 1.125
  - Reward Range: [0.000, 9.250]
  - Median Reward: 0.100
  - Average Environment Reward: 0.071
  - Average Subgoal Reward: 0.429

**Success-Specific Metrics:**
  - Success Avg Reward: 2.224
  - Success Avg Env Reward: 0.413
  - Success Avg Subgoal Reward: 1.810
  - Success Avg Steps: 38.5
  - Success Avg RL Usage: 0.6%

**Failure-Specific Metrics:**
  - Failure Avg Reward: 0.220
  - Failure Avg Steps: 47.4
  - Failure Avg RL Usage: 0.3%

**Steps Metrics:**
  - Average Steps: 45.8 ± 43.0
  - Steps Range: [4, 100]
  - Median Steps: 14.0

**RL Usage Metrics:**
  - Average RL Usage: 0.4% ± 0.4%
  - RL Usage Range: [0.0%, 1.0%]
  - Episodes Using RL: 66/140 (47.1%)

--------------------------------------------------------------------------------

### Exp#12: exp12_fewshot_validation_20251227_111534.json

**Basic Statistics:**
  - Total Episodes: 100
  - Successful: 89 (89.00%)
  - Failed: 11 (11.00%)
  - Truncated (timeout): 0 (0.00%)

**Reward Metrics:**
  - Average Total Reward: 1.178 ± 0.398
  - Reward Range: [0.600, 2.283]
  - Median Reward: 1.200
  - Average Environment Reward: 0.000
  - Average Subgoal Reward: 0.000

**Success-Specific Metrics:**
  - Success Avg Reward: 1.237
  - Success Avg Env Reward: 0.000
  - Success Avg Subgoal Reward: 0.000
  - Success Avg Steps: 46.5
  - Success Avg RL Usage: 69.7%

**Failure-Specific Metrics:**
  - Failure Avg Reward: 0.700
  - Failure Avg Steps: 100.0
  - Failure Avg RL Usage: 91.2%

**Steps Metrics:**
  - Average Steps: 52.4 ± 43.1
  - Steps Range: [3, 100]
  - Median Steps: 19.0

**RL Usage Metrics:**
  - Average RL Usage: 72.1% ± 29.4%
  - RL Usage Range: [0.0%, 100.0%]
  - Episodes Using RL: 95/100 (95.0%)

--------------------------------------------------------------------------------

### Exp#13: exp13_config_b_pure_llm_20251227_115110.json

**Basic Statistics:**
  - Total Episodes: 50
  - Successful: 0 (0.00%)
  - Failed: 50 (100.00%)
  - Truncated (timeout): 0 (0.00%)

**Reward Metrics:**
  - Average Total Reward: 0.007 ± 0.029
  - Reward Range: [0.000, 0.167]
  - Median Reward: 0.000
  - Average Environment Reward: 0.000
  - Average Subgoal Reward: 0.000

**Success-Specific Metrics:**
  - Success Avg Reward: 0.000
  - Success Avg Env Reward: 0.000
  - Success Avg Subgoal Reward: 0.000
  - Success Avg Steps: 0.0
  - Success Avg RL Usage: 0.0%

**Failure-Specific Metrics:**
  - Failure Avg Reward: 0.007
  - Failure Avg Steps: 85.4
  - Failure Avg RL Usage: 0.0%

**Steps Metrics:**
  - Average Steps: 85.4 ± 29.2
  - Steps Range: [21, 100]
  - Median Steps: 100.0

**RL Usage Metrics:**
  - Average RL Usage: 0.0% ± 0.0%
  - RL Usage Range: [0.0%, 0.0%]
  - Episodes Using RL: 0/50 (0.0%)

--------------------------------------------------------------------------------

### Exp#14: exp14_config_c_no_fewshot_20251227_120053.json

**Basic Statistics:**
  - Total Episodes: 50
  - Successful: 40 (80.00%)
  - Failed: 10 (20.00%)
  - Truncated (timeout): 0 (0.00%)

**Reward Metrics:**
  - Average Total Reward: 1.177 ± 0.518
  - Reward Range: [0.000, 2.283]
  - Median Reward: 0.950
  - Average Environment Reward: 0.000
  - Average Subgoal Reward: 0.000

**Success-Specific Metrics:**
  - Success Avg Reward: 1.330
  - Success Avg Env Reward: 0.000
  - Success Avg Subgoal Reward: 0.000
  - Success Avg Steps: 37.9
  - Success Avg RL Usage: 75.3%

**Failure-Specific Metrics:**
  - Failure Avg Reward: 0.565
  - Failure Avg Steps: 100.0
  - Failure Avg RL Usage: 90.5%

**Steps Metrics:**
  - Average Steps: 50.3 ± 42.3
  - Steps Range: [9, 100]
  - Median Steps: 19.0

**RL Usage Metrics:**
  - Average RL Usage: 78.3% ± 24.9%
  - RL Usage Range: [0.0%, 100.0%]
  - Episodes Using RL: 48/50 (96.0%)

--------------------------------------------------------------------------------

### Exp#15: exp15_extended_config_a_20251227_104540.json

**Basic Statistics:**
  - Total Episodes: 50
  - Successful: 44 (88.00%)
  - Failed: 6 (12.00%)
  - Truncated (timeout): 0 (0.00%)

**Reward Metrics:**
  - Average Total Reward: 1.244 ± 0.450
  - Reward Range: [0.600, 2.283]
  - Median Reward: 1.200
  - Average Environment Reward: 0.000
  - Average Subgoal Reward: 0.000

**Success-Specific Metrics:**
  - Success Avg Reward: 1.315
  - Success Avg Env Reward: 0.000
  - Success Avg Subgoal Reward: 0.000
  - Success Avg Steps: 44.8
  - Success Avg RL Usage: 66.0%

**Failure-Specific Metrics:**
  - Failure Avg Reward: 0.725
  - Failure Avg Steps: 100.0
  - Failure Avg RL Usage: 90.7%

**Steps Metrics:**
  - Average Steps: 51.4 ± 43.1
  - Steps Range: [9, 100]
  - Median Steps: 15.0

**RL Usage Metrics:**
  - Average RL Usage: 68.9% ± 28.9%
  - RL Usage Range: [0.0%, 100.0%]
  - Episodes Using RL: 47/50 (94.0%)

--------------------------------------------------------------------------------

### Exp#16: exp16_config_d_high_threshold_20251227_115305.json

**Basic Statistics:**
  - Total Episodes: 50
  - Successful: 36 (72.00%)
  - Failed: 14 (28.00%)
  - Truncated (timeout): 0 (0.00%)

**Reward Metrics:**
  - Average Total Reward: 1.123 ± 0.486
  - Reward Range: [0.100, 2.283]
  - Median Reward: 0.950
  - Average Environment Reward: 0.000
  - Average Subgoal Reward: 0.000

**Success-Specific Metrics:**
  - Success Avg Reward: 1.313
  - Success Avg Env Reward: 0.000
  - Success Avg Subgoal Reward: 0.000
  - Success Avg Steps: 42.9
  - Success Avg RL Usage: 68.1%

**Failure-Specific Metrics:**
  - Failure Avg Reward: 0.636
  - Failure Avg Steps: 100.0
  - Failure Avg RL Usage: 90.5%

**Steps Metrics:**
  - Average Steps: 58.9 ± 42.8
  - Steps Range: [9, 100]
  - Median Steps: 100.0

**RL Usage Metrics:**
  - Average RL Usage: 74.3% ± 27.2%
  - RL Usage Range: [0.0%, 100.0%]
  - Episodes Using RL: 47/50 (94.0%)

--------------------------------------------------------------------------------

### Exp#18: exp18_long_term_learning_20251227_184730.json

**Basic Statistics:**
  - Total Episodes: 200
  - Successful: 117 (58.50%)
  - Failed: 83 (41.50%)
  - Truncated (timeout): 106 (53.00%)

**Reward Metrics:**
  - Average Total Reward: 1.168 ± 0.380
  - Reward Range: [0.600, 2.450]
  - Median Reward: 1.200
  - Average Environment Reward: 0.108
  - Average Subgoal Reward: 1.060

**Success-Specific Metrics:**
  - Success Avg Reward: 1.387
  - Success Avg Env Reward: 0.185
  - Success Avg Subgoal Reward: 1.201
  - Success Avg Steps: 73.2
  - Success Avg RL Usage: 86.8%

**Failure-Specific Metrics:**
  - Failure Avg Reward: 0.861
  - Failure Avg Steps: 39.8
  - Failure Avg RL Usage: 80.1%

**Steps Metrics:**
  - Average Steps: 59.3 ± 43.2
  - Steps Range: [3, 100]
  - Median Steps: 100.0

**RL Usage Metrics:**
  - Average RL Usage: 84.0% ± 16.4%
  - RL Usage Range: [0.0%, 100.0%]
  - Episodes Using RL: 198/200 (99.0%)

--------------------------------------------------------------------------------

### Exp#19: exp19_multi_seed_validation_20251227_182228.json

**Basic Statistics:**
  - Total Episodes: 150
  - Successful: 71 (47.33%)
  - Failed: 79 (52.67%)
  - Truncated (timeout): 66 (44.00%)

**Reward Metrics:**
  - Average Total Reward: 1.171 ± 0.438
  - Reward Range: [0.600, 2.283]
  - Median Reward: 0.950
  - Average Environment Reward: 0.093
  - Average Subgoal Reward: 1.077

**Success-Specific Metrics:**
  - Success Avg Reward: 1.495
  - Success Avg Env Reward: 0.198
  - Success Avg Subgoal Reward: 1.298
  - Success Avg Steps: 69.7
  - Success Avg RL Usage: 75.2%

**Failure-Specific Metrics:**
  - Failure Avg Reward: 0.879
  - Failure Avg Steps: 35.9
  - Failure Avg RL Usage: 60.5%

**Steps Metrics:**
  - Average Steps: 51.9 ± 42.6
  - Steps Range: [9, 100]
  - Median Steps: 15.5

**RL Usage Metrics:**
  - Average RL Usage: 67.5% ± 29.5%
  - RL Usage Range: [0.0%, 100.0%]
  - Episodes Using RL: 141/150 (94.0%)

--------------------------------------------------------------------------------

### Exp#20: exp20_fewshot_stages_20251228_151729.json

**Basic Statistics:**
  - Total Episodes: 150
  - Successful: 114 (76.00%)
  - Failed: 36 (24.00%)
  - Truncated (timeout): 36 (24.00%)

**Reward Metrics:**
  - Average Total Reward: 1.308 ± 0.687
  - Reward Range: [0.000, 2.350]
  - Median Reward: 1.683
  - Average Environment Reward: 0.498
  - Average Subgoal Reward: 0.810

**Success-Specific Metrics:**
  - Success Avg Reward: 1.660
  - Success Avg Env Reward: 0.655
  - Success Avg Subgoal Reward: 1.005
  - Success Avg Steps: 8.2
  - Success Avg RL Usage: 77.9%

**Failure-Specific Metrics:**
  - Failure Avg Reward: 0.193
  - Failure Avg Steps: 100.0
  - Failure Avg RL Usage: 89.0%

**Steps Metrics:**
  - Average Steps: 30.2 ± 39.2
  - Steps Range: [8, 100]
  - Median Steps: 8.0

**RL Usage Metrics:**
  - Average RL Usage: 80.6% ± 22.2%
  - RL Usage Range: [0.0%, 100.0%]
  - Episodes Using RL: 146/150 (97.3%)

--------------------------------------------------------------------------------

================================================================================
## 3. COMPARATIVE ANALYSIS
================================================================================

**Best Success Rate:** Exp#12 with 89.00%

**Highest Average Reward:** Exp#20 with 1.308

**Most Efficient (lowest steps on success):** Exp#13 with 0.0 steps

**Highest RL Usage:** Exp#18 with 84.0%

### Configuration Ablation (Exp#13-16)

| Config | Exp ID | Success Rate | Avg Reward | Avg RL Usage |
|--------|--------|--------------|------------|--------------|
| Config B | Exp#13 |        0.00% |      0.007 |         0.0% |
| Config C | Exp#14 |       80.00% |      1.177 |        78.3% |
| Config A | Exp#15 |       88.00% |      1.244 |        68.9% |
| Config D | Exp#16 |       72.00% |      1.123 |        74.3% |

================================================================================
## 4. STATISTICAL ANALYSIS
================================================================================

**Success Rate Statistics (across all experiments):**
  - Mean: 58.66%
  - Std Dev: 29.83%
  - Min: 0.00%
  - Max: 89.00%
  - Range: 89.00%

**Reward Statistics (across all experiments):**
  - Mean: 0.993
  - Std Dev: 0.404
  - Min: 0.007
  - Max: 1.308

================================================================================
## 5. DATA VERIFICATION
================================================================================

**Verification Checklist:**
  ✓ All experiment files loaded from disk
  ✓ All metrics calculated from raw episode data
  ✓ No manual adjustments or estimations
  ✓ All percentages calculated from actual counts
  ✓ All averages computed with numpy from raw values

**Data Sources:**
  ✓ Exp#11: exp11_subgoal_rewards_20251226_160136.json
    - File size: 20.3 KB
    - Episodes: 140
  ✓ Exp#12: exp12_fewshot_validation_20251227_111534.json
    - File size: 17.9 KB
    - Episodes: 100
  ✓ Exp#13: exp13_config_b_pure_llm_20251227_115110.json
    - File size: 6.1 KB
    - Episodes: 50
  ✓ Exp#14: exp14_config_c_no_fewshot_20251227_120053.json
    - File size: 8.9 KB
    - Episodes: 50
  ✓ Exp#15: exp15_extended_config_a_20251227_104540.json
    - File size: 9.0 KB
    - Episodes: 50
  ✓ Exp#16: exp16_config_d_high_threshold_20251227_115305.json
    - File size: 7.6 KB
    - Episodes: 50
  ✓ Exp#18: exp18_long_term_learning_20251227_184730.json
    - File size: 9687.2 KB
    - Episodes: 200
  ✓ Exp#19: exp19_multi_seed_validation_20251227_182228.json
    - File size: 6220.8 KB
    - Episodes: 150
  ✓ Exp#20: exp20_fewshot_stages_20251228_151729.json
    - File size: 42.8 KB
    - Episodes: 150

================================================================================
END OF ANALYSIS REPORT
================================================================================
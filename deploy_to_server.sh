#!/bin/bash

# 服务器部署脚本
# 将所有新实验和脚本上传到服务器并执行

echo "=================================="
echo "  Server Deployment Script"
echo "=================================="
echo ""

# 服务器信息
SERVER="root@i-2.gpushare.com"
PORT="59825"
PASSWORD="bpCaah3auwMUeWcfmpW9UMUREzD2yYFc"
REMOTE_DIR="/hy-tmp/hierarchical_rl_sb3"

echo "Target Server: $SERVER:$PORT"
echo "Remote Directory: $REMOTE_DIR"
echo ""

# 创建临时打包目录
TEMP_DIR="./temp_deployment"
mkdir -p $TEMP_DIR

echo "Step 1: Packaging new experiments..."
echo "────────────────────────────────────"

# 复制新实验文件
cp experiments/experiment_21_pure_llm_fixed.py $TEMP_DIR/
cp experiments/experiment_22_ppo_baseline.py $TEMP_DIR/
cp scripts/statistical_significance_analysis.py $TEMP_DIR/

# 复制配置文件
cp config/config.yaml $TEMP_DIR/

# 创建README
cat > $TEMP_DIR/README_DEPLOYMENT.md << 'EOF'
# Deployment Package for Phase 1 Experiments

## Included Files

### New Experiments:
1. **experiment_21_pure_llm_fixed.py** - Fixed Pure LLM baseline
   - Expected: 35-50% success rate
   - Current Exp#11 Config B has 0% (broken implementation)

2. **experiment_22_ppo_baseline.py** - PPO baseline comparison
   - Expected: 20-35% success rate
   - Standard RL algorithm for comparison

3. **statistical_significance_analysis.py** - Statistical analysis script
   - Generates 95% confidence intervals
   - Performs t-tests and effect size calculations
   - Outputs LaTeX tables and Markdown reports

## Execution Order

```bash
# 1. Pure LLM Baseline (修复版)
cd /hy-tmp/hierarchical_rl_sb3
python experiments/experiment_21_pure_llm_fixed.py

# 2. PPO Baseline
python experiments/experiment_22_ppo_baseline.py

# 3. Statistical Analysis (after all experiments complete)
python scripts/statistical_significance_analysis.py
```

## Expected Runtime

- Exp#21 (Pure LLM): ~4-6 hours (100 episodes)
- Exp#22 (PPO): ~6-8 hours (50K training + 100 eval)
- Statistical Analysis: ~5 minutes

## Expected Results

### Exp#21 (Pure LLM Fixed):
- Success Rate: 35-50%
- This will replace the broken 0% baseline

### Exp#22 (PPO Baseline):
- Success Rate: 20-35%
- Comparison point for Full System (89%)

## Verification

After experiments complete, check:
1. experiments/results/exp21_pure_llm_fixed_*.json
2. experiments/results/exp22_ppo_baseline_*.json
3. experiments/results/STATISTICAL_ANALYSIS_REPORT.md

## Next Steps

1. Download results to local machine
2. Update paper with new baselines
3. Run Phase 2 experiments (ALFRED, learning curves)
EOF

echo "✓ Package prepared"
echo ""

echo "Step 2: Creating deployment archive..."
echo "────────────────────────────────────"

# 打包
tar -czf deployment_phase1.tar.gz -C $TEMP_DIR .

echo "✓ Archive created: deployment_phase1.tar.gz"
echo ""

echo "Step 3: Uploading to server..."
echo "────────────────────────────────────"

# 使用sshpass上传
if command -v sshpass &> /dev/null; then
    # Upload archive
    sshpass -p "$PASSWORD" scp -P $PORT deployment_phase1.tar.gz $SERVER:$REMOTE_DIR/

    echo "✓ Upload complete"
    echo ""

    echo "Step 4: Extracting and setting up on server..."
    echo "────────────────────────────────────"

    # SSH执行命令
    sshpass -p "$PASSWORD" ssh -p $PORT $SERVER << ENDSSH
cd $REMOTE_DIR
echo "Current directory: \$(pwd)"

# Extract
echo "Extracting deployment package..."
tar -xzf deployment_phase1.tar.gz

# Make scripts executable
chmod +x experiments/experiment_21_pure_llm_fixed.py
chmod +x experiments/experiment_22_ppo_baseline.py
chmod +x scripts/statistical_significance_analysis.py

echo "✓ Extraction complete"
echo ""
echo "Files deployed:"
ls -lh experiment*.py scripts/statistical_significance_analysis.py 2>/dev/null || echo "  (listing from \$REMOTE_DIR root)"

echo ""
echo "Ready to run experiments!"
echo ""
echo "Quick start commands:"
echo "  1. cd $REMOTE_DIR"
echo "  2. python experiments/experiment_21_pure_llm_fixed.py"
echo "  3. python experiments/experiment_22_ppo_baseline.py"
echo "  4. python scripts/statistical_significance_analysis.py"
ENDSSH

    echo ""
    echo "✓ Deployment complete!"

else
    echo "⚠️ sshpass not found. Manual upload required:"
    echo ""
    echo "Run these commands manually:"
    echo "  scp -P $PORT deployment_phase1.tar.gz $SERVER:$REMOTE_DIR/"
    echo "  ssh -p $PORT $SERVER"
    echo "  cd $REMOTE_DIR && tar -xzf deployment_phase1.tar.gz"
fi

echo ""
echo "Step 5: Cleanup..."
echo "────────────────────────────────────"

# 清理临时文件
rm -rf $TEMP_DIR
echo "✓ Temporary files cleaned"

echo ""
echo "=================================="
echo "  Deployment Summary"
echo "=================================="
echo ""
echo "Package: deployment_phase1.tar.gz"
echo "Contents:"
echo "  - experiment_21_pure_llm_fixed.py"
echo "  - experiment_22_ppo_baseline.py"
echo "  - statistical_significance_analysis.py"
echo "  - config.yaml"
echo "  - README_DEPLOYMENT.md"
echo ""
echo "Next Steps:"
echo "  1. SSH to server: ssh -p $PORT $SERVER"
echo "  2. Navigate: cd $REMOTE_DIR"
echo "  3. Run experiments (see README_DEPLOYMENT.md)"
echo ""
echo "Done!"

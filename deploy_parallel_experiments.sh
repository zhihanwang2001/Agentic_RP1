#!/bin/bash
################################################################################
# Parallel Experiments Deployment Script
################################################################################
#
# PURPOSE:
#   Deploy and launch all supplementary experiments (Exp#25, 26, 30, 31, 32)
#   to the server for parallel execution.
#
# EXPERIMENTS TO DEPLOY:
#   Phase 1 (Critical for paper):
#   - Exp#30: Multi-seed validation (seed=42)
#   - Exp#31: Multi-seed validation (seed=123)
#   - Exp#32: Multi-seed validation (seed=456)
#   - Exp#25: Ablation - w/o Subgoal Controller
#   - Exp#26: Ablation - w/o Semantic Mapping
#
# SERVER INFO:
#   Host: root@i-2.gpushare.com
#   Port: 59825
#   Directory: /hy-tmp/hierarchical_rl_sb3
#
# ESTIMATED TIME:
#   - Packaging: 1-2 minutes
#   - Upload: 2-3 minutes
#   - Deployment: 1 minute
#   - Total: ~5 minutes
#
# ESTIMATED EXECUTION TIME (on server):
#   - Each experiment: 3-4 hours
#   - If parallel (5 experiments): 3-4 hours total
#   - If sequential: 15-20 hours total
#
# USAGE:
#   bash deploy_parallel_experiments.sh
#
################################################################################

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Server configuration
SERVER_HOST="root@i-2.gpushare.com"
SERVER_PORT="59825"
SERVER_PASSWORD="bpCaah3auwMUeWcfmpW9UMUREzD2yYFc"
SERVER_DIR="/hy-tmp/hierarchical_rl_sb3"

# Print header
echo ""
echo "================================================================================"
echo "  PARALLEL EXPERIMENTS DEPLOYMENT"
echo "================================================================================"
echo ""
echo "This script will:"
echo "  1. Package all new experiment files"
echo "  2. Upload to server: ${SERVER_HOST}"
echo "  3. Extract and setup on server"
echo "  4. Launch experiments in parallel"
echo ""
echo "Experiments to deploy:"
echo "  - Exp#30: Multi-seed (seed=42)"
echo "  - Exp#31: Multi-seed (seed=123)"
echo "  - Exp#32: Multi-seed (seed=456)"
echo "  - Exp#25: Ablation w/o Subgoal Controller"
echo "  - Exp#26: Ablation w/o Semantic Mapping"
echo ""
echo "================================================================================"
echo ""

# Step 1: Package all new experiment files
echo -e "${BLUE}[Step 1/5] Packaging experiment files...${NC}"
echo ""

PACKAGE_NAME="parallel_experiments_$(date +%Y%m%d_%H%M%S).tar.gz"

echo "Creating package: ${PACKAGE_NAME}"
echo ""

# List of files to include
FILES_TO_PACKAGE=(
    # New experiment scripts
    "experiments/experiment_25_no_subgoal_controller.py"
    "experiments/experiment_26_no_semantic_mapping.py"
    "experiments/experiment_30_multiseed.py"
    "experiments/experiment_31_multiseed.py"
    "experiments/experiment_32_multiseed.py"

    # Core model files (in case of updates)
    "models/llm_planner.py"
    "models/subgoal_controller.py"
    "models/rl_executor.py"
    "models/semantic_mapper.py"
    "models/embedding_rl_policy.py"
    "models/action_formatter.py"

    # Environment files
    "env/webshop_wrapper.py"
    "env/__init__.py"

    # Configuration
    "config/config.yaml"

    # Requirements (in case of new dependencies)
    "requirements.txt"
)

# Check if all files exist
echo "Checking files..."
MISSING_FILES=()
for file in "${FILES_TO_PACKAGE[@]}"; do
    if [ ! -f "$file" ]; then
        MISSING_FILES+=("$file")
    fi
done

if [ ${#MISSING_FILES[@]} -gt 0 ]; then
    echo -e "${RED}Error: Missing files:${NC}"
    for file in "${MISSING_FILES[@]}"; do
        echo "  - $file"
    done
    exit 1
fi

echo "✓ All files found"
echo ""

# Create tar.gz package
echo "Creating package..."
tar czf "${PACKAGE_NAME}" "${FILES_TO_PACKAGE[@]}"

PACKAGE_SIZE=$(du -h "${PACKAGE_NAME}" | cut -f1)
echo -e "${GREEN}✓ Package created: ${PACKAGE_NAME} (${PACKAGE_SIZE})${NC}"
echo ""

# Step 2: Upload to server
echo -e "${BLUE}[Step 2/5] Uploading to server...${NC}"
echo ""

echo "Uploading to: ${SERVER_HOST}:${SERVER_PORT}${SERVER_DIR}/"
sshpass -p "${SERVER_PASSWORD}" scp -P ${SERVER_PORT} \
    "${PACKAGE_NAME}" \
    "${SERVER_HOST}:${SERVER_DIR}/"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Upload successful${NC}"
else
    echo -e "${RED}✗ Upload failed${NC}"
    exit 1
fi
echo ""

# Step 3: Extract on server
echo -e "${BLUE}[Step 3/5] Extracting files on server...${NC}"
echo ""

sshpass -p "${SERVER_PASSWORD}" ssh -p ${SERVER_PORT} "${SERVER_HOST}" << EOF
cd ${SERVER_DIR}

echo "Current directory: \$(pwd)"
echo ""

echo "Extracting package..."
tar xzf ${PACKAGE_NAME}

if [ \$? -eq 0 ]; then
    echo "✓ Extraction successful"

    echo ""
    echo "Verifying files..."
    ls -lh experiments/experiment_{25,26,30,31,32}*.py 2>/dev/null | head -10

    echo ""
    echo "Checking Python environment..."
    python --version
    which python

else
    echo "✗ Extraction failed"
    exit 1
fi
EOF

echo -e "${GREEN}✓ Files extracted on server${NC}"
echo ""

# Step 4: Check current experiments
echo -e "${BLUE}[Step 4/5] Checking current experiments on server...${NC}"
echo ""

echo "Checking for running experiments..."
sshpass -p "${SERVER_PASSWORD}" ssh -p ${SERVER_PORT} "${SERVER_HOST}" << 'EOF'
cd /hy-tmp/hierarchical_rl_sb3

echo ""
echo "Currently running experiments:"
echo "─────────────────────────────────────────────────────────────"
ps aux | grep 'python.*experiment' | grep -v grep | awk '{print "PID " $2 ": " $11 " " $12}'

if [ $? -ne 0 ] || [ $(ps aux | grep 'python.*experiment' | grep -v grep | wc -l) -eq 0 ]; then
    echo "No experiments currently running"
fi

echo ""
echo "Recent experiment logs:"
echo "─────────────────────────────────────────────────────────────"
ls -lth exp*.log 2>/dev/null | head -5

echo ""
echo "Recent result files:"
echo "─────────────────────────────────────────────────────────────"
ls -lth experiments/results/*.json 2>/dev/null | head -5

echo ""
EOF

echo ""

# Step 5: Launch experiments
echo -e "${BLUE}[Step 5/5] Launching experiments...${NC}"
echo ""

echo -e "${YELLOW}WARNING: This will launch 5 experiments in parallel!${NC}"
echo "Each experiment runs for ~100 episodes (~3-4 hours)"
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Deployment cancelled by user"
    exit 0
fi

echo ""
echo "Launching experiments on server..."
echo ""

sshpass -p "${SERVER_PASSWORD}" ssh -p ${SERVER_PORT} "${SERVER_HOST}" << 'EOF'
cd /hy-tmp/hierarchical_rl_sb3

echo "================================================================================"
echo "  LAUNCHING PARALLEL EXPERIMENTS"
echo "================================================================================"
echo ""

# Function to launch experiment
launch_experiment() {
    local exp_script=$1
    local log_file=$2
    local exp_name=$3

    echo "Launching ${exp_name}..."
    nohup python -u ${exp_script} > ${log_file} 2>&1 &
    local pid=$!
    echo "  ✓ ${exp_name} launched - PID: ${pid}"
    echo "  Log: ${log_file}"
    sleep 3  # Wait a bit before next launch
    echo ""
}

# Launch experiments
echo "Starting experiment launches..."
echo ""

# Multi-seed experiments (highest priority)
launch_experiment "experiments/experiment_30_multiseed.py" "exp30_seed42.log" "Exp#30 (seed=42)"
launch_experiment "experiments/experiment_31_multiseed.py" "exp31_seed123.log" "Exp#31 (seed=123)"
launch_experiment "experiments/experiment_32_multiseed.py" "exp32_seed456.log" "Exp#32 (seed=456)"

# Ablation experiments
launch_experiment "experiments/experiment_25_no_subgoal_controller.py" "exp25_no_controller.log" "Exp#25 (w/o Controller)"
launch_experiment "experiments/experiment_26_no_semantic_mapping.py" "exp26_no_semantic.log" "Exp#26 (w/o Semantic)"

echo "================================================================================"
echo "  ALL EXPERIMENTS LAUNCHED"
echo "================================================================================"
echo ""

echo "Running experiments:"
ps aux | grep 'python.*experiment_[23]' | grep -v grep | awk '{print "  PID " $2 ": " $11 " " $12}'

echo ""
echo "Log files:"
ls -lh exp*.log | tail -5

echo ""
echo "================================================================================"
echo "  MONITORING INSTRUCTIONS"
echo "================================================================================"
echo ""
echo "To monitor progress:"
echo "  1. Check all logs:      tail -f exp*.log"
echo "  2. Check specific log:  tail -f exp30_seed42.log"
echo "  3. Check processes:     ps aux | grep experiment"
echo "  4. Check results:       ls -lth experiments/results/*.json | head"
echo ""
echo "To monitor from local machine:"
echo "  bash monitor_experiments.sh"
echo ""
echo "================================================================================"
echo ""

EOF

# Final summary
echo ""
echo "================================================================================"
echo "  DEPLOYMENT COMPLETE"
echo "================================================================================"
echo ""
echo -e "${GREEN}✓ All experiments successfully deployed and launched${NC}"
echo ""
echo "Deployed experiments:"
echo "  - Exp#30: Multi-seed validation (seed=42)"
echo "  - Exp#31: Multi-seed validation (seed=123)"
echo "  - Exp#32: Multi-seed validation (seed=456)"
echo "  - Exp#25: Ablation w/o Subgoal Controller"
echo "  - Exp#26: Ablation w/o Semantic Mapping"
echo ""
echo "Expected completion: 3-4 hours (if sufficient GPU resources)"
echo ""
echo "Next steps:"
echo "  1. Monitor progress:"
echo "     bash monitor_experiments.sh"
echo ""
echo "  2. Check logs on server:"
echo "     ssh -p ${SERVER_PORT} ${SERVER_HOST}"
echo "     cd ${SERVER_DIR}"
echo "     tail -f exp*.log"
echo ""
echo "  3. Download results (after completion):"
echo "     scp -P ${SERVER_PORT} ${SERVER_HOST}:${SERVER_DIR}/experiments/results/exp*.json ./experiments/results/"
echo ""
echo "================================================================================"
echo ""

# Cleanup local package
echo "Cleaning up local package..."
rm -f "${PACKAGE_NAME}"
echo -e "${GREEN}✓ Local package removed${NC}"
echo ""

echo "Deployment script completed!"
echo ""

#!/bin/bash
################################################################################
# Experiments Monitoring Script
################################################################################
#
# PURPOSE:
#   Monitor progress of all running experiments on the server
#
# FEATURES:
#   - Show running experiments (PIDs, names)
#   - Display latest progress from logs
#   - Show success rates and statistics
#   - List result files
#   - Disk usage
#   - Estimated completion time
#
# USAGE:
#   bash monitor_experiments.sh              # One-time check
#   bash monitor_experiments.sh --watch      # Continuous monitoring
#   bash monitor_experiments.sh --detailed   # Detailed view
#
################################################################################

set -e

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Server configuration
SERVER_HOST="root@i-2.gpushare.com"
SERVER_PORT="59825"
SERVER_PASSWORD="bpCaah3auwMUeWcfmpW9UMUREzD2yYFc"
SERVER_DIR="/hy-tmp/hierarchical_rl_sb3"

# Parse arguments
WATCH_MODE=false
DETAILED_MODE=false

for arg in "$@"; do
    case $arg in
        --watch)
            WATCH_MODE=true
            ;;
        --detailed)
            DETAILED_MODE=true
            ;;
        --help)
            echo "Usage: bash monitor_experiments.sh [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --watch      Continuous monitoring (refresh every 60s)"
            echo "  --detailed   Show detailed logs and statistics"
            echo "  --help       Show this help message"
            echo ""
            exit 0
            ;;
    esac
done

# Function to display timestamp
show_timestamp() {
    echo -e "${CYAN}[$(date '+%Y-%m-%d %H:%M:%S')]${NC}"
}

# Function to monitor experiments
monitor_experiments() {
    clear

    echo ""
    echo "================================================================================"
    echo "  EXPERIMENTS MONITORING DASHBOARD"
    echo "================================================================================"
    show_timestamp
    echo ""

    sshpass -p "${SERVER_PASSWORD}" ssh -p ${SERVER_PORT} "${SERVER_HOST}" << 'EOF'
cd /hy-tmp/hierarchical_rl_sb3

echo ""
echo "╔════════════════════════════════════════════════════════════════════════════╗"
echo "║                         RUNNING EXPERIMENTS                                ║"
echo "╚════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Check running experiments
RUNNING_EXPS=$(ps aux | grep 'python.*experiment_[23]' | grep -v grep)

if [ -z "$RUNNING_EXPS" ]; then
    echo "  ⚠ No experiments currently running"
else
    echo "$RUNNING_EXPS" | awk '{
        pid=$2
        start=$9
        cmd=$11 " " $12
        print "  PID " pid " | Started: " start " | " cmd
    }'

    echo ""
    echo "  Total running: $(echo "$RUNNING_EXPS" | wc -l) experiments"
fi

echo ""
echo "╔════════════════════════════════════════════════════════════════════════════╗"
echo "║                         LATEST PROGRESS                                    ║"
echo "╚════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Function to extract progress from log
show_log_progress() {
    local log_file=$1
    local exp_name=$2

    if [ -f "$log_file" ]; then
        echo "┌─ ${exp_name} ──────────────────────────────────────────"

        # Get latest episode number
        LATEST_EPISODE=$(grep -E "Episode [0-9]+/[0-9]+" "$log_file" | tail -1 | grep -oE "Episode [0-9]+/[0-9]+" || echo "No episodes yet")

        # Get latest success/fail status
        LATEST_STATUS=$(grep -E "(✓ SUCCESS|✗ FAIL)" "$log_file" | tail -1 || echo "No status yet")

        # Get latest progress report
        LATEST_PROGRESS=$(grep -A 5 "PROGRESS REPORT" "$log_file" | tail -7 || echo "")

        echo "  Latest: $LATEST_EPISODE"
        echo "  Status: $LATEST_STATUS"

        if [ -n "$LATEST_PROGRESS" ]; then
            echo ""
            echo "  Recent Progress:"
            echo "$LATEST_PROGRESS" | sed 's/^/    /'
        fi

        echo "└────────────────────────────────────────────────────────────"
        echo ""
    else
        echo "┌─ ${exp_name} ──────────────────────────────────────────"
        echo "  ⚠ Log file not found: $log_file"
        echo "└────────────────────────────────────────────────────────────"
        echo ""
    fi
}

# Show progress for each experiment
show_log_progress "exp30_seed42.log" "Exp#30 (seed=42)"
show_log_progress "exp31_seed123.log" "Exp#31 (seed=123)"
show_log_progress "exp32_seed456.log" "Exp#32 (seed=456)"
show_log_progress "exp25_no_controller.log" "Exp#25 (w/o Controller)"
show_log_progress "exp26_no_semantic.log" "Exp#26 (w/o Semantic)"

# Also check older experiments
show_log_progress "exp21_pure_llm.log" "Exp#21 (Pure LLM)"
show_log_progress "exp24_hierarchical.log" "Exp#24 (Hierarchical LLM)"

echo ""
echo "╔════════════════════════════════════════════════════════════════════════════╗"
echo "║                         RESULT FILES                                       ║"
echo "╚════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Show latest result files
if [ -d "experiments/results" ]; then
    echo "Latest result files:"
    echo ""
    ls -lth experiments/results/*.json 2>/dev/null | head -10 | awk '{
        size=$5
        date=$6 " " $7 " " $8
        file=$9
        print "  " date " | " size " | " file
    }'

    echo ""
    echo "Total result files: $(ls experiments/results/*.json 2>/dev/null | wc -l)"
else
    echo "  ⚠ Results directory not found"
fi

echo ""
echo "╔════════════════════════════════════════════════════════════════════════════╗"
echo "║                         CHECKPOINT FILES                                   ║"
echo "╚════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Show latest checkpoints
CHECKPOINTS=$(ls -1th experiments/results/*checkpoint*.json 2>/dev/null | head -5)
if [ -n "$CHECKPOINTS" ]; then
    echo "Latest checkpoints:"
    echo ""
    echo "$CHECKPOINTS" | while read checkpoint; do
        EPISODE=$(basename "$checkpoint" | grep -oE "checkpoint_[0-9]+" | grep -oE "[0-9]+")
        echo "  $(basename $checkpoint) | Episode: $EPISODE"
    done
else
    echo "  No checkpoint files found"
fi

echo ""
echo "╔════════════════════════════════════════════════════════════════════════════╗"
echo "║                         DISK USAGE                                         ║"
echo "╚════════════════════════════════════════════════════════════════════════════╝"
echo ""

echo "Project directory: $(du -sh /hy-tmp/hierarchical_rl_sb3 2>/dev/null || echo 'N/A')"
echo "Results directory: $(du -sh /hy-tmp/hierarchical_rl_sb3/experiments/results 2>/dev/null || echo 'N/A')"
echo "Log files:         $(du -sch /hy-tmp/hierarchical_rl_sb3/exp*.log 2>/dev/null | tail -1 | awk '{print $1}' || echo 'N/A')"

echo ""
echo "╔════════════════════════════════════════════════════════════════════════════╗"
echo "║                         ESTIMATED COMPLETION                               ║"
echo "╚════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Calculate estimated completion time
calculate_completion() {
    local log_file=$1
    local exp_name=$2

    if [ -f "$log_file" ]; then
        # Get latest episode number
        CURRENT_EP=$(grep -E "Episode [0-9]+/100" "$log_file" | tail -1 | grep -oE "Episode [0-9]+/100" | grep -oE "^[0-9]+" || echo "0")

        if [ "$CURRENT_EP" -gt 0 ]; then
            # Get log file creation time
            LOG_START=$(stat -c %Y "$log_file" 2>/dev/null || stat -f %B "$log_file" 2>/dev/null || echo "0")
            NOW=$(date +%s)
            ELAPSED=$((NOW - LOG_START))

            if [ "$ELAPSED" -gt 0 ]; then
                # Calculate time per episode
                TIME_PER_EP=$((ELAPSED / CURRENT_EP))
                REMAINING_EPS=$((100 - CURRENT_EP))
                REMAINING_TIME=$((TIME_PER_EP * REMAINING_EPS))

                # Convert to human readable
                HOURS=$((REMAINING_TIME / 3600))
                MINUTES=$(((REMAINING_TIME % 3600) / 60))

                COMPLETION_TIME=$(date -d "+${REMAINING_TIME} seconds" "+%Y-%m-%d %H:%M" 2>/dev/null || date -v +${REMAINING_TIME}S "+%Y-%m-%d %H:%M" 2>/dev/null || echo "N/A")

                PROGRESS=$((CURRENT_EP * 100 / 100))

                echo "  ${exp_name}:"
                echo "    Progress: ${CURRENT_EP}/100 episodes (${PROGRESS}%)"
                echo "    Estimated remaining: ${HOURS}h ${MINUTES}m"
                echo "    Estimated completion: ${COMPLETION_TIME}"
                echo ""
            fi
        fi
    fi
}

calculate_completion "exp30_seed42.log" "Exp#30 (seed=42)"
calculate_completion "exp31_seed123.log" "Exp#31 (seed=123)"
calculate_completion "exp32_seed456.log" "Exp#32 (seed=456)"
calculate_completion "exp25_no_controller.log" "Exp#25 (w/o Controller)"
calculate_completion "exp26_no_semantic.log" "Exp#26 (w/o Semantic)"

echo ""
EOF

    echo "================================================================================"
    echo "  QUICK COMMANDS"
    echo "================================================================================"
    echo ""
    echo "View specific log:"
    echo "  ssh -p ${SERVER_PORT} ${SERVER_HOST} 'tail -f ${SERVER_DIR}/exp30_seed42.log'"
    echo ""
    echo "View all logs:"
    echo "  ssh -p ${SERVER_PORT} ${SERVER_HOST} 'tail -f ${SERVER_DIR}/exp*.log'"
    echo ""
    echo "Kill an experiment:"
    echo "  ssh -p ${SERVER_PORT} ${SERVER_HOST} 'kill <PID>'"
    echo ""
    echo "Download results:"
    echo "  scp -P ${SERVER_PORT} ${SERVER_HOST}:${SERVER_DIR}/experiments/results/exp*.json ./experiments/results/"
    echo ""
    echo "================================================================================"
    echo ""
}

# Function for detailed monitoring
detailed_monitor() {
    echo ""
    echo "================================================================================"
    echo "  DETAILED MONITORING"
    echo "================================================================================"
    show_timestamp
    echo ""

    sshpass -p "${SERVER_PASSWORD}" ssh -p ${SERVER_PORT} "${SERVER_HOST}" << 'EOF'
cd /hy-tmp/hierarchical_rl_sb3

echo ""
echo "╔════════════════════════════════════════════════════════════════════════════╗"
echo "║                         DETAILED LOG ANALYSIS                              ║"
echo "╚════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Function to analyze log in detail
analyze_log() {
    local log_file=$1
    local exp_name=$2

    if [ -f "$log_file" ]; then
        echo "┌─ ${exp_name} ──────────────────────────────────────────"
        echo ""

        # Episode count
        TOTAL_EPISODES=$(grep -c "Episode [0-9]" "$log_file" 2>/dev/null || echo "0")
        SUCCESS_COUNT=$(grep -c "✓ SUCCESS" "$log_file" 2>/dev/null || echo "0")
        FAIL_COUNT=$(grep -c "✗ FAIL" "$log_file" 2>/dev/null || echo "0")

        if [ "$TOTAL_EPISODES" -gt 0 ]; then
            SUCCESS_RATE=$((SUCCESS_COUNT * 100 / TOTAL_EPISODES))
        else
            SUCCESS_RATE=0
        fi

        echo "  Episodes completed: $TOTAL_EPISODES"
        echo "  Successes: $SUCCESS_COUNT"
        echo "  Failures: $FAIL_COUNT"
        echo "  Success rate: ${SUCCESS_RATE}%"

        # Latest 5 episodes
        echo ""
        echo "  Latest 5 episodes:"
        grep -E "(Episode [0-9]+/100|✓ SUCCESS|✗ FAIL)" "$log_file" | tail -10 | sed 's/^/    /'

        # Errors/warnings
        ERROR_COUNT=$(grep -i "error\|exception\|traceback" "$log_file" 2>/dev/null | wc -l || echo "0")
        WARNING_COUNT=$(grep -i "warning" "$log_file" 2>/dev/null | wc -l || echo "0")

        echo ""
        echo "  Errors: $ERROR_COUNT"
        echo "  Warnings: $WARNING_COUNT"

        if [ "$ERROR_COUNT" -gt 0 ]; then
            echo ""
            echo "  Recent errors:"
            grep -i "error\|exception" "$log_file" | tail -3 | sed 's/^/    /'
        fi

        echo ""
        echo "└────────────────────────────────────────────────────────────"
        echo ""
    fi
}

analyze_log "exp30_seed42.log" "Exp#30 (seed=42)"
analyze_log "exp31_seed123.log" "Exp#31 (seed=123)"
analyze_log "exp32_seed456.log" "Exp#32 (seed=456)"
analyze_log "exp25_no_controller.log" "Exp#25 (w/o Controller)"
analyze_log "exp26_no_semantic.log" "Exp#26 (w/o Semantic)"

echo ""
EOF

    echo "================================================================================"
    echo ""
}

# Main execution
if [ "$DETAILED_MODE" = true ]; then
    detailed_monitor
elif [ "$WATCH_MODE" = true ]; then
    echo "Starting continuous monitoring (Ctrl+C to stop)..."
    echo "Refreshing every 60 seconds..."
    echo ""

    while true; do
        monitor_experiments
        echo ""
        echo "Refreshing in 60 seconds... (Ctrl+C to stop)"
        sleep 60
    done
else
    # One-time monitoring
    monitor_experiments
fi

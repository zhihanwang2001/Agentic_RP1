#!/bin/bash
# Monitor Experiment Progress

echo "=========================================="
echo "  Experiment 10 Progress Monitor"
echo "=========================================="

# Find latest log file
LATEST_LOG=$(ssh -p 59825 root@i-2.gpushare.com "ls -t /hy-tmp/hierarchical_rl_sb3/logs/exp10_full_run_*.log 2>/dev/null | head -1")

if [ -z "$LATEST_LOG" ]; then
    echo "❌ No log file found"
    exit 1
fi

echo "📄 Log file: $LATEST_LOG"
echo ""

# Count completed episodes
echo "📊 Progress:"
ssh -p 59825 root@i-2.gpushare.com "grep -c 'Episode.*/' $LATEST_LOG 2>/dev/null || echo 0" | while read count; do
    echo "   Completed episodes: $count / 80"
done

# Show latest results
echo ""
echo "🔍 Latest 10 lines:"
ssh -p 59825 root@i-2.gpushare.com "tail -10 $LATEST_LOG"

echo ""
echo "=========================================="
echo "Run this script again to check progress"
echo "=========================================="

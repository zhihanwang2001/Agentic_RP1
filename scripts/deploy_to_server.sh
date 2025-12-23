#!/bin/bash

# Server Deployment Script for Hierarchical RL + LLM Planning Project
# Deploys code to SClab server and sets up environment

set -e  # Exit on error

# Configuration
SERVER_HOST="internal.sclab.cn"
SERVER_USER="lab2020011180"
SERVER_PASS="iFLYAce2025ai"
PROJECT_NAME="rp1_hierarchical_rl_llm_planning"
REMOTE_DIR="/home/lab2020011180/$PROJECT_NAME"

echo "=========================================="
echo "Server Deployment Script"
echo "=========================================="
echo ""
echo "Target server: $SERVER_USER@$SERVER_HOST"
echo "Remote directory: $REMOTE_DIR"
echo ""

# Check if sshpass is installed
if ! command -v sshpass &> /dev/null; then
    echo "ERROR: sshpass is not installed"
    echo "Install it with: brew install sshpass (macOS) or apt-get install sshpass (Linux)"
    exit 1
fi

# Test connection
echo "Step 1: Testing server connection..."
sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no $SERVER_USER@$SERVER_HOST "echo 'Connection successful!'" || {
    echo "ERROR: Cannot connect to server"
    exit 1
}
echo "✓ Server connection successful"
echo ""

# Create remote directory
echo "Step 2: Creating remote directory..."
sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no $SERVER_USER@$SERVER_HOST "mkdir -p $REMOTE_DIR" || {
    echo "ERROR: Cannot create remote directory"
    exit 1
}
echo "✓ Remote directory ready: $REMOTE_DIR"
echo ""

# Package project files
echo "Step 3: Packaging project files..."
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

# Create temporary archive (exclude unnecessary files)
TEMP_ARCHIVE="/tmp/${PROJECT_NAME}_$(date +%Y%m%d_%H%M%S).tar.gz"

tar -czf "$TEMP_ARCHIVE" \
    --exclude='.git' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='.DS_Store' \
    --exclude='*.log' \
    --exclude='wandb' \
    --exclude='outputs' \
    --exclude='checkpoints' \
    --exclude='env/webshop/data/*.bin' \
    --exclude='env/alfred/data/full_dataset' \
    .

ARCHIVE_SIZE=$(du -h "$TEMP_ARCHIVE" | cut -f1)
echo "✓ Project packaged: $TEMP_ARCHIVE ($ARCHIVE_SIZE)"
echo ""

# Upload to server
echo "Step 4: Uploading to server..."
sshpass -p "$SERVER_PASS" scp -o StrictHostKeyChecking=no "$TEMP_ARCHIVE" $SERVER_USER@$SERVER_HOST:/tmp/ || {
    echo "ERROR: Upload failed"
    rm -f "$TEMP_ARCHIVE"
    exit 1
}
echo "✓ Upload complete"
echo ""

# Extract on server
echo "Step 5: Extracting files on server..."
sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no $SERVER_USER@$SERVER_HOST << EOF
cd $REMOTE_DIR
tar -xzf /tmp/$(basename $TEMP_ARCHIVE)
rm -f /tmp/$(basename $TEMP_ARCHIVE)
echo "✓ Extraction complete"
EOF
echo ""

# Clean up local temp file
rm -f "$TEMP_ARCHIVE"

# Check server environment
echo "Step 6: Checking server environment..."
sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no $SERVER_USER@$SERVER_HOST << 'EOF'
echo ""
echo "Python version:"
python3 --version

echo ""
echo "PyTorch:"
python3 -c "import torch; print(f'  Version: {torch.__version__}'); print(f'  CUDA: {torch.cuda.is_available()}'); print(f'  CUDA Version: {torch.version.cuda if torch.cuda.is_available() else \"N/A\"}')" 2>/dev/null || echo "  Not installed or incompatible"

echo ""
echo "GPU:"
nvidia-smi --query-gpu=index,name,memory.total,memory.free,memory.used --format=csv,noheader 2>/dev/null || echo "  No GPU or nvidia-smi not available"

echo ""
echo "Disk space:"
df -h /home | tail -1
EOF
echo ""

# Run setup on server
echo "Step 7: Setting up environment on server..."
sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no $SERVER_USER@$SERVER_HOST << EOF
cd $REMOTE_DIR

echo "Installing Python dependencies..."
pip install -r requirements.txt --quiet || echo "Warning: Some dependencies may have failed to install"

echo ""
echo "Setting up WebShop environment..."
cd env && bash setup_webshop.sh || echo "Warning: WebShop setup had issues"
cd ..

echo ""
echo "Setting up ALFRED environment..."
cd env && bash setup_alfred.sh || echo "Warning: ALFRED setup had issues"
cd ..

echo ""
echo "✓ Environment setup complete"
EOF
echo ""

# Run tests on server
echo "Step 8: Running tests on server..."
sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no $SERVER_USER@$SERVER_HOST << EOF
cd $REMOTE_DIR

echo "Testing WebShop environment..."
python3 scripts/test_webshop_simple.py || echo "WebShop test failed"

echo ""
echo "Testing ALFRED environment..."
python3 scripts/test_alfred.py || echo "ALFRED test failed"

echo ""
echo "Testing LLM API connection..."
python3 scripts/test_llm_api.py || echo "LLM API test failed"

echo ""
echo "✓ Tests complete"
EOF
echo ""

# Print summary
echo "=========================================="
echo "Deployment Summary"
echo "=========================================="
echo ""
echo "✓ Deployment successful!"
echo ""
echo "Remote location: $REMOTE_DIR"
echo ""
echo "Next steps:"
echo "  1. SSH to server: ssh $SERVER_USER@$SERVER_HOST"
echo "  2. Navigate to project: cd $REMOTE_DIR"
echo "  3. Run initial experiments:"
echo "     python3 main.py --config config/config.yaml --env webshop"
echo ""
echo "=========================================="

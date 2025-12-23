#!/bin/bash
# WebShop环境安装脚本 - 增强版本

set -e  # 遇到错误立即退出

echo "============================================"
echo "WebShop Environment Setup"
echo "============================================"

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 错误处理函数
error_exit() {
    echo -e "${RED}ERROR: $1${NC}" >&2
    exit 1
}

success_msg() {
    echo -e "${GREEN}✓ $1${NC}"
}

warning_msg() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

# 检查命令是否存在
check_command() {
    if ! command -v $1 &> /dev/null; then
        error_exit "$1 is not installed. Please install it first."
    fi
}

# 检查必要的命令
echo "Checking required commands..."
check_command git
check_command python
check_command pip
success_msg "All required commands are available"

# 克隆WebShop仓库
if [ ! -d "webshop" ]; then
    echo ""
    echo "Cloning WebShop repository..."
    if git clone https://github.com/princeton-nlp/WebShop.git webshop; then
        success_msg "WebShop repository cloned successfully"
    else
        error_exit "Failed to clone WebShop repository"
    fi
else
    success_msg "WebShop repository already exists"
fi

cd webshop

# 检查是否在虚拟环境中
if [[ -z "${VIRTUAL_ENV}" ]]; then
    warning_msg "Not in a virtual environment. Consider creating one: python -m venv venv"
fi

# 安装WebShop依赖
echo ""
echo "Installing WebShop dependencies..."
if pip install -e . > /dev/null 2>&1; then
    success_msg "WebShop installed successfully"
else
    warning_msg "WebShop installation encountered issues, but continuing..."
fi

# 创建数据目录
mkdir -p data
success_msg "Data directory created"

# 下载商品数据
echo ""
echo "Downloading WebShop datasets..."
if [ ! -f "data/items_shuffle.json" ]; then
    echo "Downloading items data (items_shuffle.json)..."
    if wget -q --show-progress https://github.com/princeton-nlp/WebShop/releases/download/v1.0/items_shuffle.json -O data/items_shuffle.json; then
        success_msg "Items data downloaded"
    else
        # 尝试使用curl
        if curl -L -o data/items_shuffle.json https://github.com/princeton-nlp/WebShop/releases/download/v1.0/items_shuffle.json; then
            success_msg "Items data downloaded (using curl)"
        else
            error_exit "Failed to download items_shuffle.json"
        fi
    fi
else
    success_msg "Items data already exists"
fi

# 验证items文件
if [ -f "data/items_shuffle.json" ]; then
    FILE_SIZE=$(stat -f%z "data/items_shuffle.json" 2>/dev/null || stat -c%s "data/items_shuffle.json" 2>/dev/null)
    if [ "$FILE_SIZE" -lt 1000 ]; then
        error_exit "items_shuffle.json file is too small ($FILE_SIZE bytes). Download may have failed."
    fi
    success_msg "Items data validated (size: $FILE_SIZE bytes)"
fi

# 下载任务数据
if [ ! -f "data/tasks.json" ]; then
    echo "Downloading tasks data (tasks.json)..."
    if wget -q --show-progress https://github.com/princeton-nlp/WebShop/releases/download/v1.0/tasks.json -O data/tasks.json; then
        success_msg "Tasks data downloaded"
    else
        # 尝试使用curl
        if curl -L -o data/tasks.json https://github.com/princeton-nlp/WebShop/releases/download/v1.0/tasks.json; then
            success_msg "Tasks data downloaded (using curl)"
        else
            error_exit "Failed to download tasks.json"
        fi
    fi
else
    success_msg "Tasks data already exists"
fi

# 验证tasks文件
if [ -f "data/tasks.json" ]; then
    FILE_SIZE=$(stat -f%z "data/tasks.json" 2>/dev/null || stat -c%s "data/tasks.json" 2>/dev/null)
    if [ "$FILE_SIZE" -lt 100 ]; then
        error_exit "tasks.json file is too small ($FILE_SIZE bytes). Download may have failed."
    fi
    success_msg "Tasks data validated (size: $FILE_SIZE bytes)"
fi

cd ..

echo ""
echo "============================================"
success_msg "WebShop Environment Setup Complete!"
echo "============================================"
echo ""
echo "Next steps:"
echo "1. Run: python scripts/test_webshop_real.py"
echo "2. Verify that the environment works correctly"
echo ""

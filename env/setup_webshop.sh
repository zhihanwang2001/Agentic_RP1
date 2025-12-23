#!/bin/bash
# WebShop环境安装脚本

echo "正在设置WebShop环境..."

# 克隆WebShop仓库
if [ ! -d "webshop" ]; then
    echo "克隆WebShop仓库..."
    git clone https://github.com/princeton-nlp/WebShop.git webshop
    cd webshop

    # 安装依赖
    echo "安装WebShop依赖..."
    pip install -e .

    cd ..
else
    echo "WebShop仓库已存在"
fi

# 下载数据集
echo "下载WebShop数据集..."
cd webshop

# 下载商品数据
if [ ! -f "data/items_shuffle.json" ]; then
    echo "下载商品数据..."
    mkdir -p data
    wget https://github.com/princeton-nlp/WebShop/releases/download/v1.0/items_shuffle.json -O data/items_shuffle.json
fi

# 下载任务数据
if [ ! -f "data/tasks.json" ]; then
    echo "下载任务数据..."
    wget https://github.com/princeton-nlp/WebShop/releases/download/v1.0/tasks.json -O data/tasks.json
fi

cd ..

echo "WebShop环境设置完成！"

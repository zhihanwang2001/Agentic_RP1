# WebShop环境设置指南

## 安装WebShop

WebShop是一个基于真实电商数据的强化学习环境。

### 方法1: 使用安装脚本（推荐）

```bash
cd env
chmod +x setup_webshop.sh
bash setup_webshop.sh
```

### 方法2: 手动安装

```bash
cd env

# 1. 克隆WebShop仓库
git clone https://github.com/princeton-nlp/WebShop.git webshop
cd webshop

# 2. 安装WebShop
pip install -e .

# 3. 下载数据
# 下载商品数据
mkdir -p data
wget https://github.com/princeton-nlp/WebShop/releases/download/v1.0/items_shuffle.json -O data/items_shuffle.json

# 下载任务数据
wget https://github.com/princeton-nlp/WebShop/releases/download/v1.0/tasks.json -O data/tasks.json
```

## 验证安装

```python
from env.webshop_wrapper import WebShopWrapper

config = {'max_steps': 100}
env = WebShopWrapper(config)

obs, info = env.reset()
print(f"环境初始化成功！")
print(f"任务指令: {info.get('instruction', 'N/A')}")
```

## 环境说明

- **WebShopWrapper**: WebShop环境的包装器，提供统一接口
- 如果WebShop未安装，会自动切换到模拟模式（用于开发测试）

## 数据集说明

WebShop包含：
- **商品数据**: 约1万个真实商品信息
- **任务数据**: 多个购物任务，包含自然语言指令

## 参考资料

- [WebShop GitHub](https://github.com/princeton-nlp/WebShop)
- [WebShop论文](https://arxiv.org/abs/2207.01206)

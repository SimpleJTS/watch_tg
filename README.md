# Solana 地址交易分析工具 🔍

一个用于分析 Solana 地址交易记录、识别交易策略和生成用户画像的 Python 工具。

## ✨ 功能特点

### 1. 交易数据获取
- 从 Solana RPC 获取交易历史
- 支持 Helius API 获取更丰富的解析数据
- 自动分页获取大量交易

### 2. 交易解析与分类
- **SOL 转账**: 普通 SOL 转账交易
- **Token 转账**: SPL Token 转账
- **DEX 交易**: Jupiter, Raydium, Orca, Phoenix 等
- **NFT 交易**: Magic Eden, Tensor 等市场的买卖
- **DeFi 操作**: 质押、流动性等

### 3. 交易策略分析
- 📊 **交易频率分析**: 日均交易量、活跃时段、活跃日期
- 💰 **资金流分析**: SOL 流入/流出、净收益
- 🔄 **DEX 使用统计**: 偏好的 DEX、平均交易规模
- 🖼️ **NFT 交易分析**: 购买/出售统计、盈亏计算
- 📈 **交易模式识别**: 定投、波段、短线、机器人等

### 4. 用户画像生成
- 🏷️ **交易者类型**: 鲸鱼、散户、机器人、NFT收藏家、DeFi玩家等
- ⚠️ **风险等级评估**: 基于交易规模和集中度
- 📝 **行为标签**: Swap高手、定投者、短线玩家等
- 💡 **个性化建议**: 基于分析结果的操作建议

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 基本使用

```bash
# 分析地址（默认获取最近100笔交易）
python analyze.py <solana_address>

# 指定交易数量
python analyze.py <solana_address> --limit 200

# 输出 JSON 格式
python analyze.py <solana_address> --json

# 使用自定义 RPC
python analyze.py <solana_address> --rpc https://your-rpc.com

# 使用 Helius API（推荐，数据更丰富）
python analyze.py <solana_address> --helius YOUR_HELIUS_API_KEY
```

### 示例

```bash
# 分析一个活跃的交易地址
python analyze.py 9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM --limit 50
```

## 📖 Python API 使用

```python
from sol_analyzer import SolanaDataFetcher, TransactionParser, StrategyAnalyzer, AddressProfiler

# 1. 获取数据
address = "YOUR_SOLANA_ADDRESS"
fetcher = SolanaDataFetcher()
transactions = fetcher.get_all_transactions(address, limit=100)

# 2. 解析交易
parser = TransactionParser(address)
parsed_txs = parser.parse_all(transactions)

# 3. 分析策略
analyzer = StrategyAnalyzer(parsed_txs)
metrics = analyzer.analyze()
patterns = analyzer.analyze_trading_patterns()

print(f"总交易数: {metrics.total_transactions}")
print(f"总 Swap 数: {metrics.total_swaps}")
print(f"偏好 DEX: {metrics.favorite_dex}")
print(f"交易模式: {patterns}")

# 4. 生成画像
profiler = AddressProfiler(address, parsed_txs)
profile = profiler.generate_profile()

print(f"交易者类型: {profile.primary_type.value}")
print(f"风险等级: {profile.risk_level.value}")
print(f"标签: {profile.tags}")
print(f"总结: {profile.summary}")
```

## 📊 分析维度说明

### 交易策略指标

| 指标 | 说明 |
|------|------|
| `total_transactions` | 总交易数量 |
| `success_rate` | 交易成功率 |
| `avg_transactions_per_day` | 日均交易数 |
| `total_sol_in` / `total_sol_out` | SOL 流入/流出总量 |
| `net_sol_flow` | 净 SOL 流量 |
| `total_swaps` | DEX Swap 总数 |
| `unique_tokens_traded` | 交易过的代币种类 |
| `favorite_dex` | 最常用的 DEX |

### 交易模式

| 模式 | 描述 |
|------|------|
| `batch_trading` | 短时间内批量交易 |
| `dca_pattern` | 定投模式（定期买入） |
| `swing_trading` | 波段交易 |
| `scalping` | 短线快速交易 |
| `holder` | 长期持有 |
| `bot_like` | 疑似机器人交易 |

### 用户画像类型

| 类型 | 描述 |
|------|------|
| 🐋 鲸鱼 | 大额交易者 |
| 👤 散户 | 普通用户 |
| 🤖 机器人 | 自动化交易 |
| 🖼️ NFT收藏家 | NFT 交易为主 |
| 💎 DeFi玩家 | DeFi 操作活跃 |
| 💰 屯币党 | 长期持有 |
| 📊 交易员 | 活跃交易 |
| 🎯 撸毛党 | 空投猎人 |
| 🆕 新手 | 新用户 |

## 🛠️ 项目结构

```
.
├── analyze.py              # 主程序入口
├── requirements.txt        # 依赖文件
├── README.md              # 说明文档
└── sol_analyzer/          # 核心模块
    ├── __init__.py
    ├── fetcher.py         # 数据获取模块
    ├── parser.py          # 交易解析模块
    ├── analyzer.py        # 策略分析模块
    └── profiler.py        # 画像生成模块
```

## 🔑 API Keys

### Helius API (推荐)
1. 访问 https://helius.xyz/
2. 注册并获取 API Key
3. 使用 `--helius YOUR_KEY` 参数

Helius API 提供：
- 更快的数据获取
- 预解析的交易数据
- Token 元数据
- 更高的请求限制

### 公共 RPC
默认使用 Solana 公共 RPC，但可能有速率限制。推荐使用：
- Helius: https://helius.xyz/
- QuickNode: https://quicknode.com/
- Alchemy: https://alchemy.com/

## ⚠️ 注意事项

1. **速率限制**: 公共 RPC 有请求限制，大量查询建议使用付费 RPC
2. **数据延迟**: 交易数据可能有几秒延迟
3. **链上数据**: 分析基于链上数据，无法获取场外交易
4. **盈亏计算**: 盈亏为估算值，实际可能有差异

## 📄 License

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

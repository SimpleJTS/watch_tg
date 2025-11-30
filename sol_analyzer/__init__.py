"""
Solana 地址交易分析工具

功能：
- 获取地址交易历史
- 解析交易类型（转账、DEX、NFT等）
- 分析交易策略
- 生成用户画像
"""

from .fetcher import SolanaDataFetcher
from .parser import TransactionParser
from .analyzer import StrategyAnalyzer
from .profiler import AddressProfiler

__version__ = "1.0.0"
__all__ = ["SolanaDataFetcher", "TransactionParser", "StrategyAnalyzer", "AddressProfiler"]

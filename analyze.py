#!/usr/bin/env python3
"""
Solana 地址交易分析工具

使用方法:
    python analyze.py <solana_address> [--limit 100] [--rpc <rpc_url>] [--helius <api_key>]

示例:
    python analyze.py 9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM --limit 50
"""

import argparse
import sys
import json
from datetime import datetime

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

from sol_analyzer.fetcher import SolanaDataFetcher
from sol_analyzer.parser import TransactionParser, get_transaction_summary
from sol_analyzer.analyzer import StrategyAnalyzer, generate_strategy_report
from sol_analyzer.profiler import AddressProfiler, generate_profile_report


def print_header(text: str):
    """打印标题"""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60)


def analyze_address(address: str, tx_limit: int = 100, 
                   rpc_url: str = None, helius_key: str = None,
                   output_json: bool = False):
    """
    分析 Solana 地址
    
    Args:
        address: Solana 地址
        tx_limit: 交易数量限制
        rpc_url: RPC URL
        helius_key: Helius API Key
        output_json: 是否输出 JSON 格式
    """
    console = Console() if RICH_AVAILABLE else None
    
    print_header("Solana 地址交易分析工具")
    print(f"\n分析地址: {address}")
    print(f"交易限制: {tx_limit} 笔")
    
    # 1. 获取数据
    print("\n[1/4] 获取交易数据...")
    fetcher = SolanaDataFetcher(rpc_url, helius_key)
    
    try:
        # 获取基本信息
        balance = fetcher.get_balance(address)
        print(f"  当前余额: {balance / 1e9:.4f} SOL")
        
        # 获取代币账户
        token_accounts = fetcher.get_token_accounts(address)
        print(f"  代币账户: {len(token_accounts)} 个")
        
        # 获取交易
        print(f"  正在获取交易记录（最多 {tx_limit} 笔）...")
        
        def progress_callback(current, total=None):
            if total:
                print(f"\r  进度: {current}/{total}", end="", flush=True)
            else:
                print(f"\r  已获取签名: {current}", end="", flush=True)
        
        transactions = fetcher.get_all_transactions(address, tx_limit, progress_callback)
        print(f"\n  获取到 {len(transactions)} 笔交易")
        
    except Exception as e:
        print(f"\n❌ 获取数据失败: {e}")
        sys.exit(1)
    
    if not transactions:
        print("\n⚠️ 没有找到交易记录")
        return
    
    # 2. 解析交易
    print("\n[2/4] 解析交易数据...")
    parser = TransactionParser(address)
    parsed_txs = parser.parse_all(transactions)
    print(f"  成功解析 {len(parsed_txs)} 笔交易")
    
    # 交易摘要
    summary = get_transaction_summary(parsed_txs)
    print(f"  成功交易: {summary['successful']}")
    print(f"  失败交易: {summary['failed']}")
    
    # 3. 策略分析
    print("\n[3/4] 分析交易策略...")
    analyzer = StrategyAnalyzer(parsed_txs)
    strategy_report = generate_strategy_report(analyzer)
    
    # 4. 生成画像
    print("\n[4/4] 生成地址画像...")
    profiler = AddressProfiler(address, parsed_txs)
    profile_report = generate_profile_report(profiler)
    
    # 输出结果
    if output_json:
        output_json_result(address, summary, analyzer, profiler)
    else:
        print(strategy_report)
        print(profile_report)
        
        # 打印交易类型分布
        print_transaction_distribution(summary)
        
        # 打印 DEX 使用情况
        if summary['dex_usage']:
            print_dex_usage(summary['dex_usage'])


def output_json_result(address: str, summary: dict, 
                      analyzer: StrategyAnalyzer, profiler: AddressProfiler):
    """输出 JSON 格式结果"""
    metrics = analyzer.analyze()
    patterns = analyzer.analyze_trading_patterns()
    profile = profiler.generate_profile()
    
    result = {
        "address": address,
        "analyzed_at": datetime.now().isoformat(),
        "summary": {
            "total_transactions": summary["total_transactions"],
            "successful": summary["successful"],
            "failed": summary["failed"],
            "total_fees_sol": summary["total_fees_sol"],
        },
        "metrics": {
            "total_transactions": metrics.total_transactions,
            "success_rate": metrics.success_rate,
            "active_days": metrics.active_days,
            "account_age_days": metrics.account_age_days,
            "avg_transactions_per_day": metrics.avg_transactions_per_day,
            "total_sol_in": metrics.total_sol_in,
            "total_sol_out": metrics.total_sol_out,
            "net_sol_flow": metrics.net_sol_flow,
            "total_swaps": metrics.total_swaps,
            "unique_tokens_traded": metrics.unique_tokens_traded,
            "favorite_dex": metrics.favorite_dex,
            "total_nft_buys": metrics.total_nft_buys,
            "total_nft_sells": metrics.total_nft_sells,
            "nft_pnl_sol": metrics.nft_pnl_sol,
        },
        "patterns": patterns,
        "profile": {
            "trader_types": [t.value for t in profile.trader_types],
            "primary_type": profile.primary_type.value if profile.primary_type else None,
            "risk_level": profile.risk_level.value,
            "activity_level": profile.activity_level.value,
            "tags": profile.tags,
            "preferred_dex": profile.preferred_dex,
            "token_preferences": profile.token_preferences,
            "sophistication_score": profile.sophistication_score,
            "profitability_score": profile.profitability_score,
            "risk_score": profile.risk_score,
            "summary": profile.summary,
            "recommendations": profile.recommendations,
        },
        "transaction_distribution": summary["by_type"],
        "dex_usage": summary["dex_usage"],
    }
    
    print(json.dumps(result, indent=2, ensure_ascii=False))


def print_transaction_distribution(summary: dict):
    """打印交易类型分布"""
    print_header("交易类型分布")
    
    by_type = summary.get("by_type", {})
    total = sum(by_type.values())
    
    if not by_type:
        print("  无交易数据")
        return
    
    # 类型名称映射
    type_names = {
        "swap": "DEX 交易",
        "sol_transfer": "SOL 转账",
        "token_transfer": "Token 转账",
        "nft_buy": "NFT 购买",
        "nft_sell": "NFT 出售",
        "nft_mint": "NFT 铸造",
        "contract_interaction": "合约交互",
        "account_create": "创建账户",
        "account_close": "关闭账户",
        "unknown": "未知类型",
    }
    
    for tx_type, count in sorted(by_type.items(), key=lambda x: x[1], reverse=True):
        name = type_names.get(tx_type, tx_type)
        pct = count / total * 100
        bar = "█" * int(pct / 5)
        print(f"  {name:12} {count:4} ({pct:5.1f}%) {bar}")


def print_dex_usage(dex_usage: dict):
    """打印 DEX 使用情况"""
    print_header("DEX 使用分布")
    
    if not dex_usage:
        print("  无 DEX 交易")
        return
        
    total = sum(dex_usage.values())
    
    for dex, count in sorted(dex_usage.items(), key=lambda x: x[1], reverse=True):
        pct = count / total * 100
        bar = "█" * int(pct / 5)
        print(f"  {dex:15} {count:4} ({pct:5.1f}%) {bar}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Solana 地址交易分析工具 - 分析交易策略和生成用户画像",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s 9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM
  %(prog)s <address> --limit 200
  %(prog)s <address> --json
  %(prog)s <address> --rpc https://your-rpc.com --helius YOUR_API_KEY
        """
    )
    
    parser.add_argument("address", help="要分析的 Solana 地址")
    parser.add_argument("--limit", "-l", type=int, default=100,
                       help="分析的交易数量限制 (默认: 100)")
    parser.add_argument("--rpc", help="自定义 RPC URL")
    parser.add_argument("--helius", help="Helius API Key（获取更丰富的数据）")
    parser.add_argument("--json", "-j", action="store_true",
                       help="输出 JSON 格式")
    
    args = parser.parse_args()
    
    # 验证地址格式（简单验证）
    if len(args.address) < 32 or len(args.address) > 44:
        print(f"❌ 无效的 Solana 地址: {args.address}")
        sys.exit(1)
    
    analyze_address(
        address=args.address,
        tx_limit=args.limit,
        rpc_url=args.rpc,
        helius_key=args.helius,
        output_json=args.json
    )


if __name__ == "__main__":
    main()

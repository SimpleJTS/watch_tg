"""
交易策略分析模块

分析维度：
- 交易频率和时间模式
- 盈亏分析
- Token 偏好
- 风险偏好
- 交易规模分析
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import statistics
from dataclasses import dataclass, field

from .parser import ParsedTransaction, TransactionType


@dataclass
class TradingMetrics:
    """交易指标"""
    # 基础指标
    total_transactions: int = 0
    success_rate: float = 0.0
    active_days: int = 0
    first_transaction: Optional[datetime] = None
    last_transaction: Optional[datetime] = None
    account_age_days: int = 0
    
    # 交易频率
    avg_transactions_per_day: float = 0.0
    avg_transactions_per_week: float = 0.0
    most_active_hours: List[int] = field(default_factory=list)
    most_active_weekdays: List[str] = field(default_factory=list)
    
    # 资金流
    total_sol_in: float = 0.0
    total_sol_out: float = 0.0
    net_sol_flow: float = 0.0
    total_fees_paid: float = 0.0
    
    # DEX 交易
    total_swaps: int = 0
    unique_tokens_traded: int = 0
    favorite_dex: str = ""
    avg_swap_size_sol: float = 0.0
    
    # NFT 交易
    total_nft_buys: int = 0
    total_nft_sells: int = 0
    total_nft_spend_sol: float = 0.0
    total_nft_revenue_sol: float = 0.0
    nft_pnl_sol: float = 0.0
    favorite_marketplace: str = ""


@dataclass 
class TokenTradingRecord:
    """单个 Token 的交易记录"""
    mint: str
    symbol: str
    total_bought: float = 0.0
    total_sold: float = 0.0
    buy_count: int = 0
    sell_count: int = 0
    avg_buy_price_sol: float = 0.0
    avg_sell_price_sol: float = 0.0
    realized_pnl_sol: float = 0.0
    current_holding: float = 0.0
    first_trade: Optional[datetime] = None
    last_trade: Optional[datetime] = None
    holding_duration_hours: float = 0.0


class StrategyAnalyzer:
    """交易策略分析器"""
    
    WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    
    def __init__(self, parsed_transactions: List[ParsedTransaction]):
        """
        初始化分析器
        
        Args:
            parsed_transactions: 解析后的交易列表（按时间排序）
        """
        self.transactions = sorted(
            parsed_transactions, 
            key=lambda x: x.block_time or 0
        )
        
    def analyze(self) -> TradingMetrics:
        """
        执行完整分析
        
        Returns:
            交易指标
        """
        metrics = TradingMetrics()
        
        if not self.transactions:
            return metrics
            
        # 基础统计
        metrics.total_transactions = len(self.transactions)
        metrics.success_rate = sum(1 for tx in self.transactions if tx.success) / len(self.transactions)
        
        # 时间范围
        valid_timestamps = [tx.timestamp for tx in self.transactions if tx.timestamp]
        if valid_timestamps:
            metrics.first_transaction = min(valid_timestamps)
            metrics.last_transaction = max(valid_timestamps)
            metrics.account_age_days = (metrics.last_transaction - metrics.first_transaction).days + 1
            
            # 活跃天数
            active_dates = set(ts.date() for ts in valid_timestamps)
            metrics.active_days = len(active_dates)
            
            # 平均交易频率
            if metrics.account_age_days > 0:
                metrics.avg_transactions_per_day = len(self.transactions) / metrics.account_age_days
                metrics.avg_transactions_per_week = metrics.avg_transactions_per_day * 7
        
        # 时间模式分析
        metrics.most_active_hours = self._analyze_active_hours()
        metrics.most_active_weekdays = self._analyze_active_weekdays()
        
        # 资金流分析
        sol_in, sol_out, fees = self._analyze_sol_flow()
        metrics.total_sol_in = sol_in
        metrics.total_sol_out = sol_out
        metrics.net_sol_flow = sol_in - sol_out
        metrics.total_fees_paid = fees
        
        # DEX 分析
        swap_stats = self._analyze_swaps()
        metrics.total_swaps = swap_stats["total_swaps"]
        metrics.unique_tokens_traded = swap_stats["unique_tokens"]
        metrics.favorite_dex = swap_stats["favorite_dex"]
        metrics.avg_swap_size_sol = swap_stats["avg_swap_size"]
        
        # NFT 分析
        nft_stats = self._analyze_nft_trading()
        metrics.total_nft_buys = nft_stats["buys"]
        metrics.total_nft_sells = nft_stats["sells"]
        metrics.total_nft_spend_sol = nft_stats["spend"]
        metrics.total_nft_revenue_sol = nft_stats["revenue"]
        metrics.nft_pnl_sol = nft_stats["pnl"]
        metrics.favorite_marketplace = nft_stats["favorite_marketplace"]
        
        return metrics
    
    def _analyze_active_hours(self) -> List[int]:
        """分析最活跃的小时"""
        hour_counts = defaultdict(int)
        
        for tx in self.transactions:
            if tx.timestamp:
                hour_counts[tx.timestamp.hour] += 1
                
        if not hour_counts:
            return []
            
        # 找出最活跃的3个小时
        sorted_hours = sorted(hour_counts.items(), key=lambda x: x[1], reverse=True)
        return [h for h, _ in sorted_hours[:3]]
    
    def _analyze_active_weekdays(self) -> List[str]:
        """分析最活跃的星期"""
        weekday_counts = defaultdict(int)
        
        for tx in self.transactions:
            if tx.timestamp:
                weekday_counts[tx.timestamp.weekday()] += 1
                
        if not weekday_counts:
            return []
            
        sorted_weekdays = sorted(weekday_counts.items(), key=lambda x: x[1], reverse=True)
        return [self.WEEKDAYS[w] for w, _ in sorted_weekdays[:3]]
    
    def _analyze_sol_flow(self) -> Tuple[float, float, float]:
        """分析 SOL 流入流出"""
        total_in = 0.0
        total_out = 0.0
        total_fees = 0.0
        
        for tx in self.transactions:
            if tx.sol_change > 0:
                total_in += tx.sol_change
            else:
                total_out += abs(tx.sol_change)
                
            total_fees += tx.fee / 1e9
            
        return total_in, total_out, total_fees
    
    def _analyze_swaps(self) -> Dict:
        """分析 DEX 交易"""
        swap_txs = [tx for tx in self.transactions if tx.tx_type == TransactionType.SWAP]
        
        dex_counts = defaultdict(int)
        tokens = set()
        swap_sizes = []
        
        for tx in swap_txs:
            if tx.dex_name:
                dex_counts[tx.dex_name] += 1
                
            if tx.swap_in_token:
                tokens.add(tx.swap_in_token)
            if tx.swap_out_token:
                tokens.add(tx.swap_out_token)
                
            # 估算 swap 大小
            if tx.swap_in_token == "SOL":
                swap_sizes.append(tx.swap_in_amount)
            elif tx.swap_out_token == "SOL":
                swap_sizes.append(tx.swap_out_amount)
            elif abs(tx.sol_change) > 0.001:
                swap_sizes.append(abs(tx.sol_change))
                
        favorite_dex = ""
        if dex_counts:
            favorite_dex = max(dex_counts.items(), key=lambda x: x[1])[0]
            
        avg_size = statistics.mean(swap_sizes) if swap_sizes else 0
        
        return {
            "total_swaps": len(swap_txs),
            "unique_tokens": len(tokens),
            "favorite_dex": favorite_dex,
            "avg_swap_size": avg_size,
            "dex_distribution": dict(dex_counts)
        }
    
    def _analyze_nft_trading(self) -> Dict:
        """分析 NFT 交易"""
        buys = [tx for tx in self.transactions if tx.tx_type == TransactionType.NFT_BUY]
        sells = [tx for tx in self.transactions if tx.tx_type == TransactionType.NFT_SELL]
        
        marketplace_counts = defaultdict(int)
        total_spend = 0.0
        total_revenue = 0.0
        
        for tx in buys:
            total_spend += tx.nft_price
            if tx.marketplace:
                marketplace_counts[tx.marketplace] += 1
                
        for tx in sells:
            total_revenue += tx.nft_price
            if tx.marketplace:
                marketplace_counts[tx.marketplace] += 1
                
        favorite = ""
        if marketplace_counts:
            favorite = max(marketplace_counts.items(), key=lambda x: x[1])[0]
            
        return {
            "buys": len(buys),
            "sells": len(sells),
            "spend": total_spend,
            "revenue": total_revenue,
            "pnl": total_revenue - total_spend,
            "favorite_marketplace": favorite
        }
    
    def analyze_token_performance(self) -> List[TokenTradingRecord]:
        """
        分析各 Token 的交易表现
        
        Returns:
            Token 交易记录列表
        """
        token_records: Dict[str, TokenTradingRecord] = {}
        
        for tx in self.transactions:
            if tx.tx_type != TransactionType.SWAP:
                continue
                
            for tc in tx.token_changes:
                mint = tc["mint"]
                symbol = tc["symbol"]
                change = tc["change"]
                
                if mint not in token_records:
                    token_records[mint] = TokenTradingRecord(mint=mint, symbol=symbol)
                    
                record = token_records[mint]
                
                if change > 0:  # 买入
                    record.total_bought += change
                    record.buy_count += 1
                    record.first_trade = record.first_trade or tx.timestamp
                else:  # 卖出
                    record.total_sold += abs(change)
                    record.sell_count += 1
                    
                record.last_trade = tx.timestamp
                record.current_holding = record.total_bought - record.total_sold
                
        # 计算持仓时长
        for record in token_records.values():
            if record.first_trade and record.last_trade:
                duration = record.last_trade - record.first_trade
                record.holding_duration_hours = duration.total_seconds() / 3600
                
        return list(token_records.values())
    
    def analyze_trading_patterns(self) -> Dict:
        """
        分析交易模式
        
        Returns:
            交易模式特征
        """
        patterns = {
            "batch_trading": False,  # 批量交易
            "dca_pattern": False,    # 定投模式
            "swing_trading": False,  # 波段交易
            "scalping": False,       # 短线炒作
            "holder": False,         # 长期持有
            "active_trader": False,  # 活跃交易者
            "bot_like": False,       # 机器人特征
        }
        
        if len(self.transactions) < 5:
            return patterns
            
        # 分析交易间隔
        intervals = []
        for i in range(1, len(self.transactions)):
            if self.transactions[i].timestamp and self.transactions[i-1].timestamp:
                interval = (self.transactions[i].timestamp - self.transactions[i-1].timestamp).total_seconds()
                intervals.append(interval)
                
        if intervals:
            avg_interval = statistics.mean(intervals)
            min_interval = min(intervals)
            
            # 机器人特征：非常短的间隔且规律
            if min_interval < 5 and len([i for i in intervals if i < 10]) > len(intervals) * 0.3:
                patterns["bot_like"] = True
                
            # 短线炒作：平均间隔小于1小时
            if avg_interval < 3600:
                patterns["scalping"] = True
                
            # 波段交易：平均间隔1小时到1天
            if 3600 <= avg_interval <= 86400:
                patterns["swing_trading"] = True
                
            # 长期持有：平均间隔超过1天
            if avg_interval > 86400:
                patterns["holder"] = True
        
        # 批量交易：短时间内多笔交易
        if intervals:
            batch_count = len([i for i in intervals if i < 60])
            if batch_count > len(intervals) * 0.2:
                patterns["batch_trading"] = True
                
        # 活跃交易者：每天超过5笔交易
        metrics = self.analyze()
        if metrics.avg_transactions_per_day > 5:
            patterns["active_trader"] = True
            
        # DCA 模式检测（需要更复杂的分析）
        patterns["dca_pattern"] = self._detect_dca_pattern()
        
        return patterns
    
    def _detect_dca_pattern(self) -> bool:
        """检测定投模式"""
        swap_txs = [tx for tx in self.transactions 
                    if tx.tx_type == TransactionType.SWAP and tx.timestamp]
        
        if len(swap_txs) < 5:
            return False
            
        # 按天分组
        daily_swaps = defaultdict(list)
        for tx in swap_txs:
            date = tx.timestamp.date()
            daily_swaps[date].append(tx)
            
        # 检查是否有规律的买入模式
        dates = sorted(daily_swaps.keys())
        if len(dates) < 5:
            return False
            
        # 检查间隔是否规律（如每天、每周等）
        intervals = []
        for i in range(1, len(dates)):
            intervals.append((dates[i] - dates[i-1]).days)
            
        if not intervals:
            return False
            
        # 如果间隔的标准差较小，可能是定投
        try:
            std = statistics.stdev(intervals)
            mean = statistics.mean(intervals)
            cv = std / mean if mean > 0 else float('inf')
            return cv < 0.5  # 变异系数小于0.5认为是规律的
        except:
            return False
    
    def get_risk_metrics(self) -> Dict:
        """
        计算风险指标
        
        Returns:
            风险指标
        """
        metrics = {
            "transaction_diversity": 0.0,  # 交易多样性
            "concentration_risk": 0.0,      # 集中度风险
            "avg_position_size": 0.0,       # 平均仓位大小
            "max_single_trade": 0.0,        # 最大单笔交易
            "win_rate": 0.0,                # 胜率（估算）
        }
        
        if not self.transactions:
            return metrics
            
        # 交易多样性（基于交易类型分布）
        type_counts = defaultdict(int)
        for tx in self.transactions:
            type_counts[tx.tx_type.value] += 1
        total = sum(type_counts.values())
        if total > 0:
            probs = [c/total for c in type_counts.values()]
            # 计算熵
            entropy = -sum(p * (p and statistics.log(p) or 0) for p in probs if p > 0)
            max_entropy = statistics.log(len(type_counts)) if len(type_counts) > 1 else 1
            metrics["transaction_diversity"] = entropy / max_entropy if max_entropy > 0 else 0
            
        # Token 集中度
        token_amounts = defaultdict(float)
        for tx in self.transactions:
            for tc in tx.token_changes:
                token_amounts[tc["symbol"]] += abs(tc["change"])
        total_amount = sum(token_amounts.values())
        if total_amount > 0:
            max_token = max(token_amounts.values())
            metrics["concentration_risk"] = max_token / total_amount
            
        # 仓位大小
        swap_sizes = []
        for tx in self.transactions:
            if tx.tx_type == TransactionType.SWAP:
                size = abs(tx.sol_change) if abs(tx.sol_change) > 0.001 else tx.swap_in_amount
                if size > 0:
                    swap_sizes.append(size)
                    
        if swap_sizes:
            metrics["avg_position_size"] = statistics.mean(swap_sizes)
            metrics["max_single_trade"] = max(swap_sizes)
            
        return metrics


def generate_strategy_report(analyzer: StrategyAnalyzer) -> str:
    """
    生成策略分析报告
    
    Args:
        analyzer: 策略分析器
        
    Returns:
        报告文本
    """
    metrics = analyzer.analyze()
    patterns = analyzer.analyze_trading_patterns()
    risk = analyzer.get_risk_metrics()
    
    report = []
    report.append("=" * 60)
    report.append("交易策略分析报告")
    report.append("=" * 60)
    
    report.append("\n【基础统计】")
    report.append(f"  总交易数: {metrics.total_transactions}")
    report.append(f"  成功率: {metrics.success_rate:.1%}")
    report.append(f"  账户活跃天数: {metrics.active_days} 天")
    report.append(f"  日均交易: {metrics.avg_transactions_per_day:.2f} 笔")
    
    report.append("\n【时间模式】")
    report.append(f"  最活跃时段: {', '.join(f'{h}:00' for h in metrics.most_active_hours)}")
    report.append(f"  最活跃日期: {', '.join(metrics.most_active_weekdays)}")
    
    report.append("\n【资金流向】")
    report.append(f"  SOL 流入: {metrics.total_sol_in:.4f} SOL")
    report.append(f"  SOL 流出: {metrics.total_sol_out:.4f} SOL")
    report.append(f"  净流入: {metrics.net_sol_flow:.4f} SOL")
    report.append(f"  累计手续费: {metrics.total_fees_paid:.4f} SOL")
    
    report.append("\n【DEX 交易】")
    report.append(f"  Swap 总数: {metrics.total_swaps}")
    report.append(f"  交易过的 Token 数: {metrics.unique_tokens_traded}")
    report.append(f"  偏好 DEX: {metrics.favorite_dex or 'N/A'}")
    report.append(f"  平均 Swap 规模: {metrics.avg_swap_size_sol:.4f} SOL")
    
    report.append("\n【NFT 交易】")
    report.append(f"  购买次数: {metrics.total_nft_buys}")
    report.append(f"  出售次数: {metrics.total_nft_sells}")
    report.append(f"  NFT 盈亏: {metrics.nft_pnl_sol:+.4f} SOL")
    report.append(f"  偏好市场: {metrics.favorite_marketplace or 'N/A'}")
    
    report.append("\n【交易模式】")
    active_patterns = [k for k, v in patterns.items() if v]
    pattern_names = {
        "batch_trading": "批量交易",
        "dca_pattern": "定投模式",
        "swing_trading": "波段交易",
        "scalping": "短线交易",
        "holder": "长期持有",
        "active_trader": "活跃交易者",
        "bot_like": "疑似机器人"
    }
    report.append(f"  识别模式: {', '.join(pattern_names.get(p, p) for p in active_patterns) or '无明显模式'}")
    
    report.append("\n【风险指标】")
    report.append(f"  交易多样性: {risk['transaction_diversity']:.2f}")
    report.append(f"  集中度风险: {risk['concentration_risk']:.2%}")
    report.append(f"  最大单笔: {risk['max_single_trade']:.4f} SOL")
    
    report.append("\n" + "=" * 60)
    
    return "\n".join(report)

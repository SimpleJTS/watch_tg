"""
用户画像生成模块

根据交易行为生成用户画像，包括：
- 交易者类型标签
- 风险偏好
- 投资风格
- 活跃度评级
"""

from typing import Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum

from .parser import ParsedTransaction, TransactionType
from .analyzer import StrategyAnalyzer, TradingMetrics


class TraderType(Enum):
    """交易者类型"""
    WHALE = "鲸鱼"              # 大户
    RETAIL = "散户"             # 普通用户
    BOT = "机器人"              # 自动化交易
    NFT_COLLECTOR = "NFT收藏家" # NFT 玩家
    DEFI_DEGEN = "DeFi玩家"    # DeFi 参与者
    HOLDER = "屯币党"           # 长期持有者
    TRADER = "交易员"           # 活跃交易者
    AIRDROP_HUNTER = "撸毛党"   # 空投猎人
    NEWBIE = "新手"             # 新用户


class RiskLevel(Enum):
    """风险等级"""
    VERY_LOW = "极低"
    LOW = "低"
    MEDIUM = "中等"
    HIGH = "高"
    VERY_HIGH = "极高"


class ActivityLevel(Enum):
    """活跃度等级"""
    DORMANT = "休眠"      # 几乎不活动
    OCCASIONAL = "偶尔"   # 偶尔交易
    REGULAR = "常规"      # 规律交易
    ACTIVE = "活跃"       # 频繁交易
    HYPERACTIVE = "超活跃" # 非常频繁


@dataclass
class AddressProfile:
    """地址画像"""
    address: str
    
    # 基本信息
    trader_types: List[TraderType] = field(default_factory=list)
    primary_type: Optional[TraderType] = None
    
    # 评级
    risk_level: RiskLevel = RiskLevel.MEDIUM
    activity_level: ActivityLevel = ActivityLevel.OCCASIONAL
    
    # 标签
    tags: List[str] = field(default_factory=list)
    
    # 偏好
    preferred_dex: str = ""
    preferred_chains: List[str] = field(default_factory=list)
    token_preferences: List[str] = field(default_factory=list)
    
    # 行为特征
    behaviors: Dict = field(default_factory=dict)
    
    # 评分（0-100）
    sophistication_score: int = 0  # 老练度
    profitability_score: int = 0   # 盈利能力
    risk_score: int = 0            # 风险评分
    
    # 总结
    summary: str = ""
    recommendations: List[str] = field(default_factory=list)


class AddressProfiler:
    """地址画像生成器"""
    
    def __init__(self, address: str, parsed_transactions: List[ParsedTransaction]):
        """
        初始化画像生成器
        
        Args:
            address: Solana 地址
            parsed_transactions: 解析后的交易列表
        """
        self.address = address
        self.transactions = parsed_transactions
        self.analyzer = StrategyAnalyzer(parsed_transactions)
        
    def generate_profile(self) -> AddressProfile:
        """
        生成完整的地址画像
        
        Returns:
            地址画像
        """
        profile = AddressProfile(address=self.address)
        
        # 获取分析数据
        metrics = self.analyzer.analyze()
        patterns = self.analyzer.analyze_trading_patterns()
        risk_metrics = self.analyzer.get_risk_metrics()
        
        # 判断交易者类型
        profile.trader_types = self._determine_trader_types(metrics, patterns)
        profile.primary_type = profile.trader_types[0] if profile.trader_types else TraderType.RETAIL
        
        # 评估风险等级
        profile.risk_level = self._assess_risk_level(metrics, risk_metrics)
        
        # 评估活跃度
        profile.activity_level = self._assess_activity_level(metrics)
        
        # 生成标签
        profile.tags = self._generate_tags(metrics, patterns)
        
        # 偏好
        profile.preferred_dex = metrics.favorite_dex
        profile.token_preferences = self._get_token_preferences()
        
        # 行为特征
        profile.behaviors = patterns
        
        # 评分
        profile.sophistication_score = self._calculate_sophistication_score(metrics, patterns)
        profile.profitability_score = self._estimate_profitability_score(metrics)
        profile.risk_score = self._calculate_risk_score(risk_metrics)
        
        # 生成总结
        profile.summary = self._generate_summary(profile, metrics)
        profile.recommendations = self._generate_recommendations(profile, metrics)
        
        return profile
    
    def _determine_trader_types(self, metrics: TradingMetrics, patterns: Dict) -> List[TraderType]:
        """判断交易者类型"""
        types = []
        
        # 判断是否是鲸鱼（大户）
        if metrics.avg_swap_size_sol > 100 or metrics.total_sol_in > 1000:
            types.append(TraderType.WHALE)
            
        # 判断是否是机器人
        if patterns.get("bot_like"):
            types.append(TraderType.BOT)
            
        # 判断是否是 NFT 收藏家
        nft_txs = metrics.total_nft_buys + metrics.total_nft_sells
        if nft_txs > metrics.total_swaps and nft_txs > 5:
            types.append(TraderType.NFT_COLLECTOR)
            
        # 判断是否是 DeFi 玩家
        if metrics.total_swaps > 20:
            types.append(TraderType.DEFI_DEGEN)
            
        # 判断是否是屯币党
        if patterns.get("holder") and not patterns.get("scalping"):
            types.append(TraderType.HOLDER)
            
        # 判断是否是活跃交易员
        if patterns.get("active_trader") or patterns.get("scalping"):
            types.append(TraderType.TRADER)
            
        # 判断是否是撸毛党（多个小额交互）
        if metrics.total_transactions > 50 and metrics.avg_swap_size_sol < 0.1:
            types.append(TraderType.AIRDROP_HUNTER)
            
        # 判断是否是新手
        if metrics.total_transactions < 10 and metrics.account_age_days < 30:
            types.append(TraderType.NEWBIE)
            
        # 如果没有特殊类型，默认是散户
        if not types:
            types.append(TraderType.RETAIL)
            
        return types
    
    def _assess_risk_level(self, metrics: TradingMetrics, risk_metrics: Dict) -> RiskLevel:
        """评估风险等级"""
        risk_score = 0
        
        # 交易规模风险
        if metrics.avg_swap_size_sol > 50:
            risk_score += 30
        elif metrics.avg_swap_size_sol > 10:
            risk_score += 20
        elif metrics.avg_swap_size_sol > 1:
            risk_score += 10
            
        # 集中度风险
        concentration = risk_metrics.get("concentration_risk", 0)
        if concentration > 0.8:
            risk_score += 30
        elif concentration > 0.5:
            risk_score += 20
        elif concentration > 0.3:
            risk_score += 10
            
        # 交易频率风险
        if metrics.avg_transactions_per_day > 20:
            risk_score += 20
        elif metrics.avg_transactions_per_day > 10:
            risk_score += 10
            
        # 根据分数判断等级
        if risk_score >= 60:
            return RiskLevel.VERY_HIGH
        elif risk_score >= 45:
            return RiskLevel.HIGH
        elif risk_score >= 30:
            return RiskLevel.MEDIUM
        elif risk_score >= 15:
            return RiskLevel.LOW
        else:
            return RiskLevel.VERY_LOW
    
    def _assess_activity_level(self, metrics: TradingMetrics) -> ActivityLevel:
        """评估活跃度"""
        daily_avg = metrics.avg_transactions_per_day
        
        if daily_avg >= 20:
            return ActivityLevel.HYPERACTIVE
        elif daily_avg >= 5:
            return ActivityLevel.ACTIVE
        elif daily_avg >= 1:
            return ActivityLevel.REGULAR
        elif daily_avg >= 0.1:
            return ActivityLevel.OCCASIONAL
        else:
            return ActivityLevel.DORMANT
    
    def _generate_tags(self, metrics: TradingMetrics, patterns: Dict) -> List[str]:
        """生成标签"""
        tags = []
        
        # 基于交易类型
        if metrics.total_swaps > 50:
            tags.append("Swap高手")
        elif metrics.total_swaps > 10:
            tags.append("Swap用户")
            
        if metrics.total_nft_buys > 10:
            tags.append("NFT买家")
        if metrics.total_nft_sells > 5:
            tags.append("NFT卖家")
            
        # 基于模式
        if patterns.get("dca_pattern"):
            tags.append("定投者")
        if patterns.get("scalping"):
            tags.append("短线玩家")
        if patterns.get("swing_trading"):
            tags.append("波段操作")
        if patterns.get("batch_trading"):
            tags.append("批量操作")
            
        # 基于 DEX 偏好
        if metrics.favorite_dex:
            tags.append(f"{metrics.favorite_dex}用户")
            
        # 基于资金量
        if metrics.total_sol_in > 1000:
            tags.append("大额交易")
        elif metrics.total_sol_in > 100:
            tags.append("中等资金")
        else:
            tags.append("小额用户")
            
        # 基于时间
        if 6 in metrics.most_active_hours or 7 in metrics.most_active_hours:
            tags.append("早起交易")
        if 23 in metrics.most_active_hours or 0 in metrics.most_active_hours:
            tags.append("夜间交易")
            
        # 基于成功率
        if metrics.success_rate > 0.99:
            tags.append("高成功率")
        elif metrics.success_rate < 0.9:
            tags.append("需要注意失败交易")
            
        return tags
    
    def _get_token_preferences(self) -> List[str]:
        """获取 Token 偏好"""
        token_counts = {}
        
        for tx in self.transactions:
            for tc in tx.token_changes:
                symbol = tc["symbol"]
                token_counts[symbol] = token_counts.get(symbol, 0) + 1
                
        # 排序并返回前5
        sorted_tokens = sorted(token_counts.items(), key=lambda x: x[1], reverse=True)
        return [t for t, _ in sorted_tokens[:5]]
    
    def _calculate_sophistication_score(self, metrics: TradingMetrics, patterns: Dict) -> int:
        """计算老练度评分"""
        score = 0
        
        # 交易数量
        if metrics.total_transactions > 100:
            score += 20
        elif metrics.total_transactions > 50:
            score += 15
        elif metrics.total_transactions > 20:
            score += 10
            
        # 使用多个 DEX
        if metrics.unique_tokens_traded > 20:
            score += 15
        elif metrics.unique_tokens_traded > 10:
            score += 10
            
        # 复杂交易模式
        if patterns.get("batch_trading"):
            score += 10
        if patterns.get("dca_pattern"):
            score += 10
            
        # 账户年龄
        if metrics.account_age_days > 365:
            score += 15
        elif metrics.account_age_days > 180:
            score += 10
        elif metrics.account_age_days > 30:
            score += 5
            
        # 高成功率
        if metrics.success_rate > 0.98:
            score += 10
            
        # NFT 交易
        if metrics.total_nft_buys + metrics.total_nft_sells > 10:
            score += 10
            
        return min(score, 100)
    
    def _estimate_profitability_score(self, metrics: TradingMetrics) -> int:
        """估算盈利能力评分（基于可用数据）"""
        score = 50  # 基准分
        
        # 净 SOL 流入
        if metrics.net_sol_flow > 100:
            score += 30
        elif metrics.net_sol_flow > 10:
            score += 20
        elif metrics.net_sol_flow > 0:
            score += 10
        elif metrics.net_sol_flow < -10:
            score -= 20
        elif metrics.net_sol_flow < 0:
            score -= 10
            
        # NFT 盈亏
        if metrics.nft_pnl_sol > 10:
            score += 15
        elif metrics.nft_pnl_sol > 0:
            score += 5
        elif metrics.nft_pnl_sol < -10:
            score -= 15
            
        # 手续费控制
        fee_ratio = metrics.total_fees_paid / (metrics.total_sol_out + 0.01)
        if fee_ratio < 0.01:
            score += 5
        elif fee_ratio > 0.1:
            score -= 10
            
        return max(0, min(score, 100))
    
    def _calculate_risk_score(self, risk_metrics: Dict) -> int:
        """计算风险评分"""
        score = 0
        
        # 集中度
        concentration = risk_metrics.get("concentration_risk", 0)
        score += int(concentration * 40)
        
        # 最大单笔交易
        max_trade = risk_metrics.get("max_single_trade", 0)
        if max_trade > 100:
            score += 30
        elif max_trade > 10:
            score += 20
        elif max_trade > 1:
            score += 10
            
        # 交易多样性（低多样性 = 高风险）
        diversity = risk_metrics.get("transaction_diversity", 0.5)
        score += int((1 - diversity) * 30)
        
        return min(score, 100)
    
    def _generate_summary(self, profile: AddressProfile, metrics: TradingMetrics) -> str:
        """生成文字总结"""
        type_str = profile.primary_type.value if profile.primary_type else "用户"
        
        summary_parts = [f"该地址是一个{type_str}类型账户"]
        
        # 活跃度描述
        activity_desc = {
            ActivityLevel.DORMANT: "账户几乎不活跃",
            ActivityLevel.OCCASIONAL: "偶尔进行交易",
            ActivityLevel.REGULAR: "保持规律的交易频率",
            ActivityLevel.ACTIVE: "交易活跃度较高",
            ActivityLevel.HYPERACTIVE: "交易极其活跃",
        }
        summary_parts.append(activity_desc.get(profile.activity_level, ""))
        
        # 主要活动
        if metrics.total_swaps > metrics.total_nft_buys:
            summary_parts.append(f"主要进行代币交易，共执行 {metrics.total_swaps} 次 Swap")
            if profile.preferred_dex:
                summary_parts.append(f"偏好使用 {profile.preferred_dex}")
        elif metrics.total_nft_buys > 0:
            summary_parts.append(f"主要参与 NFT 交易，购买 {metrics.total_nft_buys} 次")
            
        # 风险描述
        risk_desc = {
            RiskLevel.VERY_LOW: "风险偏好极低，操作保守",
            RiskLevel.LOW: "风险偏好较低",
            RiskLevel.MEDIUM: "风险偏好适中",
            RiskLevel.HIGH: "风险偏好较高",
            RiskLevel.VERY_HIGH: "风险偏好极高，需要注意",
        }
        summary_parts.append(risk_desc.get(profile.risk_level, ""))
        
        # 资金情况
        if metrics.net_sol_flow > 0:
            summary_parts.append(f"净流入 {metrics.net_sol_flow:.2f} SOL")
        else:
            summary_parts.append(f"净流出 {abs(metrics.net_sol_flow):.2f} SOL")
            
        return "。".join(filter(None, summary_parts)) + "。"
    
    def _generate_recommendations(self, profile: AddressProfile, metrics: TradingMetrics) -> List[str]:
        """生成建议"""
        recommendations = []
        
        # 基于风险等级
        if profile.risk_level in (RiskLevel.HIGH, RiskLevel.VERY_HIGH):
            recommendations.append("建议降低单笔交易规模，分散投资风险")
            
        # 基于活跃度
        if profile.activity_level == ActivityLevel.HYPERACTIVE:
            recommendations.append("交易过于频繁，注意控制交易成本和精力消耗")
            
        # 基于成功率
        if metrics.success_rate < 0.95:
            recommendations.append("部分交易失败，建议检查滑点设置和网络状况")
            
        # 基于集中度
        if profile.risk_score > 70:
            recommendations.append("资产过于集中，建议适当分散持仓")
            
        # 基于交易类型
        if TraderType.NEWBIE in profile.trader_types:
            recommendations.append("作为新用户，建议先小额尝试，熟悉市场后再增加投入")
            
        if TraderType.AIRDROP_HUNTER in profile.trader_types:
            recommendations.append("注意空投交互的安全性，避免授权恶意合约")
            
        # 基于 Token 偏好
        if len(profile.token_preferences) > 10:
            recommendations.append("交易的 Token 种类较多，建议专注于几个熟悉的项目")
            
        return recommendations


def generate_profile_report(profiler: AddressProfiler) -> str:
    """
    生成画像报告
    
    Args:
        profiler: 画像生成器
        
    Returns:
        报告文本
    """
    profile = profiler.generate_profile()
    
    report = []
    report.append("=" * 60)
    report.append("地址画像分析报告")
    report.append("=" * 60)
    
    report.append(f"\n地址: {profile.address}")
    
    report.append("\n【交易者类型】")
    types = [t.value for t in profile.trader_types]
    report.append(f"  类型: {', '.join(types)}")
    report.append(f"  主要类型: {profile.primary_type.value if profile.primary_type else 'N/A'}")
    
    report.append("\n【评级】")
    report.append(f"  风险等级: {profile.risk_level.value}")
    report.append(f"  活跃度: {profile.activity_level.value}")
    
    report.append("\n【评分】")
    report.append(f"  老练度: {profile.sophistication_score}/100")
    report.append(f"  盈利能力: {profile.profitability_score}/100")
    report.append(f"  风险评分: {profile.risk_score}/100")
    
    report.append("\n【标签】")
    report.append(f"  {', '.join(profile.tags)}")
    
    report.append("\n【偏好】")
    report.append(f"  常用 DEX: {profile.preferred_dex or 'N/A'}")
    report.append(f"  常交易 Token: {', '.join(profile.token_preferences[:5]) or 'N/A'}")
    
    report.append("\n【画像总结】")
    report.append(f"  {profile.summary}")
    
    if profile.recommendations:
        report.append("\n【建议】")
        for i, rec in enumerate(profile.recommendations, 1):
            report.append(f"  {i}. {rec}")
            
    report.append("\n" + "=" * 60)
    
    return "\n".join(report)

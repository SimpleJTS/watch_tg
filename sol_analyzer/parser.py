"""
交易解析和分类模块

解析交易类型：
- SOL 转账
- Token 转账
- DEX 交易（Swap）
- NFT 交易
- DeFi 操作（质押、借贷等）
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum


class TransactionType(Enum):
    """交易类型枚举"""
    UNKNOWN = "unknown"
    SOL_TRANSFER = "sol_transfer"
    TOKEN_TRANSFER = "token_transfer"
    SWAP = "swap"
    NFT_BUY = "nft_buy"
    NFT_SELL = "nft_sell"
    NFT_MINT = "nft_mint"
    STAKE = "stake"
    UNSTAKE = "unstake"
    LIQUIDITY_ADD = "liquidity_add"
    LIQUIDITY_REMOVE = "liquidity_remove"
    AIRDROP = "airdrop"
    CONTRACT_INTERACTION = "contract_interaction"
    ACCOUNT_CREATE = "account_create"
    ACCOUNT_CLOSE = "account_close"


@dataclass
class ParsedTransaction:
    """解析后的交易数据"""
    signature: str
    block_time: Optional[int]
    timestamp: Optional[datetime]
    tx_type: TransactionType
    success: bool
    fee: int  # lamports
    
    # 交易方向（相对于分析地址）
    direction: str = ""  # "in", "out", "self"
    
    # SOL 变化
    sol_change: float = 0.0
    
    # Token 变化
    token_changes: List[Dict] = field(default_factory=list)
    
    # 交互的程序
    programs: List[str] = field(default_factory=list)
    
    # DEX 相关
    dex_name: str = ""
    swap_in_token: str = ""
    swap_in_amount: float = 0.0
    swap_out_token: str = ""
    swap_out_amount: float = 0.0
    
    # NFT 相关
    nft_mint: str = ""
    nft_price: float = 0.0
    marketplace: str = ""
    
    # 原始数据
    raw_data: Dict = field(default_factory=dict)


class TransactionParser:
    """交易解析器"""
    
    # DEX 程序地址映射
    DEX_PROGRAMS = {
        "JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4": "Jupiter",
        "JUP4Fb2cqiRUcaTHdrPC8h2gNsA2ETXiPDD33WcGuJB": "Jupiter V4",
        "9W959DqEETiGZocYWCQPaJ6sBmUzgfxXfqGeTEdp3aQP": "Orca",
        "whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc": "Orca Whirlpool",
        "675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8": "Raydium AMM",
        "CAMMCzo5YL8w4VFF8KVHrK22GGUsp5VTaW7grrKgrWqK": "Raydium CLMM",
        "srmqPvymJeFKQ4zGQed1GFppgkRHL9kaELCbyksJtPX": "Serum",
        "EewxydAPCCVuNEyrVN68PuSYdQ7wKn27V9Gjeoi8dy3S": "Lifinity",
        "SSwpkEEcbUqx4vtoEByFjSkhKdCT862DNVb52nZg1UZ": "Saber",
        "Dooar9JkhdZ7J3LHN3A7YCuoGRUggXhQaG4kijfLGU2j": "Stepn DEX",
        "PhoeNiXZ8ByJGLkxNfZRnkUfjvmuYqLR89jjFHGqdXY": "Phoenix",
        "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P": "Pump.fun",
    }
    
    # NFT 市场程序
    NFT_PROGRAMS = {
        "M2mx93ekt1fmXSVkTrUL9xVFHkmME8HTUi5Cyc5aF7K": "Magic Eden V2",
        "hausS13jsjafwWwGqZTUQRmWyvyxn9EQpqMwV1PBBmk": "Magic Eden",
        "TSWAPaqyCSx2KABk68Shruf4rp7CxcNi8hAsbdwmHbN": "Tensor",
        "CJsLwbP1iu5DuUikHEJnLfANgKy6stB2uFgvBBHoyxwz": "Solanart",
        "HYPERfwdTjyJ2SCaKHmpF2MtrXqWxrsotYDsTrshHWq8": "Hyperspace",
    }
    
    # 常见 Token
    KNOWN_TOKENS = {
        "So11111111111111111111111111111111111111112": ("SOL", "Wrapped SOL", 9),
        "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": ("USDC", "USD Coin", 6),
        "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": ("USDT", "Tether USD", 6),
        "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263": ("BONK", "Bonk", 5),
        "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN": ("JUP", "Jupiter", 6),
        "mSoLzYCxHdYgdzU16g5QSh3i5K3z3KZK7ytfqcJm7So": ("mSOL", "Marinade SOL", 9),
        "7vfCXTUXx5WJV5JADk17DUJ4ksgau7utNKj4b963voxs": ("ETH", "Wrapped ETH", 8),
        "rndrizKT3MK1iimdxRdWabcF7Zg7AR5T4nud4EkHBof": ("RENDER", "Render", 8),
    }
    
    def __init__(self, target_address: str):
        """
        初始化解析器
        
        Args:
            target_address: 分析的目标地址
        """
        self.target_address = target_address
        
    def parse_transaction(self, tx: Dict) -> ParsedTransaction:
        """
        解析单笔交易
        
        Args:
            tx: 原始交易数据
            
        Returns:
            解析后的交易
        """
        signature = tx.get("_signature", "")
        block_time = tx.get("_blockTime")
        timestamp = datetime.fromtimestamp(block_time) if block_time else None
        success = tx.get("_err") is None
        
        # 获取交易费
        meta = tx.get("meta", {})
        fee = meta.get("fee", 0)
        
        # 获取涉及的程序
        programs = self._extract_programs(tx)
        
        # 计算 SOL 变化
        sol_change = self._calculate_sol_change(tx)
        
        # 计算 Token 变化
        token_changes = self._calculate_token_changes(tx)
        
        # 判断交易类型
        tx_type, extra_info = self._determine_transaction_type(tx, programs, sol_change, token_changes)
        
        parsed = ParsedTransaction(
            signature=signature,
            block_time=block_time,
            timestamp=timestamp,
            tx_type=tx_type,
            success=success,
            fee=fee,
            sol_change=sol_change,
            token_changes=token_changes,
            programs=programs,
            raw_data=tx
        )
        
        # 添加额外信息
        parsed.direction = self._determine_direction(sol_change, token_changes)
        
        if tx_type == TransactionType.SWAP:
            parsed.dex_name = extra_info.get("dex_name", "")
            parsed.swap_in_token = extra_info.get("swap_in_token", "")
            parsed.swap_in_amount = extra_info.get("swap_in_amount", 0)
            parsed.swap_out_token = extra_info.get("swap_out_token", "")
            parsed.swap_out_amount = extra_info.get("swap_out_amount", 0)
            
        elif tx_type in (TransactionType.NFT_BUY, TransactionType.NFT_SELL):
            parsed.nft_mint = extra_info.get("nft_mint", "")
            parsed.nft_price = extra_info.get("nft_price", 0)
            parsed.marketplace = extra_info.get("marketplace", "")
            
        return parsed
    
    def parse_all(self, transactions: List[Dict]) -> List[ParsedTransaction]:
        """
        解析所有交易
        
        Args:
            transactions: 原始交易列表
            
        Returns:
            解析后的交易列表
        """
        return [self.parse_transaction(tx) for tx in transactions]
    
    def _extract_programs(self, tx: Dict) -> List[str]:
        """提取交易涉及的程序"""
        programs = []
        
        message = tx.get("transaction", {}).get("message", {})
        
        # 获取账户列表
        account_keys = message.get("accountKeys", [])
        if isinstance(account_keys, list) and account_keys:
            if isinstance(account_keys[0], dict):
                account_keys = [acc.get("pubkey", "") for acc in account_keys]
        
        # 从指令中提取程序
        instructions = message.get("instructions", [])
        for ix in instructions:
            program_id = ix.get("programId", "")
            if program_id and program_id not in programs:
                programs.append(program_id)
                
        # 内部指令
        meta = tx.get("meta", {})
        inner_instructions = meta.get("innerInstructions", [])
        for inner in inner_instructions:
            for ix in inner.get("instructions", []):
                program_id = ix.get("programId", "")
                if program_id and program_id not in programs:
                    programs.append(program_id)
                    
        return programs
    
    def _calculate_sol_change(self, tx: Dict) -> float:
        """计算目标地址的 SOL 变化量"""
        meta = tx.get("meta", {})
        message = tx.get("transaction", {}).get("message", {})
        
        pre_balances = meta.get("preBalances", [])
        post_balances = meta.get("postBalances", [])
        
        # 获取账户列表
        account_keys = message.get("accountKeys", [])
        if isinstance(account_keys, list) and account_keys:
            if isinstance(account_keys[0], dict):
                account_keys = [acc.get("pubkey", "") for acc in account_keys]
        
        # 找到目标地址的索引
        try:
            idx = account_keys.index(self.target_address)
            if idx < len(pre_balances) and idx < len(post_balances):
                change = (post_balances[idx] - pre_balances[idx]) / 1e9
                return change
        except (ValueError, IndexError):
            pass
            
        return 0.0
    
    def _calculate_token_changes(self, tx: Dict) -> List[Dict]:
        """计算目标地址的 Token 变化"""
        changes = []
        meta = tx.get("meta", {})
        
        pre_token_balances = meta.get("preTokenBalances", [])
        post_token_balances = meta.get("postTokenBalances", [])
        
        # 建立 pre balances 索引
        pre_map = {}
        for bal in pre_token_balances:
            owner = bal.get("owner", "")
            mint = bal.get("mint", "")
            if owner == self.target_address:
                amount = float(bal.get("uiTokenAmount", {}).get("uiAmount", 0) or 0)
                pre_map[mint] = amount
        
        # 计算变化
        for bal in post_token_balances:
            owner = bal.get("owner", "")
            mint = bal.get("mint", "")
            
            if owner == self.target_address:
                post_amount = float(bal.get("uiTokenAmount", {}).get("uiAmount", 0) or 0)
                pre_amount = pre_map.get(mint, 0)
                
                change = post_amount - pre_amount
                if change != 0:
                    token_info = self.KNOWN_TOKENS.get(mint, (mint[:8], "Unknown", 9))
                    changes.append({
                        "mint": mint,
                        "symbol": token_info[0],
                        "name": token_info[1],
                        "decimals": token_info[2],
                        "change": change,
                        "pre_amount": pre_amount,
                        "post_amount": post_amount
                    })
        
        # 检查 pre 中有但 post 中没有的（完全转出）
        post_mints = {bal.get("mint") for bal in post_token_balances if bal.get("owner") == self.target_address}
        for mint, pre_amount in pre_map.items():
            if mint not in post_mints and pre_amount > 0:
                token_info = self.KNOWN_TOKENS.get(mint, (mint[:8], "Unknown", 9))
                changes.append({
                    "mint": mint,
                    "symbol": token_info[0],
                    "name": token_info[1],
                    "decimals": token_info[2],
                    "change": -pre_amount,
                    "pre_amount": pre_amount,
                    "post_amount": 0
                })
                
        return changes
    
    def _determine_transaction_type(self, tx: Dict, programs: List[str], 
                                   sol_change: float, token_changes: List[Dict]) -> Tuple[TransactionType, Dict]:
        """判断交易类型"""
        extra_info = {}
        
        # 检查是否是 DEX 交易
        for program in programs:
            if program in self.DEX_PROGRAMS:
                dex_name = self.DEX_PROGRAMS[program]
                extra_info["dex_name"] = dex_name
                
                # 分析 swap 详情
                if len(token_changes) >= 1:
                    # 找出买入和卖出的 token
                    for tc in token_changes:
                        if tc["change"] < 0:
                            extra_info["swap_in_token"] = tc["symbol"]
                            extra_info["swap_in_amount"] = abs(tc["change"])
                        elif tc["change"] > 0:
                            extra_info["swap_out_token"] = tc["symbol"]
                            extra_info["swap_out_amount"] = tc["change"]
                    
                    # SOL 作为输入
                    if sol_change < -0.001:
                        extra_info["swap_in_token"] = "SOL"
                        extra_info["swap_in_amount"] = abs(sol_change)
                    elif sol_change > 0.001:
                        extra_info["swap_out_token"] = "SOL"
                        extra_info["swap_out_amount"] = sol_change
                        
                return TransactionType.SWAP, extra_info
        
        # 检查是否是 NFT 交易
        for program in programs:
            if program in self.NFT_PROGRAMS:
                marketplace = self.NFT_PROGRAMS[program]
                extra_info["marketplace"] = marketplace
                
                # 判断买入还是卖出
                if sol_change < -0.01:
                    extra_info["nft_price"] = abs(sol_change)
                    return TransactionType.NFT_BUY, extra_info
                elif sol_change > 0.01:
                    extra_info["nft_price"] = sol_change
                    return TransactionType.NFT_SELL, extra_info
                    
        # 普通 Token 转账
        if token_changes and abs(sol_change) < 0.01:
            return TransactionType.TOKEN_TRANSFER, extra_info
            
        # SOL 转账
        if abs(sol_change) > 0.001:
            return TransactionType.SOL_TRANSFER, extra_info
            
        # 检查是否是账户操作
        message = tx.get("transaction", {}).get("message", {})
        instructions = message.get("instructions", [])
        
        for ix in instructions:
            ix_type = ix.get("parsed", {}).get("type", "")
            if ix_type == "create":
                return TransactionType.ACCOUNT_CREATE, extra_info
            elif ix_type in ("closeAccount", "close"):
                return TransactionType.ACCOUNT_CLOSE, extra_info
                
        return TransactionType.CONTRACT_INTERACTION, extra_info
    
    def _determine_direction(self, sol_change: float, token_changes: List[Dict]) -> str:
        """判断交易方向"""
        # 计算总体流入流出
        total_out = 0
        total_in = 0
        
        if sol_change < 0:
            total_out += abs(sol_change)
        else:
            total_in += sol_change
            
        for tc in token_changes:
            if tc["change"] < 0:
                total_out += 1  # 简化：有流出
            else:
                total_in += 1
                
        if total_out > 0 and total_in > 0:
            return "swap"
        elif total_out > total_in:
            return "out"
        elif total_in > total_out:
            return "in"
        else:
            return "self"


def get_transaction_summary(parsed_txs: List[ParsedTransaction]) -> Dict:
    """
    获取交易摘要统计
    
    Args:
        parsed_txs: 解析后的交易列表
        
    Returns:
        统计摘要
    """
    summary = {
        "total_transactions": len(parsed_txs),
        "successful": sum(1 for tx in parsed_txs if tx.success),
        "failed": sum(1 for tx in parsed_txs if not tx.success),
        "total_fees_sol": sum(tx.fee for tx in parsed_txs) / 1e9,
        "by_type": {},
        "by_direction": {"in": 0, "out": 0, "swap": 0, "self": 0},
        "dex_usage": {},
        "nft_marketplaces": {},
    }
    
    for tx in parsed_txs:
        # 按类型统计
        tx_type = tx.tx_type.value
        summary["by_type"][tx_type] = summary["by_type"].get(tx_type, 0) + 1
        
        # 按方向统计
        if tx.direction in summary["by_direction"]:
            summary["by_direction"][tx.direction] += 1
            
        # DEX 使用统计
        if tx.dex_name:
            summary["dex_usage"][tx.dex_name] = summary["dex_usage"].get(tx.dex_name, 0) + 1
            
        # NFT 市场统计
        if tx.marketplace:
            summary["nft_marketplaces"][tx.marketplace] = summary["nft_marketplaces"].get(tx.marketplace, 0) + 1
            
    return summary

"""
Solana 交易数据获取模块

支持多种数据源：
- Solana 官方 RPC
- Helius API
- Solscan API
"""

import requests
import time
from typing import Dict, List, Optional, Any
from datetime import datetime
import json


class SolanaDataFetcher:
    """Solana 交易数据获取器"""
    
    # 常用公共 RPC 节点
    PUBLIC_RPCS = [
        "https://api.mainnet-beta.solana.com",
        "https://solana-api.projectserum.com",
        "https://rpc.ankr.com/solana",
    ]
    
    # 已知的 DEX 程序地址
    DEX_PROGRAMS = {
        "JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4": "Jupiter",
        "9W959DqEETiGZocYWCQPaJ6sBmUzgfxXfqGeTEdp3aQP": "Orca",
        "whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc": "Orca Whirlpool",
        "675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8": "Raydium AMM",
        "CAMMCzo5YL8w4VFF8KVHrK22GGUsp5VTaW7grrKgrWqK": "Raydium CLMM",
        "srmqPvymJeFKQ4zGQed1GFppgkRHL9kaELCbyksJtPX": "Serum",
        "EewxydAPCCVuNEyrVN68PuSYdQ7wKn27V9Gjeoi8dy3S": "Lifinity",
        "SSwpkEEcbUqx4vtoEByFjSkhKdCT862DNVb52nZg1UZ": "Saber",
        "Dooar9JkhdZ7J3LHN3A7YCuoGRUggXhQaG4kijfLGU2j": "Stepn DEX",
        "PhoeNiXZ8ByJGLkxNfZRnkUfjvmuYqLR89jjFHGqdXY": "Phoenix",
    }
    
    # NFT 市场程序
    NFT_PROGRAMS = {
        "M2mx93ekt1fmXSVkTrUL9xVFHkmME8HTUi5Cyc5aF7K": "Magic Eden V2",
        "hausS13jsjafwWwGqZTUQRmWyvyxn9EQpqMwV1PBBmk": "Magic Eden Auction House",
        "TSWAPaqyCSx2KABk68Shruf4rp7CxcNi8hAsbdwmHbN": "Tensor",
        "CJsLwbP1iu5DuUikHEJnLfANgKy6stB2uFgvBBHoyxwz": "Solanart",
        "HYPERfwdTjyJ2SCaKHmpF2MtrXqWxrsotYDsTrshHWq8": "Hyperspace",
    }
    
    # Token 程序
    TOKEN_PROGRAMS = {
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA": "Token Program",
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb": "Token-2022",
        "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL": "Associated Token",
    }

    def __init__(self, rpc_url: str = None, helius_api_key: str = None):
        """
        初始化数据获取器
        
        Args:
            rpc_url: Solana RPC URL，默认使用公共节点
            helius_api_key: Helius API Key（可选，提供更丰富的数据）
        """
        self.rpc_url = rpc_url or self.PUBLIC_RPCS[0]
        self.helius_api_key = helius_api_key
        self.helius_url = f"https://api.helius.xyz/v0" if helius_api_key else None
        
    def _rpc_request(self, method: str, params: List) -> Dict:
        """发送 RPC 请求"""
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params
        }
        
        response = requests.post(
            self.rpc_url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        response.raise_for_status()
        result = response.json()
        
        if "error" in result:
            raise Exception(f"RPC Error: {result['error']}")
            
        return result.get("result", {})
    
    def get_signatures(self, address: str, limit: int = 1000, before: str = None) -> List[Dict]:
        """
        获取地址的交易签名列表
        
        Args:
            address: Solana 地址
            limit: 返回数量限制
            before: 在此签名之前的交易
            
        Returns:
            签名列表
        """
        params = [address, {"limit": min(limit, 1000)}]
        if before:
            params[1]["before"] = before
            
        return self._rpc_request("getSignaturesForAddress", params)
    
    def get_transaction(self, signature: str) -> Optional[Dict]:
        """
        获取单笔交易详情
        
        Args:
            signature: 交易签名
            
        Returns:
            交易详情
        """
        params = [
            signature,
            {
                "encoding": "jsonParsed",
                "maxSupportedTransactionVersion": 0
            }
        ]
        
        try:
            return self._rpc_request("getTransaction", params)
        except Exception as e:
            print(f"获取交易失败 {signature}: {e}")
            return None
    
    def get_all_transactions(self, address: str, limit: int = 500, 
                            progress_callback=None) -> List[Dict]:
        """
        获取地址的所有交易（带分页）
        
        Args:
            address: Solana 地址
            limit: 最大交易数量
            progress_callback: 进度回调函数
            
        Returns:
            交易列表
        """
        all_signatures = []
        before = None
        
        while len(all_signatures) < limit:
            batch_limit = min(1000, limit - len(all_signatures))
            signatures = self.get_signatures(address, batch_limit, before)
            
            if not signatures:
                break
                
            all_signatures.extend(signatures)
            
            if progress_callback:
                progress_callback(len(all_signatures))
                
            if len(signatures) < batch_limit:
                break
                
            before = signatures[-1]["signature"]
            time.sleep(0.1)  # 避免请求过快
        
        # 获取交易详情
        transactions = []
        for i, sig_info in enumerate(all_signatures[:limit]):
            tx = self.get_transaction(sig_info["signature"])
            if tx:
                tx["_signature"] = sig_info["signature"]
                tx["_blockTime"] = sig_info.get("blockTime")
                tx["_err"] = sig_info.get("err")
                transactions.append(tx)
            
            if progress_callback and (i + 1) % 10 == 0:
                progress_callback(i + 1, total=len(all_signatures))
            
            time.sleep(0.05)  # 避免请求过快
            
        return transactions
    
    def get_token_accounts(self, address: str) -> List[Dict]:
        """
        获取地址的所有代币账户
        
        Args:
            address: Solana 地址
            
        Returns:
            代币账户列表
        """
        params = [
            address,
            {"programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"},
            {"encoding": "jsonParsed"}
        ]
        
        result = self._rpc_request("getTokenAccountsByOwner", params)
        return result.get("value", [])
    
    def get_balance(self, address: str) -> int:
        """
        获取 SOL 余额
        
        Args:
            address: Solana 地址
            
        Returns:
            余额（lamports）
        """
        result = self._rpc_request("getBalance", [address])
        return result.get("value", 0)
    
    def get_account_info(self, address: str) -> Optional[Dict]:
        """
        获取账户信息
        
        Args:
            address: Solana 地址
            
        Returns:
            账户信息
        """
        params = [address, {"encoding": "jsonParsed"}]
        result = self._rpc_request("getAccountInfo", params)
        return result.get("value")
    
    # === Helius API 方法（提供更丰富的解析数据）===
    
    def get_parsed_transactions_helius(self, address: str, limit: int = 100) -> List[Dict]:
        """
        使用 Helius API 获取已解析的交易
        
        Args:
            address: Solana 地址
            limit: 返回数量
            
        Returns:
            解析后的交易列表
        """
        if not self.helius_api_key:
            raise ValueError("需要 Helius API Key")
            
        url = f"{self.helius_url}/addresses/{address}/transactions"
        params = {
            "api-key": self.helius_api_key,
            "limit": limit
        }
        
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        return response.json()
    
    def get_token_metadata(self, mint_address: str) -> Optional[Dict]:
        """
        获取代币元数据
        
        Args:
            mint_address: 代币 Mint 地址
            
        Returns:
            代币元数据
        """
        if not self.helius_api_key:
            return None
            
        url = f"https://api.helius.xyz/v0/token-metadata"
        params = {"api-key": self.helius_api_key}
        payload = {"mintAccounts": [mint_address]}
        
        try:
            response = requests.post(url, params=params, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()
            return data[0] if data else None
        except:
            return None


# 便捷函数
def fetch_address_data(address: str, rpc_url: str = None, 
                       helius_key: str = None, tx_limit: int = 100) -> Dict:
    """
    获取地址的完整数据
    
    Args:
        address: Solana 地址
        rpc_url: RPC URL
        helius_key: Helius API Key
        tx_limit: 交易数量限制
        
    Returns:
        包含余额、代币、交易的完整数据
    """
    fetcher = SolanaDataFetcher(rpc_url, helius_key)
    
    data = {
        "address": address,
        "balance_lamports": fetcher.get_balance(address),
        "balance_sol": fetcher.get_balance(address) / 1e9,
        "token_accounts": fetcher.get_token_accounts(address),
        "transactions": fetcher.get_all_transactions(address, tx_limit),
        "fetched_at": datetime.now().isoformat()
    }
    
    return data

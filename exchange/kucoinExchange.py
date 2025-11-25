from exchange.IExchange import BaseExchange,IExchange
from model.quote import Quote
from tool.session.ISession import ISession
from tool.logger import Logger
import time
class KucoinExchange(BaseExchange):
    def __init__(self,session:ISession,logger:Logger):
        self.timeout = 1
        self.second_limit = 10
        super().__init__(session=session,logger=logger,timeout=self.timeout,second_limit=self.second_limit)
    
    async def get_spot_symbols(self) -> list[str]:
        
        return None
    
    async def get_perp_symbols(self) -> list[str]:
        return None
    
    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://api.kucoin.com/api/v1/market/allTickers"
        data = await self.session.get(url)
        results = []
        for item in data.get("data", {}).get("ticker", []):
            symbol = item.get("symbol", "UNKNOWN")
            if not self.is_valid_symbol(symbol):
                continue
            base_coin, quote_coin,multipliers = self._split_symbol(symbol)
            if not base_coin:
                continue
            usd = self.is_coin_base(quote_coin)
            last_price = float(item.get("last", 0) or 0) / multipliers
            bid_price = float(item.get("buy", 0) or 0) / multipliers
            bid_size = float(item.get("bestBidSize", 0) or 0) * multipliers
            ask_price = float(item.get("sell", 0) or 0) / multipliers
            ask_size = float(item.get("bestAskSize", 0) or 0) * multipliers
            quote = Quote(
                timestamp=timestamp,
                exchange='kucoin',
                product=1,
                symbol=f"{base_coin}_{quote_coin}",
                last_price=last_price,
                bid_price=bid_price,
                bid_size=bid_size,
                ask_price=ask_price,
                ask_size=ask_size,
                base_coin=base_coin,
                quote_coin=quote_coin,
                multipliers=multipliers,
                usd=usd
            )
            results.append(quote.to_list())
        return results
    
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://api-futures.kucoin.com/api/v1/allTickers"
        data = await self.session.get(url)
        results = []
        for item in data.get("data", []):
            symbol = item.get("symbol", "UNKNOWN")
            if not self.is_valid_symbol(symbol):
                print(symbol)
                continue
            base_coin, quote_coin,multipliers = self._split_symbol(symbol)
            if not base_coin:
                continue
            usd = self.is_coin_base(quote_coin)
            last_price = float(item.get("price", 0) or 0) / multipliers
            bid_price = float(item.get("bestBidPrice", 0) or 0) / multipliers
            bid_size = float(item.get("bestBidSize", 0) or 0) * multipliers
            ask_price = float(item.get("bestAskPrice", 0) or 0) / multipliers
            ask_size = float(item.get("bestAskSize", 0) or 0) * multipliers
            quote = Quote(
                timestamp=timestamp,
                exchange='kucoin',
                product=2,
                symbol=f"{base_coin}_{quote_coin}",
                last_price=last_price,
                bid_price=bid_price,
                bid_size=bid_size,
                ask_price=ask_price,
                ask_size=ask_size,
                base_coin=base_coin,
                quote_coin=quote_coin,
                multipliers=multipliers,
                usd=usd
            )
            results.append(quote.to_list())
        return results

    # 覆盖父类方法 - 处理 KuCoin 特殊的符号格式
    def is_valid_symbol(self, symbol: str) -> bool:
        """
        KuCoin 合约交易对格式：
        - USDT结算的以USDTM结尾
        - USDC结算的以USDCM结尾
        - 现货交易对用'-'分隔，如BTC-USDT
        """
        # 合约交易对
        if symbol.endswith('USDTM') or symbol.endswith('USDCM'):
            return True
        # 现货交易对
        if '-' in symbol:
            parts = symbol.split('-')
            if len(parts) == 2:
                quote_coin = parts[1]
                return quote_coin in self.quote_coins
        return False

    def _split_symbol(self, symbol: str) -> tuple[str | None, str | None,float | None]:
        multipliers = 1.0
        
        # 处理合约交易对 (USDTM/USDCM结尾)
        if symbol.endswith('USDTM'):
            base_coin = symbol[:-5]  # 去掉 'USDTM' (5个字符)
            quote_coin = 'USDT'
            return base_coin, quote_coin, multipliers
        elif symbol.endswith('USDCM'):
            base_coin = symbol[:-5]  # 去掉 'USDCM' (5个字符)
            quote_coin = 'USDC'
            return base_coin, quote_coin, multipliers
        
        # 处理现货交易对 (用'-'分隔)
        if '-' in symbol:
            parts = symbol.split('-')
            if len(parts) == 2:
                base_coin, quote_coin = parts
                return base_coin, quote_coin, multipliers
        
        return None, None, multipliers

from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
import time
import asyncio
from model.quote import Quote
from tool.logger import Logger

class BinanceExchange(BaseExchange):
    def __init__(self,session:ISession,logger:Logger):
        self.timeout = 1
        self.second_limit = 10
        super().__init__(session=session,logger=logger,timeout=self.timeout,second_limit=self.second_limit)
        

    async def get_spot_symbols(self) -> list[str]:
        return None
    
    async def get_perp_symbols(self) -> list[str]:
        return None

    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://api.binance.com/api/v3/ticker/24hr"
        data = await self.session.get(url)

        results = []
        for item in data:
            if item.get("symbol", "UNKNOWN").endswith('USDT') != True:
                continue

            symbol = item.get("symbol", "UNKNOWN")
            base_coin, quote_coin = self._split_symbol(symbol)
            if not base_coin:
                continue

            quote = Quote(
                timestamp=timestamp,
                exchange='binance',
                product=1,
                symbol=item.get("symbol", "UNKNOWN"),
                last_price=float(item.get("lastPrice", 0) or 0),
                bid_price=float(item.get("bidPrice", 0) or 0),
                bid_size=float(item.get("bidQty", 0) or 0),
                ask_price=float(item.get("askPrice", 0) or 0),
                ask_size=float(item.get("askQty", 0) or 0),
                base_coin=base_coin,
                quote_coin=quote_coin
            )
            results.append(quote.to_list())
        return results

    
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://fapi.binance.com/fapi/v1/ticker/bookTicker"
        # 根据symbol创建并发请求
        data = await self.session.get(url)
  
        results = []
        for item in data:
            if item.get("symbol", "UNKNOWN").endswith('USDT') != True:
                continue

            symbol = item.get("symbol", "UNKNOWN")
            base_coin, quote_coin = self._split_symbol(symbol)
            if not base_coin:
                continue

            quote = Quote(
                timestamp=timestamp,
                exchange='binance',
                product=2,
                symbol=item.get("symbol", "UNKNOWN"),
                last_price=float(item.get("lastPrice", 0) or 0),
                bid_price=float(item.get("bidPrice", 0) or 0),
                bid_size=float(item.get("bidQty", 0) or 0),
                ask_price=float(item.get("askPrice", 0) or 0),
                ask_size=float(item.get("askQty", 0) or 0),
                base_coin=base_coin,
                quote_coin=quote_coin
            )
            results.append(quote.to_list())
        return results
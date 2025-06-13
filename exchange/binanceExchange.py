from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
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
            symbol = item.get("symbol", "UNKNOWN")
            if not self.is_valid_symbol(symbol):
                continue

            base_coin, quote_coin,multipliers = self._split_symbol(symbol)
            if not base_coin:
                continue

            usd = self.is_coin_base(quote_coin)
            last_price=float(item.get("lastPrice", 0) or 0.1) / multipliers,
            bid_price=float(item.get("bidPrice", 0) or 0) / multipliers,
            bid_size=float(item.get("bidQty", 0) or 0) * multipliers,
            ask_price=float(item.get("askPrice", 0) or 0) / multipliers,
            ask_size=float(item.get("askQty", 0) or 0) * multipliers,

            quote = Quote(
                timestamp=timestamp,
                exchange='binance',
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
        url = "https://fapi.binance.com/fapi/v1/ticker/bookTicker"
        # 根据symbol创建并发请求
        data = await self.session.get(url)
  
        results = []
        for item in data:
            symbol = item.get("symbol", "UNKNOWN")
            if not self.is_valid_symbol(symbol):
                continue

            base_coin, quote_coin,multipliers = self._split_symbol(symbol)
            if not base_coin:
                continue

            usd = self.is_coin_base(quote_coin)
            
            last_price=float(item.get("lastPrice", 0) or 0.1) / multipliers,
            bid_price=float(item.get("bidPrice", 0) or 0) / multipliers,
            bid_size=float(item.get("bidQty", 0) or 0) * multipliers,
            ask_price=float(item.get("askPrice", 0) or 0) / multipliers,
            ask_size=float(item.get("askQty", 0) or 0) * multipliers,

            quote = Quote(
                timestamp=timestamp,
                exchange='binance',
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
from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
from model.quote import Quote
from tool.logger import Logger

class BybitExchange(BaseExchange):
    def __init__(self,session:ISession,logger:Logger):
        self.timeout = 1
        self.second_limit = 10
        super().__init__(session=session,logger=logger,timeout=self.timeout,second_limit=self.second_limit)

    async def get_spot_symbols(self) -> list[str]:
        return None
    
    async def get_perp_symbols(self) -> list[str]:
        return None

    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        return await self.bybit(timestamp,category='spot')
    
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        return await self.bybit(timestamp,category='linear')

    async def bybit(self, timestamp:float, category='spot'):
        url = "https://api.bybit.com/v5/market/tickers"
        params = {"category": category}
        re_data = await self.session.get(url, params=params)
        results = []

        if category == 'spot':
            product = 1
        elif category == 'linear':
            product = 2
        else:
            product = 3

        if 'result' not in re_data:
            return results

        for item in re_data['result']['list']:
            symbol = item.get("symbol", "UNKNOWN")
            if not self.is_valid_symbol(symbol):
                continue
            base_coin, quote_coin, multipliers = self._split_symbol(symbol)
            if not base_coin:
                continue

            last_price=float(item.get("lastPrice", 0) or 0) / multipliers,
            bid_price=float(item.get("bid1Price", 0) or 0) / multipliers,
            bid_size=float(item.get("bid1Size", 0) or 0) * multipliers,
            ask_price=float(item.get("ask1Price", 0) or 0) / multipliers,
            ask_size=float(item.get("ask1Size", 0) or 0) * multipliers,
            usd = self.is_coin_base(quote_coin)

            
            quote = Quote(
                timestamp=timestamp,
                exchange='bybit',
                product=product,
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
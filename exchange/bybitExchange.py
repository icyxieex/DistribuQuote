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

        if 'result' in re_data:
            for item in re_data['result']['list']:
                if item.get("symbol", "UNKNOWN").endswith('USDT') != True:
                    continue
                symbol = item.get("symbol", "UNKNOWN")
                base_coin, quote_coin = self._split_symbol(symbol)
                if not base_coin:
                    continue
                quote = Quote(
                    timestamp=timestamp,
                    exchange='bybit',
                    product=product,
                    symbol=item.get("symbol", "UNKNOWN"),
                    last_price=float(item.get("lastPrice", 0) or 0),
                    bid_price=float(item.get("bid1Price", 0) or 0),
                    bid_size=float(item.get("bid1Size", 0) or 0),
                    ask_price=float(item.get("ask1Price", 0) or 0),
                    ask_size=float(item.get("ask1Size", 0) or 0),
                    base_coin=base_coin,
                    quote_coin=quote_coin
                )
                results.append(quote.to_list())
        return results
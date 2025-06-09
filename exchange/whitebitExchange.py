from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
from model.quote import Quote
from tool.logger import Logger

class WhitebitExchange(BaseExchange):
    def __init__(self,session:ISession,logger:Logger):
        self.timeout = 1
        self.second_limit = 10
        super().__init__(session=session,logger=logger,timeout=self.timeout,second_limit=self.second_limit)

    async def get_spot_symbols(self) -> list[str]:
        return None

    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://whitebit.com/api/v2/public/ticker"
        data = await self.session.get(url)
        
        results = []
        if 'result' in data:
            for item in data['result']:
                symbol = item.get("tradingPairs", "UNKNOWN")
                if symbol.endswith('USDT'):
                    product = 1
                    base_coin, quote_coin = self._split_symbol(symbol)
                    symbol = symbol.replace('_', '')

                elif symbol.endswith('PERP'):
                    product = 2
                    base_coin, quote_coin = self._split_symbol(symbol)
                    quote_coin = "USDT"
                    symbol = symbol.replace('_PERP', 'USDT')
                else:
                    continue

                quote = Quote(
                    timestamp=timestamp,
                    exchange='whitebit',
                    product=product,
                    symbol=symbol,
                    last_price=float(item.get("lastPrice", 0) or 0),
                    bid_price=float(item.get("highestBid", 0) or 0),
                    bid_size=float(item.get("bidSize", 0) or 0.1),
                    ask_price=float(item.get("lowestAsk", 0) or 0),
                    ask_size=float(item.get("askSize", 0) or 0.1),
                    base_coin=base_coin,
                    quote_coin=quote_coin
                )
                results.append(quote.to_list())
        # print(len(results))
        return results

    def _split_symbol(self, symbol: str) -> tuple[str | None, str | None]:
        """
        自定义分割交易对
        """
        base_coin, quote_coin = symbol.split('_')
        return base_coin, quote_coin


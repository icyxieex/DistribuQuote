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
        if 'result' not in data:
            return results
        
        for item in data['result']:
            symbol = item.get("tradingPairs", "UNKNOWN")

            product = 1
            # 永续合约
            if symbol.endswith('PERP'):
                product = 2
                symbol = symbol.replace('PERP', 'USDT')

            if not self.is_valid_symbol(symbol):
                continue
            base_coin, quote_coin, multipliers = self._split_symbol(symbol)
            if not base_coin:
                continue
            usd = self.is_coin_base(quote_coin)
            quote = Quote(
                timestamp=timestamp,
                exchange='whitebit',
                product=product,
                symbol=f"{base_coin}_{quote_coin}",
                last_price=float(item.get("lastPrice", 0) or 0),
                bid_price=float(item.get("highestBid", 0) or 0),
                bid_size=float(item.get("bidSize", 0) or 0.1),
                ask_price=float(item.get("lowestAsk", 0) or 0),
                ask_size=float(item.get("askSize", 0) or 0.1),
                base_coin=base_coin,
                quote_coin=quote_coin,
                multipliers=multipliers,
                usd=usd
            )
            results.append(quote.to_list())
            
        # print(len(results))
        return results

    def _split_symbol(self, symbol: str) -> tuple[str | None, str | None,float | None]:
        """
        自定义分割交易对
        """
        multipliers = 1.0
        base_coin, quote_coin = symbol.split('_')
        return base_coin, quote_coin,multipliers


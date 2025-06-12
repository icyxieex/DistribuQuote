from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
from model.quote import Quote
from tool.logger import Logger

class GateioExchange(BaseExchange):
    def __init__(self,session:ISession,logger:Logger):
        self.timeout = 1
        self.second_limit = 10
        super().__init__(session=session,logger=logger,timeout=self.timeout,second_limit=self.second_limit)

    async def get_spot_symbols(self) -> list[str]:
        return None
    
    async def get_perp_symbols(self) -> list[str]:
        return None

    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://api.gateio.ws/api/v4/spot/tickers"
        data = await self.session.get(url)
        
        results = []
        if data:
            for item in data:
                symbol = item.get("currency_pair", "UNKNOWN")
                if not self.is_valid_symbol(symbol):
                    continue
                base_coin, quote_coin, multipliers = self._split_symbol(symbol)

                if not base_coin:
                    continue
                usd = self.is_coin_base(quote_coin)
                quote = Quote(
                    timestamp=timestamp,
                    exchange='gateio',
                    product=1,
                    symbol=symbol,
                    last_price=float(item.get("last", 0) or 0),
                    bid_price=float(item.get("highest_bid", 0) or 0),
                    bid_size=float(item.get("highest_size", 0) or 0.1),
                    ask_price=float(item.get("lowest_ask", 0) or 0),
                    ask_size=float(item.get("lowest_size", 0) or 0.1),
                    base_coin=base_coin,
                    quote_coin=quote_coin,
                    multipliers=multipliers,
                    usd=usd
                )
                results.append(quote.to_list())
        # print(len(results))
        return results
    
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        settle = 'usdt'
        # 抓取数据
        url = f"https://api.gateio.ws/api/v4/futures/{settle}/tickers"
        data = await self.session.get(url)

        results = []
        for item in data:
            symbol = item.get("contract", "UNKNOWN")
            if not self.is_valid_symbol(symbol):
                continue
            base_coin, quote_coin, multipliers = self._split_symbol(symbol)

            usd = self.is_coin_base(quote_coin)

            if not base_coin:
                continue
            quote = Quote(
                timestamp=timestamp,
                exchange='gateio',
                product=2,
                symbol=symbol,
                last_price=float(item.get("last", 0) or 0),
                bid_price=float(item.get("highest_bid", 0) or 0),
                bid_size=float(item.get("highest_size", 0) or 0.1),
                ask_price=float(item.get("lowest_ask", 0) or 0),
                ask_size=float(item.get("lowest_size", 0) or 0.1),
                base_coin=base_coin,
                quote_coin=quote_coin,
                multipliers=multipliers,
                usd=usd
            )
            results.append(quote.to_list())
        # print(len(results))
        return results

    # 覆盖父类方法
    def _split_symbol(self, symbol: str) -> tuple[str | None, str | None,float | None]:
        multipliers = 1.0
        (base_coin, quote_coin) = symbol.split('_')
        return base_coin, quote_coin, multipliers

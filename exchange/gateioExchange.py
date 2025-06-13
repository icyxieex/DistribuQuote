from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
from model.quote import Quote
from tool.logger import Logger
import asyncio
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
                    symbol=f"{base_coin}_{quote_coin}",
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

        url_usdt = f"https://api.gateio.ws/api/v4/futures/usdt/tickers"
        url_btc = f"https://api.gateio.ws/api/v4/futures/btc/tickers"
        # 并发
        task_list = [self.session.get(url) for url in [url_usdt,url_btc]]
        data = await asyncio.gather(*task_list,return_exceptions=True)

        all_data = []
        for item in data:
            if isinstance(item, Exception):
                self.logger.warning(f"gateio perp 错误: {str(item)}")
                continue
            all_data.extend(item)

        results = []
        for item in all_data:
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
                symbol=f"{base_coin}_{quote_coin}",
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

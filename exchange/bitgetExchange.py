from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
from model.quote import Quote
from tool.logger import Logger
import asyncio
class BitgetExchange(BaseExchange):
    def __init__(self,session:ISession,logger:Logger):
        self.timeout = 1
        self.second_limit = 10
        super().__init__(session=session,logger=logger,timeout=self.timeout,second_limit=self.second_limit)

    async def get_spot_symbols(self) -> list[str]:
        return None
    
    async def get_perp_symbols(self) -> list[str]:
        return None

    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://api.bitget.com/api/v2/spot/market/tickers"
        data = await self.session.get(url)
        
        results = []
        if 'data' not in data:
            return results
        for item in data['data']:
            symbol = item.get("symbol", "UNKNOWN")
            if not self.is_valid_symbol(symbol):
                continue
            base_coin, quote_coin,multipliers = self._split_symbol(symbol)
            if not base_coin:
                continue

            last_price=float(item.get("lastPr", 0) or 0) / multipliers,
            bid_price=float(item.get("bidPr", 0) or 0) / multipliers,
            bid_size=float(item.get("bidSz", 0) or 0) * multipliers,
            ask_price=float(item.get("askPr", 0) or 0) / multipliers,
            ask_size=float(item.get("askSz", 0) or 0) * multipliers,
            usd = self.is_coin_base(quote_coin)

            quote = Quote(
                timestamp=timestamp,
                exchange='bitget',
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
        # print(len(results))
        return results
    
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        # 抓取数据
        url_USDT_FUTURES = "https://api.bitget.com/api/v2/mix/market/tickers?productType=USDT-FUTURES"
        url_COIN_FUTURES = "https://api.bitget.com/api/v2/mix/market/tickers?productType=COIN-FUTURES"
        url_USDC_FUTURES = "https://api.bitget.com/api/v2/mix/market/tickers?productType=USDC-FUTURES"
        task_list = [self.session.get(url) for url in [url_USDT_FUTURES,url_COIN_FUTURES,url_USDC_FUTURES]]
        data = await asyncio.gather(*task_list,return_exceptions=True)

        all_data = []
        for item in data:
            if isinstance(item, Exception):
                self.logger.warning(f"bitget perp 错误: {str(item)}")
                continue
            all_data.extend(item.get("data",[]))

        results = []
        for item in all_data:
            symbol = item.get("symbol", "UNKNOWN")
            symbol = symbol.replace('PERP', 'USDC')
            if not self.is_valid_symbol(symbol):
                continue

            base_coin, quote_coin, multipliers = self._split_symbol(symbol)

            if not base_coin:
                continue

            last_price=float(item.get("lastPr", 0) or 0) / multipliers,
            bid_price=float(item.get("bidPr", 0) or 0) / multipliers,
            bid_size=float(item.get("bidSz", 0) or 0) * multipliers,
            ask_price=float(item.get("askPr", 0) or 0) / multipliers,
            ask_size=float(item.get("askSz", 0) or 0) * multipliers,
            
            
            usd = self.is_coin_base(quote_coin)

            quote = Quote(
                timestamp=timestamp,
                exchange='bitget',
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
        # print(len(results))
        return results

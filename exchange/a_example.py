from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
import time
import asyncio
from model.quote import Quote
from tool.logger import Logger
from tool.session.asyncSession import AsyncSession
# 示例交易所,请根据实际情况修改,
class BinanceExchange(BaseExchange):
    def __init__(self,session:ISession,logger:Logger):
        self.timeout = 1
        self.second_limit = 10
        super().__init__(session=session,logger=logger,timeout=self.timeout,second_limit=self.second_limit)
        

    async def get_spot_symbols(self) -> list[str]:
        return ["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","ADAUSDT","DOTUSDT","LINKUSDT","BCHUSDT","LTCUSDT","XLMUSDT","XMRUSDT"]
    
    async def get_perp_symbols(self) -> list[str]:
        return ["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","ADAUSDT","DOTUSDT","LINKUSDT","BCHUSDT","LTCUSDT","XLMUSDT","XMRUSDT"]

    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://api.binance.com/api/v3/ticker/24hr"
        task_list = [self.session.get(url,params={"symbol":symbol}) for symbol in symbolList]
        data = await asyncio.gather(*task_list,return_exceptions=True)
        if data is None:
            return None

        results = []
        for item in data:
            if item.get("symbol", "UNKNOWN").endswith('USDT') != True:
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
                base_coin=item.get("symbol", "UNKNOWN").replace("USDT",""),
                quote_coin="USDT"
            )
            results.append(quote.to_list())
        return results

    
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://fapi.binance.com/fapi/v1/ticker/bookTicker"
        # 根据symbol创建并发请求
        tasks = [self.session.get(url,params={"symbol":symbol}) for symbol in symbolList]
        data = await asyncio.gather(*tasks,return_exceptions=True)
  
        results = []
        for item in data:
            if item.get("symbol", "UNKNOWN").endswith('USDT') != True:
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
                base_coin=item.get("symbol", "UNKNOWN").replace("USDT",""),
                quote_coin="USDT"
            )
            results.append(quote.to_list())
        return results


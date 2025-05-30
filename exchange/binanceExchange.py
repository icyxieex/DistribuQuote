from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession

class BinanceExchange(BaseExchange):
    def __init__(self,session:ISession):
        super().__init__(session)

    async def get_spot_symbols(self) -> list[str]:
        return ["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","ADAUSDT","DOTUSDT","LINKUSDT","BCHUSDT","LTCUSDT","XLMUSDT","XMRUSDT"]
    
    async def get_perp_symbols(self) -> list[str]:
        return ["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","ADAUSDT","DOTUSDT","LINKUSDT","BCHUSDT","LTCUSDT","XLMUSDT","XMRUSDT"]

    async def get_spot_ticker(self,timestamp:int,symbolList:list | None = None) -> list | None:
        url = "https://api.binance.com/api/v3/ticker/24hr"
        data = await self.session.get(url)
        if data is None:
            return None

        results = []
        for item in data:
            if item.get("symbol", "UNKNOWN").endswith('USDT') != True:
                continue
            results.append([
                'binance',
                1,
                item.get("symbol", "UNKNOWN"),
                float(item.get("lastPrice", 0) or 0),
                float(item.get("bidPrice", 0) or 0),
                float(item.get("bidQty", 0) or 0),
                float(item.get("askPrice", 0) or 0),
                float(item.get("askQty", 0) or 0)
            ])
        return results
    
    async def get_perp_ticker(self,timestamp:int,symbolList:list | None = None) -> list | None:
        url = "https://fapi.binance.com/fapi/v1/ticker/bookTicker"
        data = await self.session.get(url)
        if data is None:
            return None

        results = []
        for item in data:
            if item.get("symbol", "UNKNOWN").endswith('USDT') != True:
                continue
            results.append([
                'binance',
                2,
                item.get("symbol", "UNKNOWN"),
                float(item.get("lastPrice", 0) or 0.1),
                float(item.get("bidPrice", 0) or 0),
                float(item.get("bidQty", 0) or 0),
                float(item.get("askPrice", 0) or 0),
                float(item.get("askQty", 0) or 0)
            ])
        return results
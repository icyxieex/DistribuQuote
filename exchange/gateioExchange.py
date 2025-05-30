from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession


class GateioExchange(BaseExchange):
    def __init__(self,session:ISession):
        super().__init__(session)

    async def get_spot_symbols(self) -> list[str]:
        return ["BTC_USDT","ETH_USDT","SOL_USDT","XRP_USDT","ADA_USDT","DOT_USDT","LINK_USDT","BCH_USDT","LTC_USDT","XLM_USDT","XMR_USDT","XRP_USDT","ADA_USDT","DOT_USDT","LINK_USDT","BCH_USDT","LTC_USDT","XLM_USDT","XMR_USDT"]
    
    async def get_perp_symbols(self) -> list[str]:
        return ["BTC_USDT","ETH_USDT","SOL_USDT","XRP_USDT","ADA_USDT","DOT_USDT","LINK_USDT","BCH_USDT","LTC_USDT","XLM_USDT","XMR_USDT"]

    async def get_spot_ticker(self,timestamp:int,symbolList:list | None = None) -> list | None:
        url = "https://api.gateio.ws/api/v4/spot/tickers"
        data = await self.session.get(url)
        if data is None:
            return None
        
        results = []
        if data:
            for item in data:
                if item.get("currency_pair", "UNKNOWN").endswith('USDT'):
                    results.append([
                        'gateio',
                        1,
                        item.get("currency_pair", "UNKNOWN").replace('_', ''),
                        float(item.get("last", 0) or 0),
                        float(item.get("highest_bid", 0) or 0),
                        float(item.get("highest_size", 0) or 0.1),
                        float(item.get("lowest_ask", 0) or 0),
                        float(item.get("lowest_size", 0) or 0.1)
                    ])
        return results
    
    async def get_perp_ticker(self,timestamp:int,symbolList:list | None = None) -> list | None:
        settle = 'usdt'
        # 抓取数据
        url = f"https://api.gateio.ws/api/v4/futures/{settle}/tickers"
        data = await self.session.get(url)
        if data is None:
            return None
        results = []
        for item in data:
            if item.get("contract", "UNKNOWN").endswith('USDT') != True:
                continue
            results.append([
                'gateio',
                2,
                item.get("contract", "UNKNOWN").replace('_', ''),
                float(item.get("last", 0) or 0),
                float(item.get("highest_bid", 0) or 0),
                float(item.get("highest_size", 0) or 0.1),
                float(item.get("lowest_ask", 0) or 0),
                float(item.get("lowest_size", 0) or 0.1)
            ])
        return results

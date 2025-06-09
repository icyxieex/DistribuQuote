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
                if item.get("currency_pair", "UNKNOWN").endswith('USDT'):
                    quote = Quote(
                        timestamp=timestamp,
                        exchange='gateio',
                        product=1,
                        symbol=item.get("currency_pair", "UNKNOWN").replace('_', ''),
                        last_price=float(item.get("last", 0) or 0),
                        bid_price=float(item.get("highest_bid", 0) or 0),
                        bid_size=float(item.get("highest_size", 0) or 0.1),
                        ask_price=float(item.get("lowest_ask", 0) or 0),
                        ask_size=float(item.get("lowest_size", 0) or 0.1),
                        base_coin=item.get("currency_pair", "UNKNOWN").split('_')[0],
                        quote_coin=item.get("currency_pair", "UNKNOWN").split('_')[1]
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
            if item.get("contract", "UNKNOWN").endswith('USDT') != True:
                continue
            quote = Quote(
                timestamp=timestamp,
                exchange='gateio',
                product=2,
                symbol=item.get("contract", "UNKNOWN").replace('_', ''),
                last_price=float(item.get("last", 0) or 0),
                bid_price=float(item.get("highest_bid", 0) or 0),
                bid_size=float(item.get("highest_size", 0) or 0.1),
                ask_price=float(item.get("lowest_ask", 0) or 0),
                ask_size=float(item.get("lowest_size", 0) or 0.1),
                base_coin=item.get("contract", "UNKNOWN").split('_')[0],
                quote_coin=item.get("contract", "UNKNOWN").split('_')[1]
            )
            results.append(quote.to_list())
        # print(len(results))
        return results

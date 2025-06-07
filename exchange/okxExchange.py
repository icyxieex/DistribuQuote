from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
from model.quote import Quote
from tool.logger import Logger

class OkxExchange(BaseExchange):
    def __init__(self,session:ISession,logger:Logger):
        self.timeout = 1
        self.second_limit = 10
        super().__init__(session=session,logger=logger,timeout=self.timeout,second_limit=self.second_limit)

    async def get_spot_symbols(self) -> list[str]:
        return None
    
    async def get_perp_symbols(self) -> list[str]:
        return None

    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        return await self.okx(timestamp,insType='SPOT')
    
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        return await self.okx(timestamp,insType='SWAP')

    # 获取OKX价格数据
    async def okx(self,timestamp:float, insType='SPOT'):
        url = "https://www.okx.com/api/v5/market/tickers"
        params = {"instType": insType}
        re_data = await self.session.get(url, params=params)

        if insType == 'SPOT':
            product = 1
        elif insType == 'SWAP':
            product = 2
        else:
            product = 3
            
        results = []
        for item in re_data.get("data", []):
            if item.get("instId", "UNKNOWN").replace('-SWAP', '').endswith('USDT') != True:
                continue
            quote = Quote(
                timestamp=timestamp,
                exchange='okx',
                product=product,
                symbol=item.get("instId", "UNKNOWN").replace('-USDT', 'USDT').replace('-SWAP', ''),
                last_price=float(item.get("last", 0) or 0),
                bid_price=float(item.get("bidPx", 0) or 0),
                bid_size=float(item.get("bidSz", 0) or 0),
                ask_price=float(item.get("askPx", 0) or 0),
                ask_size=float(item.get("askSz", 0) or 0),
                base_coin=item.get("instId", "UNKNOWN").replace('-SWAP', '').split('-')[0],
                quote_coin=item.get("instId", "UNKNOWN").replace('-SWAP', '').split('-')[1]
            )
            results.append(quote.to_list())

        return results
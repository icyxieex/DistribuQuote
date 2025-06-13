from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
from tool.logger import Logger
import asyncio
from model.quote import Quote

class BackpackExchange(BaseExchange):
    def __init__(self,session:ISession,logger:Logger):
        self.timeout = 1
        self.second_limit = 10
        super().__init__(session=session,logger=logger,timeout=self.timeout,second_limit=self.second_limit)
        
    async def get_spot_symbols(self) -> list[str]:
        url = "https://api.backpack.exchange/api/v1/markets"
        data = await self.session.get(url)
        symbol_list = []
        for item in data:
            if item.get("marketType") != "SPOT":
                continue
            symbol_list.append(item.get("symbol"))
        return symbol_list
       
    async def get_perp_symbols(self) -> list[str]:
        url = "https://api.backpack.exchange/api/v1/markets"
        data = await self.session.get(url)
        symbol_list = []
        
        for item in data:
            if item.get("marketType") != "PERP":
                continue
            symbol_list.append(item.get("symbol"))
        return symbol_list
    
    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://api.backpack.exchange/api/v1/depth"
        task_list = [self.session.get(url,params={"symbol":symbol}) for symbol in symbolList]
        data = await asyncio.gather(*task_list,return_exceptions=True)

        results = []
        for symbol, depth_quote in zip(symbolList, data):
            try:
                if isinstance(depth_quote, Exception):
                    self.logger.warning(f"获取{symbol}深度数据失败: {str(depth_quote)}")
                    continue

                if not self.is_valid_symbol(symbol):
                    continue

                base_coin, quote_coin,multipliers = self._split_symbol(symbol)
                
                if not base_coin:
                    continue

                usd = self.is_coin_base(quote_coin)

                bid_price = float(depth_quote["bids"][-1][0])
                bid_size = float(depth_quote["bids"][-1][1])

                ask_price = float(depth_quote["asks"][0][0])
                ask_size = float(depth_quote["asks"][0][1])

                last_price = (bid_price + ask_price) / 2
                quote = Quote(
                        timestamp=timestamp,
                        exchange='backpack',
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
            except Exception as e:
                self.logger.warning(f"处理{symbol}数据时出错: {str(e)}")
                continue

        return results
    
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        url = "https://api.backpack.exchange/api/v1/depth"
        task_list = [self.session.get(url,params={"symbol":symbol}) for symbol in symbolList]
        data = await asyncio.gather(*task_list,return_exceptions=True)

        results = []
        for symbol, depth_quote in zip(symbolList, data):
            try:
                if isinstance(depth_quote, Exception):
                    self.logger.warning(f"获取{symbol}深度数据失败: {str(depth_quote)}")
                    continue

                symbol = symbol.replace('_PERP', '')

                if not self.is_valid_symbol(symbol):
                    continue

                base_coin, quote_coin,multipliers = self._split_symbol(symbol)
                
                if not base_coin:
                    continue

                usd = self.is_coin_base(quote_coin)

                bid_price = float(depth_quote["bids"][-1][0])
                bid_size = float(depth_quote["bids"][-1][1])

                ask_price = float(depth_quote["asks"][0][0])
                ask_size = float(depth_quote["asks"][0][1])

                last_price = (bid_price + ask_price) / 2
                quote = Quote(
                        timestamp=timestamp,
                        exchange='backpack',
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
            except Exception as e:
                self.logger.warning(f"处理{symbol}数据时出错: {str(e)}")
                continue

        return results
    
    # 覆盖父类方法
    def _split_symbol(self,symbol:str) -> tuple[str,str,float]:
        multipliers = 1.0
        (base_coin, quote_coin) = symbol.split('_')
        return base_coin, quote_coin, multipliers
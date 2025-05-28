# 交易所接口,其他的交易所都应该实现这个接口,
from abc import ABC, abstractmethod
from model.distTickItem import DistributeTickerItem
from tool.session.ISession import ISession

class IExchange(ABC):
    @abstractmethod
    def get_spot_symbols(self) -> list | None:
        pass
        
    @abstractmethod
    async def get_spot_ticker(self,timestamp:int,symbolList:list | None = None) -> list  | None:
        pass
    
    @abstractmethod
    def get_perp_symbols(self) -> list | None:
        pass
    
    @abstractmethod
    async def get_perp_ticker(self,timestamp:int,symbolList:list | None = None) -> list | None:
        pass

    @abstractmethod
    async def process_ticker_item(self,timestamp:int,item:DistributeTickerItem):
        pass


class BaseExchange(IExchange):
    def __init__(self,session: ISession):
        self.session = session

    def get_spot_symbols(self) -> list[str] | None:
        raise NotImplementedError("get_spot_symbols is not implemented")
    
    def get_perp_symbols(self) -> list[str] | None:
        raise NotImplementedError("get_perp_symbols is not implemented")

    async def get_spot_ticker(self,timestamp:int,symbolList:list | None = None) -> list | None:
        raise NotImplementedError("get_spot_ticker is not implemented")
        
    
    async def get_perp_ticker(self,timestamp:int,symbolList:list | None = None) -> list | None:
        raise NotImplementedError("get_perp_ticker is not implemented")


    # 分发器
    async def process_ticker_item(self,timestamp:int,item:DistributeTickerItem):
        if item.type == "spot":
            return await self.get_spot_ticker(timestamp,item.symbol)
        elif item.type == 'perp':
            return await self.get_perp_ticker(timestamp,item.symbol)
        return None
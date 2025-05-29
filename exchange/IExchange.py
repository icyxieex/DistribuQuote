# 交易所接口,其他的交易所都应该实现这个接口,
from abc import ABC, abstractmethod
from model.distTickItem import DistributeTickerItem
from tool.session.ISession import ISession
from typing import Dict,Callable

class IExchange(ABC):
    @abstractmethod
    def get_spot_symbols(self) -> list | None:
        """
        获取现货的symbol
        """
        pass
        
    @abstractmethod
    async def get_spot_ticker(self,timestamp:int,symbolList:list | None = None) -> list  | None:
        """
        获取现货的ticker
        """
        pass
    
    @abstractmethod
    def get_perp_symbols(self) -> list | None:
        """
        获取合约的symbol
        """
        pass
    
    @abstractmethod
    async def get_perp_ticker(self,timestamp:int,symbolList:list | None = None) -> list | None:
        """
        获取合约的ticker
        """
        pass

    @abstractmethod
    async def process_ticker_item(self,timestamp:int,item:DistributeTickerItem):
        """
        根据传入的item,进行分发
        """
        pass

    @abstractmethod
    def get_task_list(self) -> Dict[str,list]:
        """
        获取任务列表
        """
        pass


class BaseExchange(IExchange):
    def __init__(self,session: ISession):
        self.session = session

    async def get_spot_symbols(self) -> list[str] | None:
        raise NotImplementedError("get_spot_symbols is not implemented")
    
    async def get_perp_symbols(self) -> list[str] | None:
        raise NotImplementedError("get_perp_symbols is not implemented")

    async def get_spot_ticker(self,timestamp:int,symbolList:list | None = None) -> list | None:
        raise NotImplementedError("get_spot_ticker is not implemented")
        
    
    async def get_perp_ticker(self,timestamp:int,symbolList:list | None = None) -> list | None:
        raise NotImplementedError("get_perp_ticker is not implemented")


    # 分发器
    async def process_ticker_item(self,timestamp:int,item:DistributeTickerItem):
        if item.product == "spot":
            return await self.get_spot_ticker(timestamp,item.symbol)
        elif item.product == 'perp':
            return await self.get_perp_ticker(timestamp,item.symbol)
        return None

    def get_task_method(self) -> Dict[str,Callable]:
        # 直接返回函数指针
        return {
            "spot":self.get_spot_symbols,
            "perp":self.get_perp_symbols
        }
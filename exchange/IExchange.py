# 交易所接口,其他的交易所都应该实现这个接口,
from abc import ABC, abstractmethod
from model import exchangeTaskItem
from tool.session.ISession import ISession
from typing import Dict,Callable
import asyncio
from globalVar import LOGGER,CONFIG

class IExchange(ABC):
    @abstractmethod
    async def get_spot_symbols(self) -> list | None:
        """
        获取现货的symbol
        """
        pass
        
    @abstractmethod
    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list  | None:
        """
        获取现货的ticker
        """
        pass
    
    @abstractmethod
    async def get_perp_symbols(self) -> list | None:
        """
        获取合约的symbol
        """
        pass
    
    @abstractmethod
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        """
        获取合约的ticker
        """
        pass

    @abstractmethod
    async def process_ticker_item(self,timestamp:float,item:exchangeTaskItem):
        """
        根据传入的item,进行分发
        """
        pass

    @abstractmethod
    def get_task_method(self) -> Dict[str,list]:
        """
        获取任务函数指针
        """
        pass


class BaseExchange(IExchange):
    def __init__(self,session: ISession):
        self.session = session
        self.timeout = CONFIG.get_value('exchange.timeout',1)
        self.second_limit = CONFIG.get_value('exchange.second_limit',10)

    async def get_spot_symbols(self) -> list[str] | None:
        raise NotImplementedError("get_spot_symbols is not implemented")
    
    async def get_perp_symbols(self) -> list[str] | None:
        raise NotImplementedError("get_perp_symbols is not implemented")

    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        raise NotImplementedError("get_spot_ticker is not implemented")
        
    
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        raise NotImplementedError("get_perp_ticker is not implemented")


    # 分发器
    async def process_ticker_item(self,timestamp:float,item:exchangeTaskItem):
        if item.product == "spot":
            return await self.with_timeout(self.get_spot_ticker(timestamp,item.task_list),self.timeout)
        elif item.product == 'perp':
            return await self.with_timeout(self.get_perp_ticker(timestamp,item.task_list),self.timeout)
        return None

    def get_task_method(self) -> Dict[str,Callable]:
        # 直接返回函数指针
        return {
            "spot":self.get_spot_symbols,
            "perp":self.get_perp_symbols
        }

    async def with_timeout(self, coro, timeout):
        try:
            return await asyncio.wait_for(coro, timeout=timeout)
        except asyncio.TimeoutError:
            LOGGER.warning(f"获取数据超时: {timeout}")
            return None
        except Exception as e:
            LOGGER.warning(f"获取数据错误: {coro}, {e}")
            return None
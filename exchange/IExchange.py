# 交易所接口,其他的交易所都应该实现这个接口,
from abc import ABC, abstractmethod
from model import exchangeTaskItem
from tool.session.ISession import ISession
from typing import Dict,Callable
import asyncio
from tool.logger import Logger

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
    def __init__(self,session: ISession,logger:Logger,timeout:int=None,second_limit:int=None):
        self.session = session
        self.logger = logger
        self.timeout = timeout if timeout is not None else CONFIG.get_value('exchange.timeout', 1)
        self.second_limit = second_limit if second_limit is not None else CONFIG.get_value('exchange.second_limit', 10)
        self.quote_coins = ['USDT','USDC',"BTC","ETH"]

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
        # 返回被重写的函数指针
        tasks = {}
        if self.get_spot_symbols.__func__ is not BaseExchange.get_spot_symbols:
            tasks["spot"] = self.get_spot_symbols
        
        if self.get_perp_symbols.__func__ is not BaseExchange.get_perp_symbols:
            tasks["perp"] = self.get_perp_symbols
            
        return tasks

    async def with_timeout(self, coro, timeout):
        try:
            return await asyncio.wait_for(coro, timeout=timeout)
        except asyncio.TimeoutError:
            self.logger.warning(f"获取数据超时: {timeout}")
            return None
        except Exception as e:
            self.logger.warning(f"获取数据错误: {coro}, {e}")
            return None

    def _split_symbol(self, symbol: str) -> tuple[str | None, str | None]:
        """
        根据self.quote_coins列表拆分交易对。
        :param symbol: 交易对字符串，例如 "BTCUSDT"
        :return: 一个元组 (base_coin, quote_coin)，例如 ("BTC", "USDT")。如果未找到匹配项，则返回 (None, None)。
        """
        for quote_coin in self.quote_coins:
            if symbol.endswith(quote_coin):
                base_coin = symbol[:-len(quote_coin)]
                return base_coin, quote_coin
        return None, None
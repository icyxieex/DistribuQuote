# 交易所接口,其他的交易所都应该实现这个接口,
from abc import ABC, abstractmethod
from model import exchangeTaskItem
from tool.session.ISession import ISession
from typing import Dict,Callable
import asyncio
from tool.logger import Logger
import re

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
        # 结算货币
        self.quote_coins = ['USDT','USDC',"USD","BTC","ETH"]
        # u本位
        self.usd_coins = ['USDT','USDC',"USD"]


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
        try:
            if item.product == "spot":
                return await self.with_timeout(self.get_spot_ticker(timestamp,item.task_list),self.timeout)
            elif item.product == 'perp':
                return await self.with_timeout(self.get_perp_ticker(timestamp,item.task_list),self.timeout)
        except Exception as e:
            raise e
        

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
            raise asyncio.TimeoutError(f"获取数据超时: {timeout}")
        except Exception as e:
            raise Exception(f"获取数据错误: {coro}, {e}")
        
    # 是否是合法的symbol
    def is_valid_symbol(self,symbol:str) -> bool:
        """
        检查symbol是否是合法的
        """
        return symbol.endswith(tuple(self.quote_coins))
    
    # 是否是u本位
    def is_coin_base(self,quote_coin:str) -> bool:
        """
        是否是u本位
        """
        return quote_coin in self.usd_coins

    def _split_symbol(self, symbol: str) -> tuple[str | None, str | None, float]:
        """
        根据self.quote_coins列表拆分交易对。
        :param symbol: 交易对字符串，例如 "1000CHEEMSUSDT" 或者 "BTCUSDT"
        :return: 一个元组 (base_coin, quote_coin, multipliers)，例如 ("BTC", "USDT", 1.0)。如果未找到匹配项，则返回 (None, None, 1.0)。
        """
        multipliers = 1.0
        for quote_coin in self.quote_coins:
            if symbol.endswith(quote_coin):
                base_coin = symbol[:-len(quote_coin)]
                multipliers = self._get_multipliers(base_coin)
                if multipliers != 1.0:
                    # 去掉base_coin的数字
                    base_coin = re.sub(r'\d+', '', base_coin)
                return base_coin, quote_coin, multipliers
        return None, None, multipliers


    def _get_multipliers(self, symbol: str) -> float:
        """
        获取交易对乘数：
        - 如果 symbol 以数字开头，提取该数字作为 multiplier；
        - 若该数字 >= 1000，则返回该值（float）；否则返回默认值 1.0。
        """
        # 判断基础值
        flag = 1000

        m = re.match(r'^(\d+)', symbol)
        if not m:
            return 1.0
        
        num = int(m.group(1))
        return float(num) if num >= flag else 1.0

 

        

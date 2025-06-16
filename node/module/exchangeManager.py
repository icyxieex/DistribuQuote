from abc import ABC, abstractmethod
import asyncio
from typing import List, Dict, Optional
from tool.logger import Logger
from exchange.IExchange import IExchange
from model import ExchangeTaskItem
from db.tempfile import TempFileInserter

class IExchangeManager(ABC):
    @abstractmethod
    def get_exchange_names(self) -> List[str]:
        pass

    @abstractmethod
    def register_exchange(self, name: str, exchange: IExchange):
        pass

    @abstractmethod
    async def distribute_ticker(self, timestamp: float, taskList: List[ExchangeTaskItem]):
        pass

class ExchangeManager(IExchangeManager):
    def __init__(self, 
                 node_name: str,
                 temp_file_inserter: TempFileInserter,
                 logger: Logger):
        self.node_name = node_name
        self.temp_file_inserter = temp_file_inserter
        self.logger = logger
        self._exchanges: Dict[str, IExchange] = {}
        self.data_inserter_task = None

    def register_exchange(self, name: str, exchange: IExchange):
        """注册交易所实例"""
        self._exchanges[name] = exchange
        self.logger.info(f"Node '{self.node_name}': 注册交易所 '{name}'")

    def get_exchange_names(self) -> List[str]:
        """获取所有已注册的交易所名称"""
        return list(self._exchanges.keys())

    async def distribute_ticker(self, timestamp: float, taskList: List[ExchangeTaskItem]):
        """分发ticker任务到各个交易所"""
        if not self._exchanges or not taskList:
            return

        loop = asyncio.get_running_loop()
        all_exchange_tasks = []

        for item in taskList:
            for ex_name, ex_instance in self._exchanges.items():
                if item.exchange != ex_name:
                    continue
                
                if asyncio.iscoroutinefunction(ex_instance.process_ticker_item):
                    all_exchange_tasks.append(
                        asyncio.create_task(self._process_item_async(ex_instance, timestamp, item, ex_name))
                    )
                else:
                    all_exchange_tasks.append(
                        loop.run_in_executor(None, self._process_item_sync, ex_instance, timestamp, item, ex_name)
                    )

        if all_exchange_tasks:
            results = await asyncio.gather(*all_exchange_tasks)
            
            all_data = []
            for result in results:
                if result is None:
                    continue
                for item in result:
                    if 0 in item or 'UNKNOWN' in item:
                        continue
                    all_data.append(item)

            if len(all_data) == 0:
                return
            

            loop.run_in_executor(None, self.temp_file_inserter.file_write, all_data, timestamp)
            for exchange_task in taskList:
                self.logger.info(f"Node '{self.node_name}': 写入数据 {exchange_task.to_dict()}")

    async def _process_item_async(self, ex_instance: IExchange, timestamp: float, item: ExchangeTaskItem, ex_name: str):
        """异步处理单个任务"""
        try:
            return await ex_instance.process_ticker_item(timestamp, item)
        except Exception as e:
            self.logger.warning(f"Node '{self.node_name}': (Async) 分发任务 {item.task_list} 到交易所 '{ex_name}' 时出错: {e}")
            return None

    def _process_item_sync(self, ex_instance: IExchange, timestamp: float, item: ExchangeTaskItem, ex_name: str):
        """同步处理单个任务"""
        try:
            return ex_instance.process_ticker_item(timestamp, item)
        except Exception as e:
            self.logger.warning(f"Node '{self.node_name}': (Sync) 分发任务 {item.task_list} 到交易所 '{ex_name}' 时出错: {e}")
            return None

    def start_data_inserter(self):
        """启动数据写入任务"""
        if self.data_inserter_task is None or self.data_inserter_task.done():
            self.data_inserter_task = self.temp_file_inserter.start()

    def stop_data_inserter(self):
        """停止数据写入任务"""
        if self.data_inserter_task and not self.data_inserter_task.done():
            self.data_inserter_task.cancel()
            self.data_inserter_task = None
        
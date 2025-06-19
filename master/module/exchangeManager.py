from abc import ABC, abstractmethod
from exchange.IExchange import IExchange
import asyncio
from typing import Awaitable, Any
from tool.common import calculate_beijing_time
import time
from model import ExchangeTaskItem
from tool.logger import Logger
# 这里定义的是对外部的接口
class IExchangeManager(ABC):
    @abstractmethod
    def add_exchange(self, exchange:IExchange):
        """
        添加交易所
        """
        pass
    
    @abstractmethod
    def get_task_list(self) -> list[ExchangeTaskItem]:
        """
        获取所有任务列表
        """
        pass

    @abstractmethod
    async def start(self) -> None:
        """
        启动全量任务列表更新任务
        """
        pass
    
    @abstractmethod
    async def stop(self) -> None:
        """
        停止全量任务列表更新任务
        """
        pass

# 交易所管理器
class ExchangeManager(IExchangeManager):
    def __init__(self,
        logger:Logger,
        refresh_task_interval:int,
        retry_task_interval:int):
        
        # 日志
        self.logger = logger
        # 配置
        self.refresh_task_interval = refresh_task_interval
        self.retry_task_interval = retry_task_interval
        # 交易所列表
        self.exchanges:dict[str,IExchange] = {}
        # 任务列表
        self.task_list:list[ExchangeTaskItem] = []

        # 全量任务列表更新任务
        self.refresh_task = None

    def add_exchange(self,name:str,exchange:IExchange):
        """
        添加交易所
        """
        self.exchanges[name] = exchange

    def get_task_list(self) -> list[ExchangeTaskItem]:
        """
        获取所有任务列表
        """
        return self.task_list

    def get_exchange_instance(self,name:str) -> IExchange:
        """
        根据名称获取交易所
        """
        return self.exchanges.get(name,None)

    async def _execute_and_format_task(self, ex_name: str, product: Any, individual_task_coro: Awaitable):
        """
        包装单个任务的执行结果
        """
        try:
            result = await individual_task_coro
            return {
                "ex_name": ex_name,
                "product": product,
                "status": "success",
                "result": result
            }
        except Exception as e:
            return {
                "ex_name": ex_name,
                "product": product,
                "status": "failure",
                "error": str(e),
                "exception_obj": e 
            }

    async def generate_task_list(self) -> bool:
        """
        生成任务列表
        """
        # 创建一个任务列表
        all_exchange_tasks = []
        for ex_name,exchange in self.exchanges.items():
            task_list = exchange.get_task_method()
            for product,task_method_pointer in task_list.items():
                all_exchange_tasks.append(
                    asyncio.create_task(self._execute_and_format_task(ex_name,product,task_method_pointer()))
                )

        if not all_exchange_tasks:
            self.logger.warning("交易所列表为空")
            return True

        results = await asyncio.gather(*all_exchange_tasks)

        new_task_list = []

        # 存在失败的任务
        has_failure = False
        for result_item in results:
            if result_item.get("status") == "failure":
                self.logger.warning(f"获取{result_item.get('ex_name')}交易所{result_item.get('product')}全量任务失败")
                has_failure = True
                continue
            new_task_list.append(ExchangeTaskItem(result_item.get("ex_name"),result_item.get("product"),result_item.get("result")))

        # 更新任务列表
        self.task_list = new_task_list
        # 存在失败的任务，则返回失败，5秒后重试
        if has_failure:
            return False
        return True

    async def start(self) -> None:
        """
        启动全量任务列表更新任务
        """
        self.refresh_task = asyncio.create_task(self.generate_task_list_loop_task())

    async def stop(self) -> None:
        """
        停止全量任务列表更新任务
        """
        if self.refresh_task:
            self.refresh_task.cancel()
            self.refresh_task = None

    async def generate_task_list_loop_task(self) -> None:
        """
        定时更新任务列表。
        如果 generate_task_list 成功 (返回 True)，则 10 分钟后重试。
        如果 generate_task_list 失败 (返回 False)，则 5 秒后重试。
        """
        self.logger.info("启动全量任务列表更新任务")
        error_count = 0
        while True:
            try:
                success = await self.generate_task_list()

                if success:
                    now_time = calculate_beijing_time(int(time.time()))
                    self.logger.info(f"全量任务列表更新成功. {now_time}")
                    await asyncio.sleep(self.refresh_task_interval)
                    error_count = 0
                else:
                    error_count += 1
                    if error_count > 50:
                        self.logger.error(f"全量任务列表更新失败. {self.retry_task_interval}秒后重试")
                        error_count = 0
                    else:
                        self.logger.warning(f"全量任务列表更新失败. {self.retry_task_interval}秒后重试")
                    await asyncio.sleep(self.retry_task_interval)  

            except asyncio.CancelledError:
                self.logger.info("全量任务列表更新任务被取消")
                break  
            except Exception as e:
                self.logger.error(f"全量任务列表更新任务发生异常: {e}", exc_info=True)
                await asyncio.sleep(self.retry_task_interval)

    

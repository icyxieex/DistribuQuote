from abc import ABC, abstractmethod
from model.exchangeTaskItem import ExchangeTaskItem
from master.nodeManager import NodeManager
from master.exchangeManager import ExchangeManager
# 任务管理器接口
class ITaskManager(ABC):

    @abstractmethod
    def start(self) -> None:
        """
        启动管理器进行任务分发
        """
        pass

    @abstractmethod
    def stop(self) -> None:
        """
        停止任务管理器
        """
        pass

    @abstractmethod
    def split_task(self) -> list[ExchangeTaskItem]:
        """
        根据节点拆分任务
        """
        pass

class TaskManager(ITaskManager):
    def __init__(self,node_manager:NodeManager,exchange_manager:ExchangeManager):
        pass

    def start(self) -> None:
        """
        启动管理器进行任务分发
        """
        pass

    def stop(self) -> None:
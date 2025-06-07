from abc import ABC, abstractmethod
from model import ExchangeTaskItem,NodeInfoItem
from typing import List,Dict,Optional,Tuple

from . import NodeManager,ExchangeManager

import asyncio
from aiohttp import web
from collections import defaultdict
from model import DistributeTaskItem
import time
from tool.logger import Logger


# 任务管理器接口
class ITaskManager(ABC):

    @abstractmethod
    async def start(self) -> None:
        """
        启动管理器进行任务分发
        """
        pass

    @abstractmethod
    async def stop(self) -> None:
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
    def __init__(self,
        logger:Logger,
        node_manager:NodeManager,
        exchange_manager:ExchangeManager,
        distribution_frequency:int,
        retry_task_interval:int):
        # 日志
        self.logger = logger
        # 配置
        self.distribution_frequency = distribution_frequency
        self.retry_task_interval = retry_task_interval

        self.node_manager = node_manager
        self.exchange_manager = exchange_manager

        self._loop_task: Optional[asyncio.Task] = None # 用于存储后台循环任务
        self._shutdown_event = asyncio.Event() # 用于通知循环停止的事件

        # 任务偏移度
        self._task_offsets: Dict[Tuple[str, str], int] = {} # 用于跟踪分页任务的偏移量

    async def start(self) -> None:
        """
        启动管理器进行任务分发。
        每秒调用 split_task，并并发地将任务发送到对应的节点WebSocket。
        """
        if self._loop_task and not self._loop_task.done():
            self.logger.warning("任务管理器 (TaskManager) 的循环任务已经在运行中。")
            return

        self._shutdown_event.clear() # 清除事件，允许循环运行
        self._loop_task = asyncio.create_task(self._task_distribution_loop())
        self.logger.info("任务管理器 (TaskManager) 已启动。")
        
    async def stop(self) -> None:
        """
        停止任务管理器。
        """
        if not self._loop_task or self._loop_task.done():
            self.logger.info("任务管理器 (TaskManager) 的循环任务未运行或已停止。")
            return

        self._shutdown_event.set() # 发送信号，通知循环停止

        try:
            # 给一点时间让循环通过事件正常停止
            await asyncio.wait_for(self._loop_task, timeout=5.0)
        except asyncio.TimeoutError:
            self.logger.warning("任务管理器 (TaskManager) 循环任务未能及时通过事件停止，正在取消任务。")
            self._loop_task.cancel()
        except asyncio.CancelledError:
            self.logger.info("任务管理器 (TaskManager) 循环任务在停止过程中已被取消。")
            
        try:
            await self._loop_task
        except asyncio.CancelledError:
            self.logger.info("任务管理器 (TaskManager) 循环任务已成功取消。")
        except Exception as e:
            self.logger.error(f"任务管理器 (TaskManager) 循环任务关闭期间发生错误: {e}", exc_info=True)
        
        self._loop_task = None
        self.logger.info("任务管理器 (TaskManager) 已停止。")

    def split_task(self) -> Dict[str,List[ExchangeTaskItem]]:
        # 活动节点列表
        alive_node_list = self.node_manager.get_alive_node_list()
        # 全量任务列表
        task_list = self.exchange_manager.get_task_list()

        node_task_list:List[DistributeTaskItem] = []

        # 根据交易所和类型
        for task in task_list:
            exchange_node = list(filter(lambda x: task.exchange in x["exchanges"], alive_node_list))
            node_count = len(exchange_node)
            if node_count == 0:
                self.logger.warning(f"{task.exchange}-{task.product},目前没有可用的节点")
                continue

            if task.task_list is None:
                if node_count > 1:
                    self.logger.warning(f"无法在多个节点上分配{task.exchange}-{task.product}的全量任务,目前只分配给{exchange_node[0]['name']}，请检查节点配置")
                # 只分配一个节点
                node_task_list.append(DistributeTaskItem(exchange_node[0]["name"],task.exchange,task.product,None))
            else:
                # 一秒内的限制
                exchange_instance = self.exchange_manager.get_exchange_instance(task.exchange)
                second_limit = 10
                if exchange_instance is not None:
                    second_limit = exchange_instance.second_limit

                # 单个节点上一次任务的限制次数
                task_limit = second_limit * self.distribution_frequency

                if task_limit <= 0:
                    self.logger.error(f"限制的次数小于等于0，跳过任务分发")
                    continue
                
                total_tasks = len(task.task_list)
                if not total_tasks:
                    continue

                # 需要的最大节点数
                required_nodes = (total_tasks + task_limit - 1) // task_limit
                if node_count >= required_nodes:
                    # 根据count对task_list进行拆分
                    for i in range(node_count):
                        # 拆分后的任务列表
                        split_task_list = task.task_list[i::node_count]
                        node_task_list.append(DistributeTaskItem(exchange_node[i]["name"],task.exchange,task.product,split_task_list))
                else:
                    # 节点数不足: 按偏移量分页分发任务
                    task_key = (task.exchange, task.product)
                    current_offset = self._task_offsets.get(task_key, 0)
                    # 如果偏移量超过或等于任务总数，代表一轮分发完成，重置偏移量从头开始
                    if current_offset >= total_tasks:
                        current_offset = 0

                    # 计算本轮次可分发的任务块
                    chunk_size = node_count * task_limit
                    tasks_for_this_round = task.task_list[current_offset : current_offset + chunk_size]

                    # 更新下一次任务的起始偏移量
                    self._task_offsets[task_key] = current_offset + len(tasks_for_this_round)
                    
                    if not tasks_for_this_round:
                        continue
                    
                    # 将本轮次的任务块轮询分配给可用的节点
                    for i in range(node_count):
                        split_task_list = tasks_for_this_round[i::node_count]
                        if split_task_list: # 避免分配空任务
                            node_task_list.append(DistributeTaskItem(exchange_node[i]["name"],task.exchange,task.product,split_task_list))

        # 根据node_name进行分组
        return self.group_by_node(node_task_list)

    def group_by_node(self,node_task_list:List[DistributeTaskItem]) -> Dict[str,List[ExchangeTaskItem]]:
        if not node_task_list:
            return {}

        temp_grouped_dist_items: Dict[str, List[DistributeTaskItem]] = defaultdict(list)
        for dist_item in node_task_list:
            temp_grouped_dist_items[dist_item.node_name].append(dist_item)

        final_result: Dict[str, List[ExchangeTaskItem]] = {}
        for node_name, list_of_dist_items in temp_grouped_dist_items.items():
            assigned_tasks_for_node: List[ExchangeTaskItem] = []
            for d_item in list_of_dist_items:
                assigned_tasks_for_node.append(ExchangeTaskItem(d_item.exchange,d_item.product,d_item.task_list))
            
            final_result[node_name] = assigned_tasks_for_node
            
        return final_result
    
    async def _task_distribution_loop(self) -> None:
        """后台任务分发循环。"""
        self.logger.info("任务分发循环已启动。")
        while not self._shutdown_event.is_set(): # 只要未收到停止信号就继续循环
            try:
                tasks_by_node: Dict[str, List[DistributeTaskItem]] = self.split_task()

                if not tasks_by_node:
                    self.logger.debug("本轮任务分发：没有需要分发的任务。")
                else:
                    send_coroutines = []
                    for node_name, tasks_for_node in tasks_by_node.items():
                        node_info_item: Optional[NodeInfoItem] = self.node_manager.get_node(node_name)
                        
                        if node_info_item and node_info_item.ws is not None and not node_info_item.ws.closed:
                            payload_list = [task.to_dict() for task in tasks_for_node]
                            message_to_send = {
                                "action": "get_ticker_task",
                                "payload": {
                                    "data": payload_list,
                                    "timestamp": time.time(),
                                }
                            }
                            send_coroutines.append(
                                self._send_message_to_node(node_info_item.ws, message_to_send, node_name)
                            )
                        else:
                            self.logger.warning(f"节点 '{node_name}' 未找到，或其 WebSocket 连接不可用/已关闭。跳过此节点的任务分发。")
                    
                    if send_coroutines:
                        results = await asyncio.gather(*send_coroutines, return_exceptions=True)
                        for res in results:
                            if isinstance(res, Exception):
                                self.logger.error(f"批量发送任务时发生错误: {res}")
                
                # 等待1秒，然后进行下一轮任务分发
                await asyncio.sleep(self.distribution_frequency)

            except asyncio.CancelledError:
                self.logger.info("任务分发循环已被取消。")
                break
            except Exception as e:
                self.logger.error(f"任务分发循环中发生意外错误: {e}", exc_info=True)
                await asyncio.sleep(self.retry_task_interval) 
        self.logger.info("任务分发循环已结束。")

    async def _send_message_to_node(self, ws: web.WebSocketResponse, message: Dict, node_name: str) -> None:
        """辅助函数：向节点的WebSocket发送JSON消息。"""
        try:
            await ws.send_json(message)
        except Exception as e:
            self.logger.error(f"向节点 '{node_name}' 发送消息失败: {e}", exc_info=True)
            raise


        


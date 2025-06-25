from abc import ABC, abstractmethod
from typing import Dict, List, Any ,Optional
from model import NodeInfoItem
import asyncio
import time
from tool.common import write_yaml_file
from aiohttp import web
from logging import Logger
# 这里定义的是对外部的接口
class INodeManager(ABC):
    @abstractmethod
    def register_node_details(self,node_name:str,node_ip:str,node_port:int,exchanges:list,ws:web.WebSocketResponse):
        pass

    @abstractmethod
    def update_node_heartbeat(self,node_name:str):
        pass
    
    @abstractmethod
    def unregister_node(self,node_name:str):
        pass

    @abstractmethod
    def get_node_list(self) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_alive_node_list(self) -> List[Dict[str, Any]]:
        pass
    
    @abstractmethod
    def get_node(self,node_name:str) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def close_all_connections_and_clear(self):
        pass

    @abstractmethod
    def start(self):
        pass

    @abstractmethod
    def stop(self):
        pass
    
class NodeManager(INodeManager):
    def __init__(self,
        logger:Logger,
        node_list:list,
        node_save_path:str):
        # 节点实例
        self.nodes: Dict[str, NodeInfoItem] = {}
        self._lock = asyncio.Lock()
        # 日志
        self.logger = logger
        # 节点列表
        self.node_list = node_list

        # 节点保存路径
        self.node_save_path = node_save_path

        # 监听子节点是否长时间断开
        self.listen_node_task = None
        # 每一分钟检查一次
        self.check_interval = 60
        # 节点断开时间
        self._node_disconnect_time: Dict[str, float] = {}

    async def start(self):
        if self.listen_node_task is None:
            self.listen_node_task = asyncio.create_task(self._listen_node_task())
            self.logger.info("节点监控任务已启动。")

    async def stop(self):
        if self.listen_node_task:
            self.listen_node_task.cancel()
            try:
                await self.listen_node_task
            except asyncio.CancelledError:
                self.logger.info("节点监控任务已成功取消。")
            self.listen_node_task = None
        await self.close_all_connections_and_clear()

    async def _listen_node_task(self):
        # node_list是全量节点列表，监听nodes中是否长时间没有node_list中的节点，如果超过10分钟，则报错
        while True:
            await asyncio.sleep(self.check_interval)
            current_time = time.time()
            configured_node_names = {node.get('node_name') for node in self.node_list}

            async with self._lock:
                connected_node_names = set()
                # 检查心跳超时的节点
                for node_name, node_info in list(self.nodes.items()):
                    # 3分钟无心跳则认为节点失联
                    if current_time - node_info.last_heartbeat > 180:
                        self.logger.warning(f"节点 '{node_name}' 心跳超时，关闭其连接。")
                        if node_info.ws and not node_info.ws.closed:
                            await node_info.ws.close(code=1001, message=b'Heartbeat timeout')
                        self.nodes.pop(node_name)
                    else:
                        connected_node_names.add(node_name)

            # 检查所有配置的节点，哪些处于断开状态
            for node_name in configured_node_names:
                if node_name in connected_node_names:
                    # 节点已连接，如果之前是断开状态，则移除标记
                    if node_name in self._node_disconnect_time:
                        del self._node_disconnect_time[node_name]
                        self.logger.info(f"节点 '{node_name}' 已重新连接。")
                else:
                    # 节点未连接
                    if node_name not in self._node_disconnect_time:
                        # 首次发现节点未连接
                        self.logger.warning(f"配置的节点 '{node_name}' 当前未连接。")
                        self._node_disconnect_time[node_name] = current_time
                    else:
                        # 节点持续未连接，检查是否超过10分钟
                        disconnect_duration = current_time - self._node_disconnect_time[node_name]
                        if disconnect_duration > 60 * 5: # 5分钟
                            self.logger.error(f"节点 '{node_name}' 未连接已超过5分钟（{int(disconnect_duration)}秒）。")


    async def register_node_details(self, node_name: str, node_ip: str, node_port: int, ws: web.WebSocketResponse):
        async with self._lock:
            current_time = time.time()
            if node_name in self.nodes:
                # 节点已存在，可能是重新连接或信息更新
                existing_node_info = self.nodes[node_name]
                self.logger.info(f"节点 '{node_name}' 重新注册或更新连接。")
                # 关闭旧的 WebSocket 连接（如果存在且不同）
                if existing_node_info.ws is not None and existing_node_info.ws != ws and not existing_node_info.ws.closed:
                    self.logger.warning(f"关闭节点 '{node_name}' 的旧 WebSocket 连接。")
                    await existing_node_info.ws.close(code=1008, message=b'Replaced by new connection')
                existing_node_info.update_connection(ws) # 更新 WebSocket 和心跳
                existing_node_info.update_details(node_ip=node_ip, node_port=node_port) # 更新IP和端口（如果改变）
                existing_node_info.registered_at = current_time # 可以选择更新注册时间为最近一次连接时间
            else:
                # 新节点注册
                self.logger.info(f"新节点 '{node_name}' 注册。")

                # 获取节点支持的交易所
                exchanges = self.distribute_node(node_name)

                node_info = NodeInfoItem(
                    node_name=node_name,
                    node_ip=node_ip,
                    node_port=node_port,
                    exchanges=exchanges,
                    last_heartbeat=current_time,
                    ws=ws,
                    registered_at=current_time
                )
                self.nodes[node_name] = node_info
                self.save_nodes_to_yaml()

    async def unregister_node(self, node_name: str):
        async with self._lock:
            node_info = self.nodes.pop(node_name, None)
            if node_info:
                self.logger.info(f"节点 '{node_name}' 已注销。")
                if node_info.ws is not None and not node_info.ws.closed:
                    await node_info.ws.close(code=1000, message=b'Node unregistered')
            else:
                self.logger.debug(f"尝试注销节点 '{node_name}'，但未找到该节点。")
            self.save_nodes_to_yaml()

    def update_node_heartbeat(self, node_name: str):
        node_info = self.nodes.get(node_name)
        if node_info:
            node_info.update_heartbeat()
        else:
            self.logger.warning(f"尝试为未注册的节点 '{node_name}' 更新心跳。该节点应重新注册。")

    def get_node_list(self) -> List[Dict[str, Any]]:
        node_list_data = []
        current_nodes_snapshot = list(self.nodes.values())
        for node_info in current_nodes_snapshot:
            node_list_data.append(node_info.to_dict())
        return node_list_data

    def get_alive_node_list(self) -> List[Dict[str, Any]]:
        # 返回ws不为空且未关闭的节点
        node_list_data = []
        current_nodes_snapshot = list(self.nodes.values())
        for node_info in current_nodes_snapshot:
            if node_info.ws is not None and not node_info.ws.closed:
                node_list_data.append(node_info.to_dict())
        return node_list_data

    def get_node(self, node_name: str) -> Optional[Dict[str, Any]]:
        node_info = self.nodes.get(node_name) # 无锁获取
        if node_info:
            return node_info
        return None

    def save_nodes_to_yaml(self):
        write_yaml_file(self.get_node_list(), output_path=self.node_save_path)

    async def close_all_connections_and_clear(self):
        async with self._lock:
            self.logger.info("正在关闭所有节点连接并清理节点列表...")
            for node_name, node_info in list(self.nodes.items()):
                if node_info.ws is not None and not node_info.ws.closed:
                    self.logger.info(f"正在关闭节点 '{node_name}' 的 WebSocket 连接（管理器关闭）。")
                    await node_info.ws.close(code=1001, message=b'Server shutdown or manager cleanup')
            self.nodes.clear()
            self.logger.info("所有节点连接已关闭，节点列表已清空。")


    def distribute_node(self,node_name:str):
        for node in self.node_list:
            if node.get('node_name') == node_name:
                return node.get('exchanges',[])
        return []
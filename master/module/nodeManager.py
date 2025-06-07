from abc import ABC, abstractmethod
from typing import Dict, List, Any ,Optional
from model import NodeInfoItem
import asyncio
import time
from tool.common import write_yaml_file
from aiohttp import web
from tool.logger import Logger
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

                # 注意：exchanges 默认为空列表，因为 NodeWork 的注册消息不包含它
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
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod
import asyncio
from aiohttp import web, WSMsgType
import json
import time
from globalVar import LOGGER
# 节点信息
class NodeInfoItem:
    def __init__(self, node_name: str, node_ip: str, node_port: int, exchanges: list,last_heartbeat:int,ws:web.WebSocketResponse,registered_at:int):
        self.node_name: str = node_name
        self.node_ip: str = node_ip
        self.node_port: int = node_port
        self.exchanges: list = exchanges
        self.ws: web.WebSocketResponse = ws
        self.last_heartbeat: int = last_heartbeat
        self.registered_at: int = registered_at

    def update_connection(self, ws: web.WebSocketResponse):
        self.ws = ws
        self.last_heartbeat = time.time()

    def update_details(self, node_ip: str, node_port: int):
        self.node_ip = node_ip
        self.node_port = node_port

    def to_dict(self) -> Dict[str, Any]:
        """返回节点的字典表示形式，不包含 WebSocket 对象，并增加连接状态。"""
        return {
            "name": self.node_name,
            "ip": self.node_ip,
            "port": self.node_port,
            "last_heartbeat": self.last_heartbeat,
            "registered_at": self.registered_at,
            "exchanges": self.exchanges,
            "is_connected": self.ws and not self.ws.closed,
        }

    def update_heartbeat(self):
        """更新心跳时间为当前时间"""
        self.last_heartbeat = time.time()

    def update_connection(self, ws: web.WebSocketResponse):
        """更新节点的 WebSocket 连接对象"""
        self.ws = ws
        # 当连接更新时，也视为一次活动，可以更新心跳
        self.update_heartbeat()

    def update_details(self, node_ip: Optional[str] = None, node_port: Optional[int] = None, exchanges: Optional[List[str]] = None):
        """更新节点的 IP, Port 或交易所列表 (通常由管理员操作或节点更新消息触发)"""
        if node_ip is not None:
            self.node_ip = node_ip
        if node_port is not None:
            self.node_port = node_port
        if exchanges is not None:
            self.exchanges = exchanges



class IMaster(ABC):
    @abstractmethod
    async def start(self):
        """启动 Master 服务"""
        pass

    @abstractmethod
    async def stop(self):
        """停止 Master 服务"""
        pass

    @abstractmethod
    async def register_node_details(self, node_name: str, node_ip: str, node_port: int, ws: web.WebSocketResponse):
        """
        注册节点的详细信息，包括其实际的 WebSocket 连接。
        """
        pass
    
    @abstractmethod
    async def unregister_node(self, node_name: str):
        """
        根据节点名称注销节点。
        """
        pass

    @abstractmethod
    def update_node_heartbeat(self, node_name: str):
        """更新节点的最后心跳时间"""
        pass

    @abstractmethod
    def get_node_list(self) -> List[Dict[str, Any]]:
        """获取当前所有已注册节点的列表（不包含 WebSocket 对象）"""
        pass
    
    @abstractmethod
    def get_node(self, node_name: str) -> Optional[Dict[str, Any]]:
        """根据节点名称获取特定节点的信息（不包含 WebSocket 对象）"""
        pass
    
    @abstractmethod
    def get_alive_node_list(self) -> List[Dict[str, Any]]:
        """获取当前所有已注册且活跃的节点列表（不包含 WebSocket 对象）"""
        pass

    @abstractmethod
    def reload_config(self):
        """重新加载配置，例如从 YAML 文件加载节点信息"""
        pass

    @abstractmethod
    def save_nodes_to_yaml(self):
        """将当前节点列表（通常是管理员配置的节点）保存到 YAML 文件"""
        pass

    @abstractmethod
    def load_nodes_from_yaml(self):
        """从 YAML 文件加载节点配置"""
        pass


class Master(IMaster):
    def __init__(self,host:str = "0.0.0.0",port:int = 8080):
        self.host = host
        self.port = port
        # 节点实例
        self.nodes: Dict[str, NodeInfoItem] = {}

        self.app = web.Application()
        self.app.router.add_get('/node_comm', self.websocket_handler)
        self._runner: Optional[web.AppRunner] = None
        self._site: Optional[web.TCPSite] = None
        # 节点的线程安全
        self._lock = asyncio.Lock()

    async def websocket_handler(self, request: web.Request) -> web.WebSocketResponse:
        """
        处理节点的WebSocket连接
        """
        ws = web.WebSocketResponse(heartbeat=30.0) 
        await ws.prepare(request)
        LOGGER.info(f"WebSocket 连接已建立，来自 {request.remote}")
        node_name_for_this_connection: Optional[str] = None

        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                        action = data.get("action")
                        if action == "register":
                            details = data.get("node_details")
                            if details and "name" in details and "ip" in details and "port" in details:
                                node_name = details["name"]
                                node_ip = details["ip"]
                                node_port = details["port"]
                                node_exchanges = details.get("exchanges", [])
                                
                                if node_name_for_this_connection and node_name_for_this_connection != node_name:
                                    LOGGER.warning(f"来自 {request.remote} 的 WebSocket 重新注册为 '{node_name}' (原为 '{node_name_for_this_connection}'). 正在注销旧名称。")
                                    # 注销节点
                                    await self.unregister_node(node_name_for_this_connection)
                                
                                node_name_for_this_connection = node_name

                                # 注册节点
                                await self.register_node_details(node_name, node_ip, node_port, node_exchanges, ws)
                                # 发送注册成功消息
                                await ws.send_json({
                                    "status": "registration_ack",
                                    "node_name": node_name,
                                    "message": f"节点 {node_name} 注册成功。",
                                    "details": details
                                })
                                LOGGER.info(f"节点 '{node_name}' 注册成功, 注册信息: {details}")
                            else:
                                await ws.send_json({"status": "error", "message": "无效的注册详情。"})
                                LOGGER.warning(f"来自 {request.remote} 的无效注册信息: {data}")

                        elif action == "heartbeat":
                            print("心跳")

                            node_name = data.get("node_name")
                            if node_name:
                                # 更新节点心跳
                                self.update_node_heartbeat(node_name)
                            else:
                                await ws.send_json({"status": "error", "message": "心跳消息中缺少节点名称。"})
                                LOGGER.error(f"来自 {request.remote} 的心跳缺少 node_name: {data}")
                        else:
                            LOGGER.error(f"来自 {request.remote} 的未知操作 '{action}': {data}")
                            await ws.send_json({"status": "error", "message": f"未知操作: {action}"})

                    except json.JSONDecodeError:
                        LOGGER.error(f"从 {request.remote} 收到无效的 JSON: {msg.data}")
                        await ws.send_json({"status": "error", "message": "无效的 JSON 格式。"})
                    except Exception as e:
                        LOGGER.error(f"处理来自 {request.remote} 的消息时出错: {e}", exc_info=True)
                        await ws.send_json({"status": "error", "message": f"服务器错误: {str(e)}"})
                
                elif msg.type == WSMsgType.ERROR:
                    LOGGER.error(f"{request.remote} 的 WebSocket 连接错误: {ws.exception()}")
                elif msg.type == WSMsgType.CLOSED:
                    LOGGER.info(f"来自 {request.remote} 的 WebSocket 连接已关闭 (节点: {node_name_for_this_connection})")
        
        except Exception as e:
            LOGGER.error(f"WebSocket 处理器为 {request.remote} (节点: {node_name_for_this_connection}) 发生未处理的异常: {e}", exc_info=True)
        finally:
            if node_name_for_this_connection:
                LOGGER.info(f"正在为节点 '{node_name_for_this_connection}' (来自 {request.remote}) 清理连接。")
                # 注销节点
                await self.unregister_node(node_name_for_this_connection)
            else:
                LOGGER.info(f"来自 {request.remote} 的 WebSocket 连接在完全注册前关闭。")
            if not ws.closed:
                await ws.close()
        return ws


    async def start(self):
        self._runner = web.AppRunner(self.app)
        await self._runner.setup()
        self._site = web.TCPSite(self._runner, self.host, self.port)
        await self._site.start()
        LOGGER.info(f"Master 服务已启动于 http://{self.host}:{self.port}")
        LOGGER.info(f"WebSocket 服务可用地址 ws://{self.host}:{self.port}/node_comm")

    async def stop(self):
        LOGGER.info("正在停止 Master 服务...")
        async with self._lock:
            for node_name, node_info in list(self.nodes.items()):
                if node_info.ws and not node_info.ws.closed:
                    LOGGER.info(f"正在关闭节点 '{node_name}' 的 WebSocket 连接（服务器关闭）。")
                    await node_info.ws.close(code=1001, message=b'Server shutdown')
            self.nodes.clear()

        if self._site:
            await self._site.stop()
        if self._runner:
            await self._runner.cleanup()
        LOGGER.info("Master 服务已停止。")

    async def register_node_details(self, node_name: str, node_ip: str, node_port: int, exchanges: list, ws: web.WebSocketResponse):
        async with self._lock:
            current_time = time.time()
            if node_name in self.nodes:
                # 节点已存在，可能是重新连接或信息更新
                existing_node_info = self.nodes[node_name]
                LOGGER.info(f"节点 '{node_name}' 重新注册或更新连接。")
                # 关闭旧的 WebSocket 连接（如果存在且不同）
                if existing_node_info.ws and existing_node_info.ws != ws and not existing_node_info.ws.closed:
                    LOGGER.warning(f"关闭节点 '{node_name}' 的旧 WebSocket 连接。")
                    await existing_node_info.ws.close(code=1008, message=b'Replaced by new connection')
                existing_node_info.update_connection(ws) # 更新 WebSocket 和心跳
                existing_node_info.update_details(node_ip=node_ip, node_port=node_port) # 更新IP和端口（如果改变）
                existing_node_info.registered_at = current_time # 可以选择更新注册时间为最近一次连接时间
            else:
                # 新节点注册
                LOGGER.info(f"新节点 '{node_name}' 注册。")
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

    async def unregister_node(self, node_name: str):
        async with self._lock:
            node_info = self.nodes.pop(node_name, None)
            if node_info:
                LOGGER.info(f"节点 '{node_name}' 已注销。")
                if node_info.ws and not node_info.ws.closed:
                    await node_info.ws.close(code=1000, message=b'Node unregistered')
            else:
                LOGGER.debug(f"尝试注销节点 '{node_name}'，但未找到该节点。")

    def update_node_heartbeat(self, node_name: str):
        node_info = self.nodes.get(node_name)
        if node_info:
            node_info.update_heartbeat()
        else:
            LOGGER.warning(f"尝试为未注册的节点 '{node_name}' 更新心跳。该节点应重新注册。")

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
            if node_info.ws and not node_info.ws.closed:
                node_list_data.append(node_info.to_dict())
        return node_list_data
    
    def get_node(self, node_name: str) -> Optional[Dict[str, Any]]:
        node_info = self.nodes.get(node_name) # 无锁获取
        if node_info:
            return node_info.to_dict()
        return None
    
    def reload_config(self):
        LOGGER.info("重新加载配置 (功能待实现)。")
        self.load_nodes_from_yaml()

    def save_nodes_to_yaml(self):
        LOGGER.info("保存节点列表到 YAML (功能待实现)。")


    def load_nodes_from_yaml(self):
        LOGGER.info("从 YAML 加载节点列表 (功能待实现)。")
 


    

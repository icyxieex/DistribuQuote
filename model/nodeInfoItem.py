from typing import Dict, Any, Optional, List
from aiohttp import web
import time

# 节点信息
class NodeInfoItem:
    def __init__(self, node_name: str, node_ip: str, node_port: int, exchanges: list,last_heartbeat:int,ws:web.WebSocketResponse,registered_at:int):
        self.node_name: str = node_name
        self.node_ip: str = node_ip
        self.node_port: int = node_port
        self.exchanges: list = exchanges
        self.ws: Optional[web.WebSocketResponse] = ws
        self.last_heartbeat: int = last_heartbeat
        self.registered_at: int = registered_at

    def update_connection(self, ws: web.WebSocketResponse):
        self.ws = ws
        self.last_heartbeat = time.time()

    def update_details(self, node_ip: str, node_port: int, exchanges:list):
        self.node_ip = node_ip
        self.node_port = node_port
        self.exchanges = exchanges

    def to_dict(self) -> Dict[str, Any]:
        """返回节点的字典表示形式，不包含 WebSocket 对象，并增加连接状态。"""
        return {
            "name": self.node_name,
            "ip": self.node_ip,
            "port": self.node_port,
            "last_heartbeat": self.last_heartbeat,
            "registered_at": self.registered_at,
            "exchanges": self.exchanges,
            "is_connected": self.ws is not None and not self.ws.closed,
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


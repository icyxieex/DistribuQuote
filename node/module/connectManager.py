from abc import ABC, abstractmethod
import asyncio
import aiohttp
import time
import json
from typing import Optional
from tool.logger import Logger
from model.message_type import RegisterMessage, HeartbeatMessage
from .exchangeManager import IExchangeManager
from typing import Callable

# 与主节点的连接管理器，这里只负责维护与主节点的连接
class IConnectManager(ABC):
    @abstractmethod
    async def start(self) -> bool:
        """启动自动重连"""
        pass

    @abstractmethod
    async def stop(self):
        """停止自动重连"""
        pass

    @abstractmethod
    def get_websocket(self) -> aiohttp.ClientWebSocketResponse:
        """获取WebSocket连接"""
        pass

    def register_connect_hook(self,name:str,hook:Callable):
        """websocket连接成功后的钩子函数"""
        pass

    def register_disconnect_hook(self,name:str,hook:Callable):
        """websocket连接断开后的钩子函数"""
        pass

    

class ConnectManager(IConnectManager):
    def __init__(self, 
                 exchange_manager: IExchangeManager,
                 logger: Logger,
                 node_name: str,
                 node_ip: str,
                 node_port: int,
                 master_websocket_url: str,
                 retry_register_interval: int,
                 send_heartbeat_interval: int,
                 ):
        
        # 连接
        self.master_websocket_url: str = master_websocket_url
        self._aiohttp_session: Optional[aiohttp.ClientSession] = None
        self._websocket_connection: Optional[aiohttp.ClientWebSocketResponse] = None
        # 重试机制
        self.retry_register_interval: int = retry_register_interval
        self.send_heartbeat_interval: int = send_heartbeat_interval
        self._is_registered: bool = False

         # 用于保护连接和注册过程
        self._lock = asyncio.Lock()
        # 连接管理任务
        self._connection_manager_task: Optional[asyncio.Task] = None

        # 钩子函数
        self.connect_hook_list: list[dict[str,Callable]] = []
        self.disconnect_hook_list: list[dict[str,Callable]] = []

    # 对外接口
    def register_connect_hook(self,name:str,hook:Callable):
        self.connect_hook_list.append({"name":name,"hook":hook})
    
    def register_disconnect_hook(self,name:str,hook:Callable):
        self.disconnect_hook_list.append({"name":name,"hook":hook})

    async def _get_session(self) -> aiohttp.ClientSession:
        """确保 aiohttp ClientSession 存在且未关闭"""
        if self._aiohttp_session is None or self._aiohttp_session.closed:
            self._aiohttp_session = aiohttp.ClientSession()
        return self._aiohttp_session
    
    # 建立连接
    async def _ensure_connection(self) -> bool:
        async with self._lock:
            if self._websocket_connection and not self._websocket_connection.closed:
                return True
            
            session = await self._get_session()
            try:
                self._websocket_connection = await session.ws_connect(
                    self.master_websocket_url,
                    heartbeat=self.send_heartbeat_interval
                )
                self._is_registered = False
                return True
            except asyncio.TimeoutError:
                self.logger.error(f"Node '{self.node_name}': 连接到主节点超时 {self.master_websocket_url}")
            except aiohttp.ClientError as e:
                self.logger.error(f"Node '{self.node_name}': 连接到主节点失败 {self.master_websocket_url}: {e}")
            except Exception as e:
                 self.logger.error(f"Node '{self.node_name}': 连接时发生未知错误 {self.master_websocket_url}: {e}")
            
            # 确保关闭
            if self._websocket_connection and not self._websocket_connection.closed: # 确保关闭
                await self._websocket_connection.close()
            self._websocket_connection = None
            self._is_registered = False
            return False

    
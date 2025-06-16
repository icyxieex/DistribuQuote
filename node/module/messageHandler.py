from abc import ABC, abstractmethod
import json
import asyncio
from typing import Optional, Callable, Any, Dict
import aiohttp
from tool.logger import Logger
from model.message_type import RegisterMessage, HeartbeatMessage, TickerTaskMessage


class IMessageHandler(ABC):
    @abstractmethod
    def set_connection(self, connection: aiohttp.ClientWebSocketResponse):
        pass

    @abstractmethod
    def register_callback(self, action: str, callback: Callable):
        pass

    @abstractmethod
    async def send_message(self, message: Any) -> bool:
        pass

    @abstractmethod
    async def handle_message(self, message_data: str):
        pass

    @abstractmethod
    async def listen_for_messages(self):
        pass


class MessageHandler(IMessageHandler):
    def __init__(self, logger: Logger):
        self.logger = logger
        self._websocket_connection: Optional[aiohttp.ClientWebSocketResponse] = None
        self._message_callbacks: Dict[str, Callable] = {}

    def set_connection(self, connection: aiohttp.ClientWebSocketResponse):
        self._websocket_connection = connection

    def register_callback(self, action: str, callback: Callable):
        self._message_callbacks[action] = callback

    async def send_message(self, message: Any) -> bool:
        if not self._websocket_connection or self._websocket_connection.closed:
            self.logger.error("无法发送消息：WebSocket连接不存在或已关闭")
            return False
        
        try:
            await self._websocket_connection.send_json(message.__dict__)
            return True
        except Exception as e:
            self.logger.error(f"发送消息时出错: {e}")
            return False

    async def handle_message(self, message_data: str):
        try:
            data = json.loads(message_data)
            action = data.get("action")
            
            if action in self._message_callbacks:
                await self._message_callbacks[action](data)
            else:
                self.logger.warning(f"未知的消息类型: {action}")
                
        except json.JSONDecodeError:
            self.logger.error(f"解析消息失败 (非JSON): {message_data}")
        except Exception as e:
            self.logger.error(f"处理消息时出错: {e}")

    async def listen_for_messages(self):
        if not self._websocket_connection or self._websocket_connection.closed:
            self.logger.warning("监听消息时WebSocket连接无效")
            return

        try:
            while True:
                if not self._websocket_connection or self._websocket_connection.closed:
                    break

                msg = await self._websocket_connection.receive()
                
                if msg.type == aiohttp.WSMsgType.TEXT:
                    await self.handle_message(msg.data)
                elif msg.type == aiohttp.WSMsgType.CLOSED:
                    self.logger.info("WebSocket连接已关闭")
                    break
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    self.logger.error(f"WebSocket错误: {self._websocket_connection.exception()}")
                    break
                
        except asyncio.CancelledError:
            self.logger.info("消息监听任务被取消")
        except Exception as e:
            self.logger.error(f"监听消息时发生错误: {e}")
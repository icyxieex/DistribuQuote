# 子节点的控制器
import asyncio
import aiohttp 
import time
import json
from abc import ABC, abstractmethod
from typing import Dict, List, Optional 
from globalVar import LOGGER
from exchange.IExchange import IExchange
from model.distTickItem import DistributeTickerItem
from datetime import datetime, timezone, timedelta


class INodeWork(ABC):
    @abstractmethod
    def registerExchange(self,name:str,exchange:IExchange):
        """
        注册交易所
        """
        pass

    @abstractmethod
    async def distributeTicker(self,taskList:DistributeTickerItem):
        """
        分发ticker任务到注册的交易所
        """
        pass 

    @abstractmethod
    async def registerToMaster(self):
        """
        注册到主节点
        """
        pass

    @abstractmethod
    async def sendHeartbeat(self):
        """
        发送心跳
        """
        pass


class NodeWork(INodeWork):
    def __init__(self, node_name: str, node_ip: str, node_port: int, master_ip: str, master_port: int):
        self.exchanges: Dict[str, IExchange] = {}
        self.node_name: str = node_name
        self.node_ip: str = node_ip
        self.node_port: int = node_port
        
        self.master_ip: str = master_ip
        self.master_port: int = master_port
        self.master_websocket_url: str = f"ws://{master_ip}:{master_port}/node_comms" # 假设的端点

        # 主节点连接
        self._aiohttp_session: Optional[aiohttp.ClientSession] = None
        self._websocket_connection: Optional[aiohttp.ClientWebSocketResponse] = None

        self._is_registered: bool = False
        self._lock = asyncio.Lock() # 用于保护连接和注册过程
        self._heartbeat_task: Optional[asyncio.Task] = None

    def registerExchange(self, name: str, exchange: IExchange):
        self.exchanges[name] = exchange

    async def distributeTicker(self,timestamp:int, taskList: List[DistributeTickerItem]):
        if not self.exchanges:
            return

        if not taskList:
            return
        
        loop = asyncio.get_running_loop()
        all_exchange_tasks = []

        for item in taskList:
            for ex_name, ex_instance in self.exchanges.items():
                # 异步函数
                if asyncio.iscoroutinefunction(ex_instance.process_ticker_item):
                    all_exchange_tasks.append(
                        asyncio.create_task(self._process_item_async(ex_instance, timestamp, item, ex_name))
                    )
                # 同步函数
                else:
                    all_exchange_tasks.append(
                        loop.run_in_executor(None, self._process_item_sync, ex_instance, timestamp, item, ex_name)
                    )
        
        if all_exchange_tasks:
            results = await asyncio.gather(*all_exchange_tasks, return_exceptions=True)


            timestamp_s = timestamp / 1000
            beijing_time = datetime.fromtimestamp(timestamp_s, timezone(timedelta(hours=8)))
            LOGGER.info(f"Node '{self.node_name}, {self.node_ip}, {self.node_port}': 北京时间: {beijing_time}批次抓取数据完成")


    async def registerToMaster(self) -> bool:
        if not await self._ensure_connection():
            LOGGER.error(f"Node '{self.node_name}|{self.node_ip}': 无法注册，未能连接到主节点。")
            return False

        async with self._lock:
            if self._is_registered:
                LOGGER.info(f"Node '{self.node_name}|{self.node_ip}': 已注册到主节点。")
                return True

            payload = {
                "action": "register",
                "node_details": {
                    "name": self.node_name,
                    "ip": self.node_ip,
                    "port": self.node_port 
                }
            }
            try:
                LOGGER.info(f"Node '{self.node_name}': 正在发送注册信息到主节点: {json.dumps(payload)}")
                await self._websocket_connection.send_json(payload)
                
                response_msg = await asyncio.wait_for(self._websocket_connection.receive(), timeout=10.0)
                if response_msg.type == aiohttp.WSMsgType.TEXT:
                    response_data = json.loads(response_msg.data)
                    if response_data.get("status") == "registration_ack" and response_data.get("node_name") == self.node_name:
                        LOGGER.info(f"Node '{self.node_name}': 主节点确认注册。")
                        self._is_registered = True
                        # 开始心跳任务
                        if self._heartbeat_task is None or self._heartbeat_task.done():
                            self._heartbeat_task = asyncio.create_task(self._periodic_heartbeat())
                        return True
                    else:
                        LOGGER.error(f"Node '{self.node_name}': 主节点注册失败或响应无效: {response_data}")
                        self._is_registered = False
                        return False
                elif response_msg.type == aiohttp.WSMsgType.ERROR:
                    LOGGER.error(f"Node '{self.node_name}': 注册时WebSocket连接错误: {self._websocket_connection.exception()}")
                    await self.close_connection()
                    return False
                else:
                    LOGGER.warning(f"Node '{self.node_name}': 注册时收到非文本消息: {response_msg.type}")
                    await self.close_connection()
                    return False


            except asyncio.TimeoutError:
                LOGGER.error(f"Node '{self.node_name}': 等待注册响应超时。")
                await self.close_connection()
                return False
            except (aiohttp.ClientError, json.JSONDecodeError, Exception) as e:
                LOGGER.error(f"Node '{self.node_name}': 注册过程中发生错误: {e}")
                await self.close_connection()
                return False


    async def sendHeartbeat(self) -> bool:
        if not self._is_registered:
            LOGGER.warning(f"Node '{self.node_name}': 未注册，不发送心跳。")
            return False
        
        if not (self._websocket_connection and not self._websocket_connection.closed):
             LOGGER.error(f"Node '{self.node_name}': 心跳失败，与主节点无有效连接。")
             return False
        
        payload = {
            "action": "heartbeat",
            "node_name": self.node_name,
            "timestamp": time.time()
        }
        try:
            LOGGER.debug(f"Node '{self.node_name}': 正在发送心跳到主节点: {json.dumps(payload)}")
            await self._websocket_connection.send_json(payload)
            return True
        except (aiohttp.ClientError, Exception) as e:
            LOGGER.error(f"Node '{self.node_name}': 发送心跳时出错: {e}")
            await self.close_connection()
            return False

    async def _ensure_connection(self) -> bool:
        async with self._lock:
            if self._websocket_connection and not self._websocket_connection.closed:
                return True
            
            session = await self._get_session()
            try:
                self._websocket_connection = await session.ws_connect(
                    self.master_websocket_url, 
                    timeout=10.0,
                    heartbeat=30.0
                )
                LOGGER.info(f"Node '{self.node_name}': 成功连接到主节点。")
                self._is_registered = False
                # 监听主节点发送的任务
                asyncio.create_task(self._listen_to_master())
                return True
            except asyncio.TimeoutError:
                LOGGER.error(f"Node '{self.node_name}': 连接到主节点超时 {self.master_websocket_url}")
            except aiohttp.ClientError as e:
                LOGGER.error(f"Node '{self.node_name}': 连接到主节点失败 {self.master_websocket_url}: {e}")
            except Exception as e:
                 LOGGER.error(f"Node '{self.node_name}': 连接时发生未知错误 {self.master_websocket_url}: {e}")
            
            if self._websocket_connection and not self._websocket_connection.closed: # 确保关闭
                await self._websocket_connection.close()
            self._websocket_connection = None
            self._is_registered = False
            return False

    async def _periodic_heartbeat(self, interval_seconds: int = 30):
        """后台任务，定期发送心跳。"""
        while self._is_registered and self._websocket_connection and not self._websocket_connection.closed:
            await asyncio.sleep(interval_seconds)
            if self._is_registered and self._websocket_connection and not self._websocket_connection.closed:
                await self.sendHeartbeat()
            else:
                LOGGER.error(f"Node '{self.node_name}': 停止心跳，连接已关闭")
                break
        LOGGER.info(f"Node '{self.node_name}': 心跳任务结束")

    async def _get_session(self) -> aiohttp.ClientSession:
        """确保 aiohttp ClientSession 存在且未关闭"""
        if self._aiohttp_session is None or self._aiohttp_session.closed:
            self._aiohttp_session = aiohttp.ClientSession()
        return self._aiohttp_session
    
    async def close_connection(self):
        async with self._lock:
            if self._heartbeat_task and not self._heartbeat_task.done():
                self._heartbeat_task.cancel()
                try:
                    await self._heartbeat_task
                except asyncio.CancelledError:
                    LOGGER.info(f"正在关闭心跳任务")
                self._heartbeat_task = None

            if self._websocket_connection and not self._websocket_connection.closed:
                await self._websocket_connection.close()
            self._websocket_connection = None
            self._is_registered = False
            LOGGER.info(f"Node '{self.node_name}': WebSocket连接已关闭。")

        if self._aiohttp_session and not self._aiohttp_session.closed:
            await self._aiohttp_session.close()
            self._aiohttp_session = None
            LOGGER.info(f"Node '{self.node_name}': aiohttp ClientSession 已关闭。")

    async def _listen_to_master(self):
        """监听来自主节点的消息"""
        while self._is_registered and self._websocket_connection and not self._websocket_connection.closed:
            try:
                msg = await self._websocket_connection.receive()
                if msg.type == aiohttp.WSMsgType.TEXT:
                    LOGGER.debug(f"Node '{self.node_name}': 收到主节点消息: {msg.data}")
                    # 处理消息
                    await self._handle_master_message(msg.data)
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    LOGGER.error(f"Node '{self.node_name}': 主节点连接错误: {self._websocket_connection.exception()}")

            except Exception as e:
                LOGGER.error(f"Node '{self.node_name}': 监听主节点消息时发生错误: {e}")
                break

    # 异步处理
    async def _process_item_async(self, ex_instance: IExchange, timestamp:int, item: DistributeTickerItem, ex_name: str):
        try:
            return await ex_instance.process_ticker_item(timestamp,item)
        except Exception as e:
            LOGGER.error(f"Node '{self.node_name}': (Async) 分发任务 {item.symbol} 到交易所 '{ex_name}' 时出错: {e}")
            raise

    # 同步处理
    def _process_item_sync(self, ex_instance: IExchange, timestamp:int, item: DistributeTickerItem, ex_name: str):
        try:
            return ex_instance.process_ticker_item(timestamp,item)
        except Exception as e:
            LOGGER.error(f"Node '{self.node_name}': (Sync) 分发任务 {item.symbol} 到交易所 '{ex_name}' 时出错: {e}")
            raise


    



# 子节点的控制器
import asyncio
import aiohttp 
import time
import json
from abc import ABC, abstractmethod
from typing import Dict, List, Optional 
from logging import Logger
from exchange.IExchange import IExchange
from model import ExchangeTaskItem
from db.tempfile import TempFileInserter
from tool.notify import TgNotify
class INodeWork(ABC):
    @abstractmethod
    def register_exchange(self,name:str,exchange:IExchange):
        """
        注册交易所
        """
        pass

    @abstractmethod
    async def distribute_ticker(self,taskList:ExchangeTaskItem):
        """
        分发ticker任务到注册的交易所
        """
        pass 

    @abstractmethod
    async def register_to_master(self):
        """
        注册到主节点
        """
        pass

    @abstractmethod
    async def send_heartbeat(self):
        """
        发送心跳
        """
        pass

    @abstractmethod
    async def stop(self):
        """
        停止
        """
        pass

    @abstractmethod
    async def start(self):
        """
        启动
        """
        pass


class NodeWork(INodeWork):
    def __init__(self, 
                 node_ip: str,
                 node_name: str,
                 node_port: int,
                 master_ip: str,
                 master_port: int,
                 retry_register_interval: int,
                 send_heartbeat_interval: int,
                 connect_url: str,
                 temp_file_inserter: TempFileInserter,
                 logger:Logger,
                 tg_notify:TgNotify):
        # 配置
        self.retry_register_interval = retry_register_interval
        self.send_heartbeat_interval = send_heartbeat_interval
        self.connect_url = connect_url

        # 交易所和节点信息
        self.exchanges: Dict[str, IExchange] = {}
        self.node_name: str = node_name
        self.node_ip: str = node_ip
        self.node_port: int = node_port
        
        self.master_ip: str = master_ip
        self.master_port: int = master_port
        self.master_websocket_url: str = f"ws://{master_ip}:{master_port}{self.connect_url}"
        # 主节点连接
        self._aiohttp_session: Optional[aiohttp.ClientSession] = None
        self._websocket_connection: Optional[aiohttp.ClientWebSocketResponse] = None

        self._is_registered: bool = False
        self._lock = asyncio.Lock() # 用于保护连接和注册过程
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._listen_task: Optional[asyncio.Task] = None
        self._connection_manager_task: Optional[asyncio.Task] = None

        # 数据写入服务
        self.temp_file_inserter = temp_file_inserter
        self.data_inserter_task = None
        self.logger = logger

        # tg通知
        self.tg_notify = tg_notify

    def register_exchange(self, name: str, exchange: IExchange):
        self.exchanges[name] = exchange

    async def distribute_ticker(self,timestamp:float, taskList: List[ExchangeTaskItem]):
        if not self.exchanges:
            return

        if not taskList:
            return
        
        loop = asyncio.get_running_loop()
        all_exchange_tasks = []

        for item in taskList:
            for ex_name, ex_instance in self.exchanges.items():
                if item.exchange != ex_name:
                    continue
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
            results = await asyncio.gather(*all_exchange_tasks)
            
            all_data = []
            for result in results:
                if result is None:
                    continue
                for item in result:
                    if 0 in item or 'UNKNOWN' in item:
                        continue
                    all_data.append(item)

            if len(all_data) == 0:
                return
        
            loop.run_in_executor(None,self.temp_file_inserter.file_write,all_data,timestamp)
            for exchange_task in taskList:
                self.logger.info(f"Node '{self.node_name}': 写入数据 {exchange_task.to_dict()}")

    async def register_to_master(self) -> bool:
        if not self._websocket_connection or self._websocket_connection.closed:
            self.logger.error(f"Node '{self.node_name}|{self.node_ip}': 无法注册，WebSocket连接不存在或已关闭。")
            return False

        async with self._lock: 
            if self._is_registered:
                return True

            payload = {
                "action": "register",
                "node_details": {
                    "name": self.node_name,
                    "ip": self.node_ip,
                    "port": self.node_port,
                    "exchanges": list(self.exchanges.keys())
                }
            }
            try:
                await self._websocket_connection.send_json(payload)
                response_msg = await asyncio.wait_for(self._websocket_connection.receive(), timeout=10.0)
                if response_msg.type == aiohttp.WSMsgType.TEXT:
                    response_data = json.loads(response_msg.data)
                    if response_data.get("status") == "registration_ack" and response_data.get("node_name") == self.node_name:
                        self._is_registered = True
                        return True
                    else:
                        self.logger.error(f"Node '{self.node_name}': 主节点注册失败或响应无效: {response_data}")
                        return False 
                elif response_msg.type == aiohttp.WSMsgType.ERROR:
                    self.logger.error(f"Node '{self.node_name}': 注册时WebSocket连接错误: {self._websocket_connection.exception()}")
                    return False
                else:
                    self.logger.warning(f"Node '{self.node_name}': 注册时收到非文本消息: {response_msg.type}")
                    return False

            except asyncio.TimeoutError:
                self.logger.error(f"Node '{self.node_name}': 等待注册响应超时。")
                return False
            except (aiohttp.ClientError, json.JSONDecodeError, Exception) as e:
                self.logger.error(f"Node '{self.node_name}': 注册过程中发生错误: {e}")
                return False

    async def send_heartbeat(self) -> bool:
        if not self._is_registered:
            self.logger.warning(f"Node '{self.node_name}': 未注册，不发送心跳。")
            return False
        
        if not (self._websocket_connection and not self._websocket_connection.closed):
             self.logger.warning(f"Node '{self.node_name}': 心跳失败，与主节点无有效连接。")
             return False
        
        payload = {
            "action": "heartbeat",
            "node_name": self.node_name,
            "timestamp": time.time()
        }
        try:
            self.logger.debug(f"Node '{self.node_name}': 正在发送心跳到主节点: {json.dumps(payload)}")
            await self._websocket_connection.send_json(payload)
            return True
        except (aiohttp.ClientError, Exception) as e:
            self.logger.warning(f"Node '{self.node_name}': 发送心跳时出错: {e}")
            return False

    async def _ensure_connection(self) -> bool:
        async with self._lock:
            if self._websocket_connection and not self._websocket_connection.closed:
                return True

            # 取消监听任务
            if self._listen_task and not self._listen_task.done():
                self._listen_task.cancel()
                try: await self._listen_task
                except asyncio.CancelledError: pass
                self._listen_task = None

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
            
            if self._websocket_connection and not self._websocket_connection.closed: # 确保关闭
                await self._websocket_connection.close()
            self._websocket_connection = None
            self._is_registered = False
            return False

    async def _periodic_heartbeat(self):
        """后台任务，定期发送心跳。"""
        self.logger.info(f"Node '{self.node_name}': 启动心跳任务")
        try:
            while self._is_registered and self._websocket_connection and not self._websocket_connection.closed:
                await asyncio.sleep(self.send_heartbeat_interval)
                if self._is_registered and self._websocket_connection and not self._websocket_connection.closed:
                    if not await self.send_heartbeat():
                        self.logger.warning(f"Node '{self.node_name}': send_heartbeat失败，心跳任务将停止。")
                        break 
                else:
                    break
        except asyncio.CancelledError:
            self.logger.info(f"Node '{self.node_name}': 心跳任务被取消。")
        finally:
            self.logger.info(f"Node '{self.node_name}': 心跳任务结束。")

    async def _get_session(self) -> aiohttp.ClientSession:
        """确保 aiohttp ClientSession 存在且未关闭"""
        if self._aiohttp_session is None or self._aiohttp_session.closed:
            self._aiohttp_session = aiohttp.ClientSession()
        return self._aiohttp_session
    
    async def close_connection(self):
        async with self._lock:
            # 取消心跳任务
            if self._heartbeat_task and not self._heartbeat_task.done():
                self._heartbeat_task.cancel()
                try: await self._heartbeat_task
                except asyncio.CancelledError: self.logger.info(f"Node '{self.node_name}': 心跳任务在关闭连接时被取消。")
                self._heartbeat_task = None

            # 取消监听任务
            if self._listen_task and not self._listen_task.done():
                self._listen_task.cancel()
                try: await self._listen_task
                except asyncio.CancelledError: self.logger.info(f"Node '{self.node_name}': 监听任务在关闭连接时被取消。")
                self._listen_task = None

            # 取消数据写入任务
            if self.data_inserter_task and not self.data_inserter_task.done():
                self.data_inserter_task.cancel()
                try: await self.data_inserter_task
                except asyncio.CancelledError: self.logger.info(f"Node '{self.node_name}': 数据写入任务在关闭连接时被取消。")
                self.data_inserter_task = None

            # 关闭WebSocket连接
            if self._websocket_connection and not self._websocket_connection.closed:
                await self._websocket_connection.close()
                self.logger.info(f"Node '{self.node_name}': WebSocket连接已关闭。")
            self._websocket_connection = None
            self._is_registered = False 

        # 关闭aiohttp ClientSession
        if self._aiohttp_session and not self._aiohttp_session.closed:
            await self._aiohttp_session.close()
            self._aiohttp_session = None
            self.logger.info(f"Node '{self.node_name}': aiohttp ClientSession 已关闭。")

    async def _listen_to_master(self):
        if not (self._websocket_connection and not self._websocket_connection.closed):
            self.logger.warning(f"Node '{self.node_name}': _listen_to_master 启动时 WebSocket 连接无效。")
            return

        self.logger.info(f"Node '{self.node_name}': 启动监听任务")
        try:
            while True: 
                if not (self._websocket_connection and not self._websocket_connection.closed):
                    self.logger.info(f"Node '{self.node_name}': WebSocket 连接在监听循环中丢失。")
                    break 

                msg = await self._websocket_connection.receive()

                if msg is None: 
                    continue
                if msg.type == aiohttp.WSMsgType.TEXT:
                    await self._handle_master_message(msg.data) # Assume _handle_master_message exists
                elif msg.type == aiohttp.WSMsgType.CLOSED:
                    self.logger.info(f"Node '{self.node_name}': 主节点关闭了WebSocket连接。")
                    break 
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    self.logger.warning(f"Node '{self.node_name}': 监听时WebSocket连接错误: {self._websocket_connection.exception()}")
                    break
                elif msg.type in (aiohttp.WSMsgType.CLOSING, aiohttp.WSMsgType.CLOSE):
                    self.logger.info(f"Node '{self.node_name}': WebSocket 正在关闭/已关闭。")
                    break
        
        except asyncio.TimeoutError: 
            self.logger.warning(f"Node '{self.node_name}': 在 _listen_to_master 中等待消息超时。")
        except asyncio.CancelledError:
            self.logger.info(f"Node '{self.node_name}': 监听任务被取消。")
        except Exception as e:
            self.logger.warning(f"Node '{self.node_name}': 监听主节点消息时发生意外错误: {e}")
        finally:
            self.logger.info(f"Node '{self.node_name}': 监听任务结束。")
 
    async def _handle_master_message(self, message_data: str):
        """
        处理从主节点接收到的消息。
        """
        try:
            data = json.loads(message_data)
            action = data.get("action")
            if action == "get_ticker_task":
                # 爬取数据的任务
                task_list = [ExchangeTaskItem(item.get("exchange"),item.get("product"),item.get("task_list")) for item in data.get("payload").get("data")]
                await self.distribute_ticker(data.get("payload").get("timestamp"),task_list)
            else:
                self.logger.warning(f"Node '{self.node_name}': 未知的主节点消息 action: {action}")
        except json.JSONDecodeError:
            self.logger.error(f"Node '{self.node_name}': 解析主节点消息失败 (非JSON): {message_data}")
        except Exception as e:
            self.logger.error(f"Node '{self.node_name}': 处理主节点消息时出错: {e}")

    def start(self):
        """启动连接管理循环"""
        if self._connection_manager_task is None or self._connection_manager_task.done():
            try:
                loop = asyncio.get_running_loop()
                # 连接管理循环
                self._connection_manager_task = loop.create_task(self._manage_connection_loop())
                self.logger.info(f"Node '{self.node_name}': 自动连接管理任务已启动！！！")
                # 进行tg通知
                self.tg_notify.send_message(f"Node '{self.node_name}|{self.node_ip}': 已启动")
            except RuntimeError:
                self.logger.error(f"Node '{self.node_name}': 无法启动连接管理任务，没有正在运行的事件循环。")

    async def stop(self):
        """停止连接管理循环"""
        if self._connection_manager_task and not self._connection_manager_task.done():
            self._connection_manager_task.cancel()
            try:
                await self._connection_manager_task
            except asyncio.CancelledError:
                self.logger.info(f"Node '{self.node_name}': 连接管理任务已成功取消。")
        
        # close_connection会关闭所有子任务和连接
        await self.close_connection()

        self.logger.info(f"Node '{self.node_name}': 已成功停止。")
        self.tg_notify.send_message(f"Node '{self.node_name}|{self.node_ip}': 已停止")

    async def _manage_connection_loop(self):
        """持续管理与主节点的连接和注册状态。"""
        self.logger.info(f"Node '{self.node_name}': 启动连接管理器...")
        error_count = 0
        while True:
            try:
                if not await self._ensure_connection():
                    await asyncio.sleep(self.retry_register_interval)
                    continue

                if not await self.register_to_master():
                    self.logger.warning(f"Node '{self.node_name}': 注册失败，将在{self.retry_register_interval}秒后重试。")
                    await self.close_connection()
                    await asyncio.sleep(self.retry_register_interval)
                    continue
                
                self.logger.info(f"Node '{self.node_name}': 已成功注册到主节点。")
                error_count = 0

                self._listen_task = asyncio.create_task(self._listen_to_master())
                self._heartbeat_task = asyncio.create_task(self._periodic_heartbeat())

                if self.data_inserter_task is None or self.data_inserter_task.done():
                    self.data_inserter_task = self.temp_file_inserter.start()

                
                if self._listen_task and self._heartbeat_task:
                    await asyncio.gather(self._listen_task, self._heartbeat_task, return_exceptions=True)

            except Exception as e:
                self.logger.warning(f"Node '{self.node_name}': 连接管理循环中发生意外错误: {e}", exc_info=True)
            
            self.logger.warning(f"Node '{self.node_name}': 连接丢失，准备重新连接...")
            await self.close_connection()
            error_count += 1
            if error_count > 10:
                self.logger.error(f"Node '{self.node_name}': 连续重连失败10次,请检查网络问题或主节点是否正常运行")

    # 异步处理
    async def _process_item_async(self, ex_instance: IExchange, timestamp:float, item: ExchangeTaskItem, ex_name: str):
        try:
            return await ex_instance.process_ticker_item(timestamp,item)
        except Exception as e:
            self.logger.warning(f"Node '{self.node_name}': (Async) 分发任务 {item.task_list} 到交易所 '{ex_name}' 时出错: {e}")
            return None

    # 同步处理
    def _process_item_sync(self, ex_instance: IExchange, timestamp:float, item: ExchangeTaskItem, ex_name: str):
        try:
            return ex_instance.process_ticker_item(timestamp,item)
        except Exception as e:
            self.logger.warning(f"Node '{self.node_name}': (Sync) 分发任务 {item.task_list} 到交易所 '{ex_name}' 时出错: {e}")
            return None
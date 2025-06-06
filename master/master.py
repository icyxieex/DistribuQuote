from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod
from aiohttp import web, WSMsgType
import json
from exchange import IExchange
from globalVar import LOGGER,CONFIG

# 服务模块
from .module import NodeManager,ExchangeManager,TaskManager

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
    async def websocket_handler(self, request: web.Request) -> web.WebSocketResponse:
        """ 处理节点的WebSocket连接 """
        pass

    @abstractmethod
    def add_exchange(self,name:str,exchange:IExchange):
        """ 添加交易所 """
        pass

# 主节点的实现,负责启动服务
class Master(IMaster):
    def __init__(self,host:str = "0.0.0.0",port:int = 8080):
        # 一些配置
        # url接口
        self.connect_url = CONFIG.get_value('master.connect_url')
        self.send_heartbeat_interval = CONFIG.get_value('master.send_heartbeat_interval')

        self.host = host
        self.port = port

        self.app = web.Application()
        # 注册WebSocket路由
        self.app.router.add_get(self.connect_url, self.websocket_handler)
        self._runner: Optional[web.AppRunner] = None
        self._site: Optional[web.TCPSite] = None

        # 节点控制器
        self.node_manager = NodeManager()
        # 交易所管理器
        self.exchange_manager = ExchangeManager()
        # 任务管理器
        self.task_manager = TaskManager(self.node_manager,self.exchange_manager)

    async def websocket_handler(self, request: web.Request) -> web.WebSocketResponse:
        """
        处理节点的WebSocket连接
        """
        ws = web.WebSocketResponse(heartbeat=self.send_heartbeat_interval)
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
                                    await self.node_manager.unregister_node(node_name_for_this_connection)
                                
                                node_name_for_this_connection = node_name

                                # 注册节点
                                await self.node_manager.register_node_details(node_name, node_ip, node_port, node_exchanges, ws)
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
                            node_name = data.get("node_name")
                            if node_name:
                                # 更新节点心跳
                                self.node_manager.update_node_heartbeat(node_name)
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
                await self.node_manager.unregister_node(node_name_for_this_connection)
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
    
        # 启动交易所的全量任务列表更新任务
        await self.exchange_manager.start()
        # 启动任务分发任务
        await self.task_manager.start()
    
        LOGGER.info(f"WebSocket 服务可用地址 ws://{self.host}:{self.port}{self.connect_url}")
        LOGGER.info("Master 服务已启动。")

    async def stop(self):
        LOGGER.info("正在停止 Master 服务...")
        await self.node_manager.close_all_connections_and_clear()

        if self._site:
            await self._site.stop()
        if self._runner:
            await self._runner.cleanup()
        LOGGER.info("Master 服务已停止。")

    def add_exchange(self,name:str,exchange:IExchange):
        self.exchange_manager.add_exchange(name,exchange)
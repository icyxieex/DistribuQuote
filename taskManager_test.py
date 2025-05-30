# 测试子节点的数据获取功能
from node.nodeWork import NodeWork
from exchange.gateioExchange import GateioExchange
from tool.session.asyncSession import AsyncSession
from master.module.nodeManager import NodeManager
from master.module.exchangeManager import ExchangeManager
from master.module.taskManager import TaskManager
from exchange import BinanceExchange
import asyncio
from aiohttp import web
from globalVar import LOGGER

async def main():
    try:
        # 初始化交易所管理器
        exchange_manager = ExchangeManager()
        # 初始化交易所
        asyncSession = AsyncSession()
        gateio = GateioExchange(session=asyncSession)
        binance = BinanceExchange(session=asyncSession)

        # 添加交易所
        exchange_manager.add_exchange("gateio",gateio)
        exchange_manager.add_exchange("binance",binance)

        # 生成任务列表
        await exchange_manager.generate_task_list()

        # 节点管理器
        ws = web.WebSocketResponse(heartbeat=30.0) 
        node_1 = {
            "node_name":"test_node",
            "node_ip":"127.0.0.1",
            "node_port":8080,
            "exchanges":["gateio","binance"],
            "ws":ws
        }

        node_2 = {
            "node_name":"test_node_2",
            "node_ip":"127.0.0.1",
            "node_port":8081,
            "exchanges":["binance"],
            "ws":ws
        }
        node_3 = {
            "node_name":"test_node_3",
            "node_ip":"127.0.0.1",
            "node_port":8082,
            "exchanges":["gateio","binance"],
            "ws":ws
        }

        node_manager = NodeManager()
        await node_manager.register_node_details(node_1["node_name"],node_1["node_ip"],node_1["node_port"],node_1["exchanges"],node_1["ws"])
        await node_manager.register_node_details(node_2["node_name"],node_2["node_ip"],node_2["node_port"],node_2["exchanges"],node_2["ws"])
        await node_manager.register_node_details(node_3["node_name"],node_3["node_ip"],node_3["node_port"],node_3["exchanges"],node_3["ws"])
        
        # 初始化任务管理器
        task_manager = TaskManager(node_manager,exchange_manager)
        split_task_list = task_manager.split_task()
        print("--------------------------------")
        for key,value in split_task_list.items():
            print(key)
            for task_item in value:
                print(task_item.exchange,task_item.product,task_item.task_list)
            print("--------------------------------")

        # while True:
        #     await asyncio.sleep(3600) # 保持活动状态，或处理其他任务
    except KeyboardInterrupt:
        LOGGER.info("收到键盘中断信号。")
    finally:
        await node_manager.close_all_connections_and_clear()
        await asyncSession.close_session()

    while True:
        await asyncio.sleep(3600) # 保持活动状态，或处理其他任务

    

if __name__ == "__main__":
    asyncio.run(main())
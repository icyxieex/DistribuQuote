# 测试子节点的数据获取功能
from node.nodeWork import NodeWork
from tool.session.asyncSession import AsyncSession
from exchange import BinanceExchange,GateioExchange
import asyncio
from globalVar import LOGGER

async def main():
    try:
        node = NodeWork(node_name="test_node", node_ip="192.0.0.1", node_port=8000, master_ip="127.0.0.1", master_port=8000)
        asyncSession = AsyncSession()
        # gateio = GateioExchange(session=asyncSession)
        # node.register_exchange("gateio",gateio)

        # binance
        binance = BinanceExchange(session=asyncSession)
        node.register_exchange("binance",binance)


        node.start_connection_manager()


        while True:
            await asyncio.sleep(3600) # 保持活动状态，或处理其他任务
    except KeyboardInterrupt:
        LOGGER.info("收到键盘中断信号。")
    finally:
        await node.close_connection()
        await asyncSession.close_session()

    while True:
        await asyncio.sleep(3600) # 保持活动状态，或处理其他任务

    

if __name__ == "__main__":
    asyncio.run(main())
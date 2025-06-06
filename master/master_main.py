from master import Master
import asyncio
from globalVar import LOGGER,CONFIG
from exchange import BinanceExchange,GateioExchange
from tool.session.asyncSession import AsyncSession

async def main():
    master_ip = CONFIG.get_value('master.ip')
    master_port = CONFIG.get_value('master.port')
    # 示例用法:
    master_server = Master(host=master_ip, port=master_port)
    # 初始化交易所
    asyncSession = AsyncSession()
    gateio = GateioExchange(session=asyncSession)
    binance = BinanceExchange(session=asyncSession)

    # 添加交易所
    master_server.add_exchange("gateio",gateio)
    master_server.add_exchange("binance",binance)

    # 启动主节点
    try:
        await master_server.start()
        # 保持活动状态
        while True:
            await asyncio.sleep(3600)
    except KeyboardInterrupt:
        LOGGER.info("收到键盘中断信号。")
    finally:
        await master_server.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        LOGGER.info("应用正在关闭。")



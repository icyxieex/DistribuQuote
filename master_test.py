from master import Master
import asyncio
from globalVar import LOGGER
from exchange import BinanceExchange,GateioExchange
from tool.session.asyncSession import AsyncSession

async def main():
    # 示例用法:
    master_server = Master(host="127.0.0.1", port=8000)

    asyncSession = AsyncSession()
    gateio = GateioExchange(session=asyncSession)
    binance = BinanceExchange(session=asyncSession)

    master_server.add_exchange("gateio",gateio)
    master_server.add_exchange("binance",binance)

    try:
        await master_server.start()

        

        while True:
            await asyncio.sleep(3600) # 保持活动状态，或处理其他任务
    except KeyboardInterrupt:
        LOGGER.info("收到键盘中断信号。")
    finally:
        await master_server.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        LOGGER.info("应用正在关闭。")



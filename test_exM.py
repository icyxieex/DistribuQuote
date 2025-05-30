# 测试交易所管理器
from master import ExchangeManager
import asyncio
from globalVar import LOGGER
from exchange.gateioExchange import GateioExchange
from tool.session.asyncSession import AsyncSession

async def main():
    exchange_manager = ExchangeManager()
    asyncSession = AsyncSession()
    gateio = GateioExchange(session=asyncSession)
    exchange_manager.add_exchange("gateio",gateio)

    await exchange_manager.start()

    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        LOGGER.info("应用正在关闭。")


# 测试交易所管理器
from master import ExchangeManager
import asyncio
from globalVar import LOGGER
from exchange import GateioExchange,BinanceExchange
from tool.session.asyncSession import AsyncSession

async def main():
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

    # 获取任务列表
    task_list = exchange_manager.get_task_list()
    for task_item in task_list:
        print(task_item.exchange,task_item.product,task_item.task_list)

    # 启动交易所管理器
    await exchange_manager.start()

    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        LOGGER.info("应用正在关闭。")


import sys
import os
ROOT_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT_PATH)

from exchange import BinanceExchange,GateioExchange,BybitExchange,BitgetExchange,WhitebitExchange,OkxExchange
from tool.session.asyncSession import AsyncSession
import asyncio
async def main():
    # asyncSession = AsyncSession()
    # 测试binance
    # binance = BinanceExchange(session=asyncSession)
    # results = binance.get_task_method()
    # results = await binance.get_spot_ticker(1717641600)
    # results = await binance.get_perp_ticker(1717641600)
    # print(results)
    # 测试gateio
    # gateio = GateioExchange(session=asyncSession)
    # results = gateio.get_task_method()
    # results = await gateio.get_spot_ticker(1717641600)
    # results = await gateio.get_perp_ticker(1717641600)
    # print(results)
    # 测试bybit
    # bybit = BybitExchange(session=asyncSession)
    # results = bybit.get_task_method()
    # results = await bybit.get_spot_ticker(1717641600)
    # results = await bybit.get_perp_ticker(1717641600)
    # print(results)
    # 测试bitget
    # bitget = BitgetExchange(session=asyncSession)
    # results = bitget.get_task_method()
    # results = await bitget.get_spot_ticker(1717641600)
    # results = await bitget.get_perp_ticker(1717641600)
    # print(results)
    # 测试whitebit
    # whitebit = WhitebitExchange(session=asyncSession)
    # results = whitebit.get_task_method()
    # results = await whitebit.get_spot_ticker(1717641600)
    # results = await whitebit.get_perp_ticker(1717641600)
    # print(results)
    # await asyncSession.close_session()

    pass

if __name__ == "__main__":
    asyncio.run(main())
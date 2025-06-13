import sys
import os
ROOT_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT_PATH)

from exchange import BinanceExchange,GateioExchange,BybitExchange,BitgetExchange,WhitebitExchange,OkxExchange,BackpackExchange
from tool.session.asyncSession import AsyncSession
import asyncio
from tool.config import YamlConfigReader
from tool.session.syncSession import SyncSession
from tool.logger import Logger

async def main():
    config_path = os.path.join(ROOT_PATH, "Config",'config.yaml')
    # 全局配置文件
    config = YamlConfigReader(config_path)

    # 创建日志
    log_session = SyncSession()
    log_path = config.get_value('log_directory')

    logger = Logger(name=f'exchange_test').pub_logger(log_path=log_path, config=config,session=log_session)
        
    asyncSession = AsyncSession()
    # 测试binance
    # binance = BinanceExchange(session=asyncSession,logger=logger)
    # results = await binance.get_spot_ticker(1717641600)
    # results = await binance.get_perp_ticker(1717641600)
    # print(results)
    # 测试gateio
    # gateio = GateioExchange(session=asyncSession,logger=logger)
    # results = gateio.get_task_method()
    # results = await gateio.get_spot_ticker(1717641600)
    # results = await gateio.get_perp_ticker(1717641600)
    # print(results)
    # 测试bybit
    # bybit = BybitExchange(session=asyncSession,logger=logger)
    # results = bybit.get_task_method()
    # results = await bybit.get_spot_ticker(1717641600)
    # results = await bybit.get_perp_ticker(1717641600)
    # print(results)
    # 测试bitget
    # bitget = BitgetExchange(session=asyncSession,logger=logger)
    # results = bitget.get_task_method()
    # results = await bitget.get_spot_ticker(1717641600)
    # results = await bitget.get_perp_ticker(1717641600)
    # print(results)
    # 测试whitebit
    # whitebit = WhitebitExchange(session=asyncSession,logger=logger)
    # results = whitebit.get_task_method()
    # results = await whitebit.get_spot_ticker(1717641600)
    # print(results)
    # 测试okx
    # okx = OkxExchange(session=asyncSession,logger=logger)
    # results = okx.get_task_method()
    # results = await okx.get_spot_ticker(1717641600)
    # results = await okx.get_perp_ticker(1717641600)
    # print(results)

    # 测试backpack
    backpack = BackpackExchange(session=asyncSession,logger=logger)
    results = backpack.get_task_method()
    # results = await backpack.get_spot_symbols()
    # symbol_list = results[:10]
    # results = await backpack.get_spot_ticker(1717641600,symbol_list)
    # symbol_list= ['SOL_USDC_PERP', 'JUP_USDC_PERP', 'LINK_USDC_PERP', 'ONDO_USDC_PERP', 'FARTCOIN_USDC_PERP', 'VIRTUAL_USDC_PERP']
    symbol_list= ['VIRTUAL_USDC_PERP']
    results = await backpack.get_perp_symbols()
    print(results)
    # symbol_list = results[:10]
    results = await backpack.get_perp_ticker(1717641600,symbol_list)
    print(results)
    await asyncSession.close_session()

if __name__ == "__main__":
    asyncio.run(main())
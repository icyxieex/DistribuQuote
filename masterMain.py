from exchange.asterExchange import AsterExchange
from exchange.kucoinExchange import KucoinExchange
from master import Master
import asyncio
from exchange import BinanceExchange,GateioExchange,BybitExchange,BitgetExchange,WhitebitExchange,OkxExchange,BackpackExchange
from tool.session.asyncSession import AsyncSession
from tool.session.syncSession import SyncSession
from tool.config import YamlConfigReader
from tool.logger import Logger
from tool.notify import TgNotify
from master.module import NodeManager,ExchangeManager,TaskManager
import os

async def main():
    # 获取配置文件
    ROOT_PATH = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(ROOT_PATH, "Config",'config.yaml')
    # 全局配置文件
    config = YamlConfigReader(config_path)
    # 节点配置文件
    node_config_path = os.path.join(ROOT_PATH, "Config",'node.yaml')
    node_config = YamlConfigReader(node_config_path)

    # 创建日志
    log_session = SyncSession()
    log_path = config.get_value('log_directory')
    logger = Logger(name='master').pub_logger(log_path=log_path, config=config,session=log_session)


    # 创建tg通知
    tg_notify = TgNotify(
        bot_token=config.get_value('telegram_token'),
        chat_id=config.get_value('telegram_chat_id'),
        session=log_session)
        

    # 节点管理器
    node_list = node_config.get_value('node_list')
    node_save_path = config.get_value('node_manager.node_save_path')
    node_manager = NodeManager(
        logger=logger,
        node_list=node_list,
        node_save_path=node_save_path)
   
    # 交易所管理器
    refresh_task_interval = config.get_value('exchange_manager.refresh_task_interval')
    retry_task_interval = config.get_value('exchange_manager.retry_task_interval')
    exchange_manager = ExchangeManager(
        logger=logger,
        refresh_task_interval=refresh_task_interval,
        retry_task_interval=retry_task_interval)
    
    # 任务管理器
    distribution_frequency = config.get_value('task_manager.distribution_frequency')
    retry_task_interval = config.get_value('task_manager.retry_task_interval')
    task_manager = TaskManager(
        logger=logger,
        node_manager=node_manager,
        exchange_manager=exchange_manager,
        distribution_frequency=distribution_frequency,
        retry_task_interval=retry_task_interval)



    # master_ip = config.get_value('master.ip')
    master_ip = "0.0.0.0"
    master_port = config.get_value('master.port')
    connect_url = config.get_value('master.connect_url')
    send_heartbeat_interval = config.get_value('master.send_heartbeat_interval')
    # 示例用法:
    master_server = Master(
        logger=logger,
        node_manager=node_manager,
        exchange_manager=exchange_manager,
        task_manager=task_manager,
        tg_notify=tg_notify,
        connect_url=connect_url,
        send_heartbeat_interval=send_heartbeat_interval,
        host=master_ip,
        port=master_port)
    
    # 初始化交易所
    asyncSession = AsyncSession()
    gateio = GateioExchange(session=asyncSession,logger=logger)
    binance = BinanceExchange(session=asyncSession,logger=logger)
    bybit = BybitExchange(session=asyncSession,logger=logger)
    bitget = BitgetExchange(session=asyncSession,logger=logger)
    whitebit = WhitebitExchange(session=asyncSession,logger=logger)
    okx = OkxExchange(session=asyncSession,logger=logger)
    backpack = BackpackExchange(session=asyncSession,logger=logger)
    aster = AsterExchange(session=asyncSession,logger=logger)
    kucoin = KucoinExchange(session=asyncSession,logger=logger)
    # 添加交易所
    master_server.add_exchange("gateio",gateio)
    master_server.add_exchange("binance",binance)
    master_server.add_exchange("bybit",bybit)
    master_server.add_exchange("bitget",bitget)
    master_server.add_exchange("whitebit",whitebit)
    master_server.add_exchange("okx",okx)
    master_server.add_exchange("backpack",backpack)
    master_server.add_exchange("aster",aster)
    master_server.add_exchange("kucoin",kucoin)
    # 启动主节点
    try:
        await master_server.start()
        # 保持活动状态
        while True:
            await asyncio.sleep(3600)
    except KeyboardInterrupt:
        logger.info("收到键盘中断信号。")
    finally:
        logger.info("应用正在关闭。")
        await master_server.stop()

if __name__ == "__main__":
    asyncio.run(main())




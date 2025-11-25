# 子节点的进程
from exchange.asterExchange import AsterExchange
from exchange.kucoinExchange import KucoinExchange
from node.nodeWork import NodeWork
from tool.session.asyncSession import AsyncSession
from tool.session.syncSession import SyncSession
from tool.logger import Logger

from exchange import BinanceExchange,GateioExchange,BybitExchange,BitgetExchange,WhitebitExchange,OkxExchange,BackpackExchange
import asyncio
from tool.common import get_public_ip
import os
from tool.config import YamlConfigReader
from db.clickhousConn import ClickHouseConn
from db.tempfile import TempFileInserter
from tool.notify import TgNotify

def get_node_info(node_ip,node_list):
    # 获取节点配置
    for node in node_list:
        if node['node_ip'] == node_ip:
            return node
    return None
 

async def main():
    try:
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
        node_ip = get_public_ip()

        logger = Logger(name=f'node_{node_ip}').pub_logger(log_path=log_path, config=config,session=log_session)

        # 创建tg通知
        tg_notify = TgNotify(
            bot_token=config.get_value('telegram_token'),
            chat_id=config.get_value('telegram_chat_id'),
            session=log_session)
        

        # 数据库服务
        upload_dir = config.get_value('data_directory')
        host = config.get_value('database.host')
        port = config.get_value('database.port')
        database = config.get_value('database.database')
        user = config.get_value('database.username')
        password = config.get_value('database.password')
        table_name = config.get_value('database.table_name')

        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)
        clickhouse_conn = ClickHouseConn(
            logger=logger,
            host=host,
            port=port,
            database=database,
            user=user,
            password=password)
        temp_file_inserter = TempFileInserter(
            logger=logger,
            upload_dir=upload_dir,
            clickhouse_conn=clickhouse_conn,
            table_name=table_name)

        # 节点服务
        node_list = node_config.get_value('node_list')
        node_ip = get_public_ip()
        # node_ip = "47.74.18.207"
        # node_ip = "47.79.43.25"
        # node_ip = "47.79.88.204"
        # node_ip = "47.79.93.243"
        # node_ip = "47.82.95.178"
        # node_ip = "47.79.95.163"




        node_info = get_node_info(node_ip,node_list)
        if not node_info:
            logger.error(f"节点信息不存在: {node_ip}")
            return

        node_name = node_info.get('node_name')
        node_port = node_info.get('node_port')
        master_ip = config.get_value('master.ip')
        master_port = config.get_value('master.port')
        retry_register_interval = config.get_value('work_node.retry_register_interval')
        send_heartbeat_interval = config.get_value('work_node.send_heartbeat_interval')
        connect_url = config.get_value('master.connect_url')

        node = NodeWork(
            node_name=node_name, 
            node_ip=node_ip, 
            node_port=node_port, 
            master_ip=master_ip, 
            master_port=master_port,
            retry_register_interval=retry_register_interval,
            send_heartbeat_interval=send_heartbeat_interval,
            connect_url=connect_url,
            temp_file_inserter=temp_file_inserter,
            logger=logger,
            tg_notify=tg_notify)
        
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

        node.register_exchange("binance",binance)
        node.register_exchange("bybit",bybit)
        node.register_exchange("bitget",bitget)
        node.register_exchange("whitebit",whitebit)
        node.register_exchange("okx",okx)
        node.register_exchange("gateio",gateio)
        node.register_exchange("backpack",backpack)
        node.register_exchange("aster",aster)
        node.register_exchange("kucoin",kucoin)
        node.start()

        while True:
            await asyncio.sleep(3600) # 保持活动状态，或处理其他任务
    except KeyboardInterrupt:
        logger.info("收到键盘中断信号。")
    finally:
        await node.stop()
        await asyncSession.close_session()
        temp_file_inserter.stop()
        clickhouse_conn.close()

if __name__ == "__main__":
    asyncio.run(main())
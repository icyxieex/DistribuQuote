from db.clickhousConn import ClickHouseConn
from tool.config import YamlConfigReader
import os
from tool.logger import Logger
from tool.session.syncSession import SyncSession

# 创建数据库
def create_database(clickhouse_conn: ClickHouseConn, database_name: str):
    clickhouse_conn.execute_query(f"CREATE DATABASE IF NOT EXISTS {database_name}")

# 创建表
def create_table(clickhouse_conn: ClickHouseConn,table_name:str):
    sql = f"""
            CREATE TABLE IF NOT EXISTS {table_name}
            (
                request_ts   DateTime64(3),                      -- 精确到毫秒
                exchange     LowCardinality(String),             -- 如 "binance"
                product      Enum8('spot' = 1, 'perp' = 2),      -- 合约类型
                symbol       String,                             -- 如 "BTC/USDT"
                last_price   Float64,
                bid_price    Float64,
                bid_size     Float64,
                ask_price    Float64,
                ask_size     Float64,
                base_coin    String,
                quote_coin   String
            )
            ENGINE = MergeTree
            PARTITION BY toYYYYMMDD(request_ts)
            ORDER BY (exchange, product, symbol, intDiv(toUnixTimestamp64Milli(request_ts), 1000))
            SETTINGS index_granularity = 8192;
        """
    result = clickhouse_conn.execute_query(sql)


def query_all_tables(clickhouse_conn: ClickHouseConn):
    sql = "SHOW TABLES"
    result = clickhouse_conn.execute_query(sql)
    return result

# 查询表的列名
def query_table_columns(clickhouse_conn: ClickHouseConn,table_name:str):
    sql = f"SHOW CREATE TABLE {table_name}"
    result = clickhouse_conn.execute_query(sql)
    return result

# 查询表的行数
def query_table_row_count(clickhouse_conn: ClickHouseConn,table_name:str):
    sql = f"SELECT COUNT(*) FROM {table_name}"
    result = clickhouse_conn.execute_query(sql)
    return result



def main():
    # 获取配置文件
    ROOT_PATH = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(ROOT_PATH, "Config",'config.yaml')
    # 全局配置文件
    config = YamlConfigReader(config_path)

    # 创建日志
    log_session = SyncSession()
    log_path = os.path.join(config.get_value('log_directory'),'log.log')
    logger = Logger().pub_logger(log_path=log_path, config=config,session=log_session)
    
    
    # 获取clickhouse配置
    clickhouse_host = config.get_value('database.host')
    clickhouse_port = config.get_value('database.port')
    clickhouse_database = config.get_value('database.database')
    clickhouse_user = config.get_value('database.username')
    clickhouse_password = config.get_value('database.password')




    # 获取clickhouse配置
    clickhouse_conn = ClickHouseConn(
        logger=logger,
        host=clickhouse_host, 
        port=clickhouse_port, 
        database=clickhouse_database, 
        user=clickhouse_user, 
        password=clickhouse_password
    )
    # create_database(clickhouse_conn,"crypto_test")
    # create_table(clickhouse_conn,"quote")
    # create_table(clickhouse_conn,"crypto_test.quote")
    # print(query_all_tables(clickhouse_conn))
    # print(query_table_columns(clickhouse_conn,"quote"))
    # print(query_table_row_count(clickhouse_conn,"quote"))
    
    # 进行数据库查询
    sql = f"SELECT * FROM quote WHERE exchange = 'okx' AND product = 'spot' AND symbol = 'BTCUSDT'"
    result = clickhouse_conn.execute_query(sql)
    print(result)


if __name__ == "__main__":
    main()
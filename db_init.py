from db.clickhousConn import ClickHouseConn
from tool.config import YamlConfigReader
import os
from tool.logger import Logger
from tool.session.syncSession import SyncSession
import time
import threading

# 创建数据库
def create_database(clickhouse_conn: ClickHouseConn, database_name: str):
    clickhouse_conn.execute_query(f"CREATE DATABASE IF NOT EXISTS {database_name}")

# 创建表
def create_table(clickhouse_conn: ClickHouseConn,table_name:str):
    sql = f"""
            CREATE TABLE IF NOT EXISTS {table_name}
            (
                request_ts   DateTime64(3),                      -- 精确到毫秒 e.g. 2025-01-01 00:00:00.000 
                exchange     LowCardinality(String),             -- 交易所名称 e.g. "binance"
                product      Enum8('spot' = 1, 'perp' = 2),      -- 合约类型 e.g. "spot" or "perp"
                symbol       String,                             -- 交易对名称 e.g. "BTC_USDT"
                last_price   Float64,                            -- 最新价格 e.g. 10000.00
                bid_price    Float64,                            -- 最高出价 e.g. 10000.00
                bid_size     Float64,                            -- 最高出价数量 e.g. 0.001
                ask_price    Float64,                            -- 最低出价 e.g. 10000.00
                ask_size     Float64,                            -- 最低出价数量 e.g. 0.001
                base_coin    String,                             -- 基础货币 e.g. "BTC"
                quote_coin   String,                              -- 计价货币 e.g. "USDT"
                multipliers  Float64,                            -- 乘数 e.g. 1.0
                usd          Boolean,                            -- 是否是u本位 e.g. true
            )
            ENGINE = MergeTree
            PARTITION BY toYYYYMMDD(request_ts)
            ORDER BY (exchange, product, symbol, intDiv(toUnixTimestamp64Milli(request_ts), 1000))
            SETTINGS index_granularity = 8192;
        """
    result = clickhouse_conn.execute_query(sql)

def add_new_columns(clickhouse_conn: ClickHouseConn, table_name: str):
    """
    为已存在的表添加新列，带默认值
    """
    sql = f"""
    ALTER TABLE {table_name}
    ADD COLUMN IF NOT EXISTS multipliers Float64 DEFAULT 1.0,
    ADD COLUMN IF NOT EXISTS usd Boolean DEFAULT true
    """
    result = clickhouse_conn.execute_query(sql)
    print(f"在表 '{table_name}' 中检查/添加了 'Multipliers' 和 'usd' 列，默认值分别为 1.0 和 true。")
    return result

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

def del_column(clickhouse_conn: ClickHouseConn,table_name:str,column_name:str):
    sql = f"ALTER TABLE {table_name} DROP COLUMN IF EXISTS {column_name}"
    result = clickhouse_conn.execute_query(sql)
    return result

def drop_table(clickhouse_conn: ClickHouseConn, table_name: str):
    sql = f"DROP TABLE IF EXISTS {table_name}"
    result = clickhouse_conn.execute_query(sql)
    print(f"已删除表：{table_name}")
    return result


# 清空表
def truncate_table(clickhouse_conn: ClickHouseConn, table_name: str):
    sql = f"TRUNCATE TABLE {table_name}"
    result = clickhouse_conn.execute_query(sql)
    print(f"已清空表：{table_name}")
    return result


def create_temp_table(clickhouse_conn: ClickHouseConn, temp_table_name: str):
    sql = f"""
        CREATE TABLE IF NOT EXISTS {temp_table_name}
        (
            request_ts   DateTime64(3),
            exchange     LowCardinality(String),
            product      Enum8('spot' = 1, 'perp' = 2),
            symbol       String,
            last_price   Float64,
            bid_price    Float64,
            bid_size     Float64,
            ask_price    Float64,
            ask_size     Float64,
            base_coin    String,
            quote_coin   String,
            multipliers  Float64,
            usd          Boolean
        )
        ENGINE = MergeTree
        PARTITION BY toYYYYMMDD(request_ts)
        ORDER BY (exchange, product, quote_coin, base_coin, intDiv(toUnixTimestamp64Milli(request_ts), 1000))
        SETTINGS index_granularity = 8192;
    """
    clickhouse_conn.execute_query(sql)

# 迁移表
# def migrate_table(clickhouse_conn: ClickHouseConn):
#     # 创建临时表
#     old_table_name = "ticker_quotes"
#     temp_table_name = "ticker_quotes_temp"
#     create_temp_table(clickhouse_conn, temp_table_name)
#     # 迁移数据
#     sql = f"INSERT INTO {temp_table_name} SELECT * FROM {old_table_name}"
#     clickhouse_conn.execute_query(sql)
#     # 删除原表
#     sql = f"DROP TABLE IF EXISTS {old_table_name}"
#     clickhouse_conn.execute_query(sql)
#     # 重命名临时表
#     sql = f"RENAME TABLE {temp_table_name} TO {old_table_name}"
#     clickhouse_conn.execute_query(sql)
#     print(f"已迁移表：{old_table_name}")

# 查看进度

def monitor_insert_progress(clickhouse_conn, old_table_name, temp_table_name, interval=5):
    total_rows = clickhouse_conn.execute_query(
        f"SELECT count() FROM {old_table_name}"
    )[0][0]
    print(f"📊 开始监控：旧表共有 {total_rows} 行")

    while True:
        inserted_rows = clickhouse_conn.execute_query(
            f"SELECT count() FROM {temp_table_name}"
        )[0][0]

        percent = (inserted_rows / total_rows) * 100 if total_rows > 0 else 0
        print(f"✅ 已迁移 {inserted_rows} / {total_rows} 行 ({percent:.2f}%)")

        if inserted_rows >= total_rows:
            print("✅ 数据全部迁移完成")
            break
        time.sleep(interval)

def main():
    # 获取配置文件
    ROOT_PATH = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(ROOT_PATH, "Config",'config.yaml')
    # 全局配置文件
    config = YamlConfigReader(config_path)

    # 创建日志
    log_session = SyncSession()
    log_path = config.get_value('log_directory')
    logger = Logger().pub_logger(log_path=log_path, config=config,session=log_session)
    
    
    # 获取clickhouse配置
    clickhouse_host = config.get_value('database.host')
    clickhouse_port = config.get_value('database.port')
    clickhouse_database = config.get_value('database.database')
    clickhouse_user = config.get_value('database.username')
    clickhouse_password = config.get_value('database.password')


    # database:
    #   host: 47.79.92.213
    #   port: 9000
    #   username: default
    #   password: Qianxi123
    #   database: crypto
    #   table_name: ticker_quotes

    # 数据库配置
    # database_config = {
    #     'host': '47.79.92.213',
    #     'port': 9000,
    #     'username': 'default',
    #     'password': 'Qianxi123',
    #     'database': 'crypto',
    #     'table_name': 'ticker_quotes'
    # }

    # dell数据库配置
    database_config = {
        'host': '120.238.196.91',
        'port': 9100,
        'username': 'default',
        'password': 'HD9Xj7Cwn6TIvkx5Dd6wmQNGdz53nd',
        'database': 'crypto',
        'table_name': 'ticker_quotes'
    }

    # 获取clickhouse配置
    clickhouse_conn = ClickHouseConn(
        logger=logger,
        host=database_config['host'], 
        port=database_config['port'], 
        database=database_config['database'], 
        user=database_config['username'], 
        password=database_config['password']
    )

    # 表迁移
    # 创建临时表
    old_table_name = "ticker_quotes"
    temp_table_name = "ticker_quotes_temp"
    # create_temp_table(clickhouse_conn, temp_table_name)

    # 迁移数据
    # 获取clickhouse配置
    # clickhouse_conn_2 = ClickHouseConn(
    #     logger=logger,
    #     host=database_config['host'], 
    #     port=database_config['port'], 
    #     database=database_config['database'], 
    #     user=database_config['username'], 
    #     password=database_config['password']
    # )
    # # 启动监控线程
    # threading.Thread(
    #     target=monitor_insert_progress,
    #     args=(clickhouse_conn_2, old_table_name, temp_table_name),
    #     daemon=True
    # ).start()

    # # 执行迁移
    # clickhouse_conn.execute_query(f"INSERT INTO {temp_table_name} SELECT * FROM {old_table_name}")

    # 检查数据
    # sql = f"SELECT count() FROM {temp_table_name}"
    # result = clickhouse_conn.execute_query(sql)
    # print(result)

    # 删除原表
    # sql = f"DROP TABLE IF EXISTS {old_table_name}"
    # clickhouse_conn.execute_query(sql)

    # 重命名临时表
    # sql = f"RENAME TABLE {temp_table_name} TO {old_table_name}"
    # clickhouse_conn.execute_query(sql)
    # print(f"已迁移表：{old_table_name}")

    # 检查表
    # sql = f"SELECT count() FROM {old_table_name}"
    # result = clickhouse_conn.execute_query(sql)
    # print(result)



    # create_database(clickhouse_conn,"crypto_test")
    # create_table(clickhouse_conn,"ticker_quotes")
    # create_table(clickhouse_conn,"crypto_test.quote")
    # print(query_all_tables(clickhouse_conn))
    # print(query_table_columns(clickhouse_conn,"ticker_quotes"))
    # print(query_table_row_count(clickhouse_conn,"quote"))
    
    # 添加列
    # add_new_columns(clickhouse_conn,"ticker_quotes")

    # 删除列
    # del_column(clickhouse_conn,"ticker_quotes","multipliers")
    # del_column(clickhouse_conn,"ticker_quotes","usd")

    # 删除表
    # drop_table(clickhouse_conn,"ticker_quotes")

    # 清空表
    # truncate_table(clickhouse_conn,"ticker_quotes")

    # 进行数据库查询
    # sql = f"SELECT * FROM ticker_quotes_temp limit 10"
    # result = clickhouse_conn.execute_query(sql)
    # print(result)
    # sql = f"SELECT max(request_ts) FROM ticker_quotes_temp"
    # result = clickhouse_conn.execute_query(sql)
    # print(result)

    sql = "select * from ticker_quotes limit 10"
    result = clickhouse_conn.execute_query(sql)
    print(result)
    

if __name__ == "__main__":
    main()
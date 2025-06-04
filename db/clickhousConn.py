from clickhouse_driver import Client
from typing import List, Dict, Any
from globalVar import LOGGER

class ClickHouseConn:
    """
    A Data Access Object (DAO) for interacting with ClickHouse,
    specifically designed to support batch insertions.
    """
    def __init__(self, host: str = 'localhost', port: int = 9000, 
                 database: str = 'default', user: str | None = None, 
                 password: str | None = None, **kwargs):
        """
        初始化clickhouse连接
        Args:
            host: clickhouse server host
            port: clickhouse server port
            database: clickhouse database
            user: clickhouse user
            password: clickhouse password
            **kwargs: additional settings to pass to the clickhouse_driver.Client
        """
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.client_settings = kwargs.pop('settings', {})
        self.additional_kwargs = kwargs

        self.client = None
        self._connect()

    def _connect(self):
        """
        连接clickhouse
        """
        try:
            print(self.host,self.port,self.database,self.user,self.password)
            self.client = Client(
                host=self.host, 
                port=self.port, 
                database=self.database,
                user=self.user,
                password=self.password,
                settings=self.client_settings,
                **self.additional_kwargs
            )
            self.client.execute('SELECT 1')
            LOGGER.info(f"成功连接到clickhouse server at {self.host}:{self.port}, database '{self.database}'.")
        except Exception as e:
            LOGGER.error(f"连接clickhouse失败: {e}")
            raise

    def insert(self, table_name: str, data: List[Dict[str, Any]], 
                       columns: List[str] | None = None) -> int:
        """
        批量插入数据到clickhouse
        Args:
            table_name: 表名
            data: 数据
            columns: 列名
        Returns:
            The number of rows successfully prepared for insertion.
        """
        if not data or not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
            raise ValueError("Data must be a non-empty list of dictionaries.")

        if not self.client:
            print("Client not connected. Attempting to reconnect...")
            self._connect()
        
        if not columns:
            columns = list(data[0].keys()) 

        columns_string = f'({", ".join(columns)})'
        query = f'INSERT INTO {self.database}.{table_name} {columns_string} VALUES'
    

        try:
            result = self.client.execute(query, data, types_check=True)
            LOGGER.info(f"成功吸入{len(data)}行数据到{self.database}.{table_name}")
            return len(data) 
        except Exception as e:
            LOGGER.error(f"Error during batch insert into '{self.database}.{table_name}': {e}")
            raise

    def execute_query(self, query: str, params: dict | List | None = None, with_column_types: bool = False):
        """
        执行查询
        Args:
            query: 查询语句
            params: 参数
            with_column_types: 是否返回列类型
        Returns:
            The query result, which varies based on the query type.
        """
        if not self.client:
            LOGGER.info("Client not connected. Attempting to reconnect...")
            self._connect()
        try:
            return self.client.execute(query, params=params, with_column_types=with_column_types)
        except Exception as e:
            LOGGER.error(f"Error executing query '{query[:100]}...': {e}")
            raise

    def close(self):
        """Closes the connection to the ClickHouse server."""
        if self.client:
            self.client.disconnect()
            LOGGER.info("Disconnected from ClickHouse server.")
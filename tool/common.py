import os
from datetime import datetime, timezone, timedelta
def create_file_if_not_exists(filepath):
    """
    检查文件是否存在，如果不存在则创建一个空文件。

    Args:
        filepath (str): 要检查和创建的文件的完整路径。
    """
    if not os.path.exists(filepath):
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                pass # 创建一个空文件
        except IOError as e:
            raise IOError(f"创建文件时发生错误 {filepath}: {e}")
        except Exception as e:
            raise Exception(f"创建文件时发生未知错误 {filepath}: {e}")
    else:
        pass

def calculate_beijing_time(timestamp:int) -> str:
    """
    计算北京时间,输入为秒级时间戳
    """
    return datetime.fromtimestamp(timestamp, timezone(timedelta(hours=8)))
import os
import yaml
from datetime import datetime, timezone, timedelta
import random
import string
import requests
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


def write_yaml_file(data, output_path):
    """
    将一个 Python 字典或列表写入到指定的 YAML 文件

    Args:
        data (dict or list): 要写入的数据 (通常是一个字典)
        output_path (str): 要写入的 YAML 文件路径
    """
    try:

        parent_dir = os.path.dirname(output_path)
        if parent_dir and not os.path.exists(parent_dir):
            os.makedirs(parent_dir, exist_ok=True) 
        with open(output_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False, indent=2)


    except IOError as e:
        raise IOError(f"写入文件时发生 I/O 错误: {e}")
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"将数据序列化为 YAML 时发生错误: {e}")
    except Exception as e:
        raise Exception(f"写入文件时发生未知错误: {e}")

def generate_client_order_id(length=15):
    characters = string.ascii_letters + string.digits  # 包含字母和数字
    return ''.join(random.choices(characters, k=length))

def get_public_ip():
    try:
        response = requests.get('https://api.ipify.org?format=json', timeout=5)
        ip = response.json()['ip']
        return ip
    except Exception as e:
        return f"Error: {e}"
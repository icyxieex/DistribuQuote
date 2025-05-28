# @Description: 对yaml文件的读取和写入进行封装
import yaml
import os
import sys

class YamlConfigReader:
    """
    读取 YAML 格式配置文件并提供按点号分隔 key 路径获取 value 的方法
    """
    def __init__(self, config_path):
        """
        初始化 YamlConfigReader，读取指定路径的 YAML 配置文件
        """
        self.config_path = config_path
        self._config_data = None
        self._is_loaded = False

        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"配置文件未找到: {self.config_path}")
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config_data = yaml.safe_load(f)
            self._is_loaded = True
        except yaml.YAMLError as e:
            raise yaml.YAMLError(f"读取或解析 YAML 配置文件时发生错误: {e}")
        except Exception as e:
            raise Exception(f"读取文件时发生未知错误: {e}")

    def get_value(self, key_path, fallback=None):
        """
        根据点号分隔的 key 路径获取配置值

        Args:
            key_path (str): 点号分隔的 key 路径 (如 'database.host', 'api.timeout')
            fallback (any, optional): 返回的默认值. Defaults to None.

        Returns:
            any: 对应的配置值，如果 key 路径无效或不存在且未提供 fallback 则返回 None，
                 如果提供了 fallback 则返回 fallback。
        """
        if not self._is_loaded:
             print("配置文件尚未成功加载或加载失败。", file=sys.stderr)
             return fallback

        if not isinstance(self._config_data, dict):
             print(f"配置文件内容不是一个字典结构，无法按 key 路径查找。", file=sys.stderr)
             return fallback

        keys = key_path.split('.')
        current_value = self._config_data
        try:
            for key in keys:
                try:
                    int_key = int(key)
                    current_value = current_value[int_key]
                except ValueError:
                    current_value = current_value[key]
                except (TypeError, IndexError):
                     return fallback 
                except KeyError:
                    return fallback
            return current_value

        except (KeyError, TypeError):
            return fallback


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
            yaml.safe_dump(data, f, default_flow_style=False, allow_unicode=True)


    except IOError as e:
        raise IOError(f"写入文件时发生 I/O 错误: {e}")
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"将数据序列化为 YAML 时发生错误: {e}")
    except Exception as e:
        raise Exception(f"写入文件时发生未知错误: {e}")


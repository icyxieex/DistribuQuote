# # 全局变量
# import os
# ROOT_PATH = os.path.dirname(os.path.abspath(__file__))
# # 扫描
# import sys
# sys.path.append(ROOT_PATH)

# from tool.config import YamlConfigReader
# from tool.session.syncSession import SyncSession
# from tool.logger import Logger
# from tool.notify import notify_feishu, notify_telegram
# from tool.common import create_file_if_not_exists


# config_path = os.path.join(ROOT_PATH, "Config",'config.yaml')

# # 全局的配置文件
# CONFIG = YamlConfigReader(config_path)
# # 节点配置文件
# node_config_path = os.path.join(ROOT_PATH, "Config",'node.yaml')
# NODE_CONFIG = YamlConfigReader(node_config_path)

# # 全局的会话
# SESSION = SyncSession()

# 定义一个发送飞书和telegram的函数
# def send_message(message: str,config:YamlConfigReader,session:SyncSession):
#     if config.get_value('feishu_notify'):
#         notify_feishu(message, config.get_value('feishu_webhook_url'), session)
#     if config.get_value('telegram_notify'):
#         notify_telegram(message, config.get_value('telegram_token'), config.get_value('telegram_chat_id'), session)
        

# # 全局的日志

# log_path = os.path.join(CONFIG.get_value('log_directory'),'log.log')
# create_file_if_not_exists(log_path)
# LOGGER = Logger().pub_logger(log_path=log_path , send_method=send_message)

# # LOGGER.error('配置文件初始化成功')


    








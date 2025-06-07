
import logging
from logging.handlers import TimedRotatingFileHandler
from typing import Callable
import os
from tool.config import YamlConfigReader
from tool.session.syncSession import SyncSession
from tool.notify import notify_feishu,notify_telegram
class SocialMediaNotificationHandler(logging.Handler):
    """
    自定义日志处理器，在记录 error 级别的日志时触发飞书通知。
    """
    def __init__(self,config:YamlConfigReader,session:SyncSession):
        super().__init__()
        self.config = config
        self.session = session

    def emit(self, record):
        try:
            log_entry = self.format(record)  # 格式化日志消息
            self.send_message(log_entry)
        except Exception as e:
            raise Exception(f"Failed to send Feishu notification: {e}")

    def send_message(self,message:str):
        if self.config.get_value('feishu_notify'):
            notify_feishu(message, self.config.get_value('feishu_webhook_url'), self.session)
        if self.config.get_value('telegram_notify'):
            notify_telegram(message, self.config.get_value('telegram_token'), self.config.get_value('telegram_chat_id'), self.session)
       
 
class Logger(object):
    def __init__(self):
        self.formatter = '%(asctime)s - %(filename)s - [line]:%(lineno)d - %(levelname)s - %(message)s'
 
    def _create_logger(self):
        _logger = logging.getLogger(__name__)
        _logger.setLevel(level=logging.INFO)
        return _logger
    
    # 文件
    def _file_logger(self,log_path: str):
        if not os.path.exists(log_path):
            try:
                with open(log_path, 'w', encoding='utf-8') as f:
                    pass # 创建一个空文件
            except Exception as e:
                raise Exception(f"创建文件时发生未知错误 {log_path}: {e}")
        time_rotate_file = TimedRotatingFileHandler(filename=log_path, when='midnight', interval=1, backupCount=30, encoding='utf-8')
        time_rotate_file.setFormatter(logging.Formatter(self.formatter))
        time_rotate_file.setLevel(logging.INFO)
        return time_rotate_file
    
    # 控制台
    def _console_logger(self):
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level=logging.INFO)
        console_handler.setFormatter(logging.Formatter(self.formatter))
        return console_handler
    
    # 自定义控制器
    def _custom_logger(self,config:YamlConfigReader,session:SyncSession):
        custom_handler = SocialMediaNotificationHandler(config,session)
        custom_handler.setLevel(level=logging.ERROR)
        custom_handler.setFormatter(logging.Formatter(self.formatter))
        return custom_handler

    def pub_logger(self,log_path: str, config:YamlConfigReader,session:SyncSession):
        logger = self._create_logger()
        logger.addHandler(self._file_logger(log_path))
        logger.addHandler(self._console_logger())
        logger.addHandler(self._custom_logger(config,session))
        return logger

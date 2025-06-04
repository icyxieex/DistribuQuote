
import logging
from logging.handlers import TimedRotatingFileHandler
from threading import Lock
from typing import Callable

class SocialMediaNotificationHandler(logging.Handler):
    """
    自定义日志处理器，在记录 error 级别的日志时触发飞书通知。
    """
    def __init__(self,send_method:Callable):
        super().__init__()
        self.send_method = send_method

    def emit(self, record):
        try:
            log_entry = self.format(record)  # 格式化日志消息
            self.send_method(log_entry)
        except Exception as e:
            raise Exception(f"Failed to send Feishu notification: {e}")
 
class Logger(object):
    def __init__(self):
        self.mutex = Lock()
        self.formatter = '%(asctime)s - %(filename)s - [line]:%(lineno)d - %(levelname)s - %(message)s'
 
    def _create_logger(self):
        _logger = logging.getLogger(__name__)
        _logger.setLevel(level=logging.INFO)
        return _logger
    
    # 文件
    def _file_logger(self,log_path: str):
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
    def _custom_logger(self,send_method:Callable):
        custom_handler = SocialMediaNotificationHandler(send_method)
        custom_handler.setLevel(level=logging.ERROR)
        custom_handler.setFormatter(logging.Formatter(self.formatter))
        return custom_handler

    def pub_logger(self,log_path: str, send_method:Callable = lambda: None):
        logger = self._create_logger()
        self.mutex.acquire()
        logger.addHandler(self._file_logger(log_path))
        logger.addHandler(self._console_logger())
        logger.addHandler(self._custom_logger(send_method))
        self.mutex.release()
        return logger

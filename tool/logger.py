import logging
from logging.handlers import TimedRotatingFileHandler, QueueHandler, QueueListener
import os
from tool.config import YamlConfigReader
from tool.session import ISession
from tool.notify import TelegramHandler, FeishuHandler
import colorlog

class Logger(object):
    def __init__(self,name:str = 'default_logger'):
        self.name = name
        # 1. 为文件和通知创建普通的、无色的 Formatter
        self.plain_formatter = logging.Formatter(
            "[%(levelname)s] %(asctime)s | %(filename)s:%(lineno)d | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        
        # 2. 为控制台创建一套专业且美观的彩色 Formatter
        self.colored_formatter = colorlog.ColoredFormatter(
            (
                '%(log_color)s[%(levelname)-8s]%(reset)s '
                '%(light_black)s%(asctime)s%(reset)s | '
                '%(cyan)s%(filename)s:%(lineno)d%(reset)s | '
                '%(message_log_color)s%(message)s'
            ),
            datefmt="%Y-%m-%d %H:%M:%S",
            log_colors={
                'DEBUG':    'cyan',
                'INFO':     'green',
                'WARNING':  'yellow',
                'ERROR':    'red',
                'CRITICAL': 'bold_red,bg_white',
            },
            secondary_log_colors={
                'message': {
                    'ERROR':    'red',
                    'CRITICAL': 'bold_red',
                }
            }
        )

    def _create_logger(self):
        # 获取一个 logger 实例，但不立即设置 propagate=False
        _logger = logging.getLogger(self.name) # 建议使用一个具体的名字
        _logger.setLevel(level=logging.INFO)
        # 清除可能由其他库（如 uvicorn）添加的已有 handlers
        if _logger.hasHandlers():
            _logger.handlers.clear()
        return _logger
    
    # 文件
    def _file_logger(self, log_path: str):
        log_path = os.path.join(log_path,f'{self.name}.log')
        log_dir = os.path.dirname(log_path)
        if not os.path.exists(log_dir):
             os.makedirs(log_dir)

        time_rotate_file = TimedRotatingFileHandler(filename=log_path, when='midnight', interval=1, backupCount=30, encoding='utf-8')
        # 对文件处理器也使用彩色 Formatter
        time_rotate_file.setFormatter(self.plain_formatter)
        time_rotate_file.setLevel(logging.INFO)
        return time_rotate_file
    
    # 控制台
    def _console_logger(self):
        console_handler = colorlog.StreamHandler()
        # 对控制台处理器使用彩色 Formatter
        console_handler.setFormatter(self.colored_formatter)
        return console_handler
    
    # 飞书
    def _feishu_logger(self, webhook_url: str, session: ISession, level: int = logging.ERROR):
        feishu_handler = FeishuHandler(webhook_url, session)
        feishu_handler.setLevel(level=level)
        feishu_handler.setFormatter(self.plain_formatter)
        return feishu_handler
    
    # 电报
    def _telegram_logger(self, bot_token: str, chat_id: str, session: ISession, level: int = logging.ERROR):
        telegram_handler = TelegramHandler(bot_token, chat_id, session)
        telegram_handler.setLevel(level=level)
        telegram_handler.setFormatter(self.plain_formatter)
        return telegram_handler

    def pub_logger(self, log_path: str, config: YamlConfigReader, session: ISession):
        logger = self._create_logger()
        
        # 创建所有 handlers
        file_handler = self._file_logger(log_path)
        console_handler = self._console_logger()
        
        handlers = [file_handler, console_handler]

        if config.get_value('feishu_notify', fallback=False):
            handlers.append(self._feishu_logger(config.get_value('feishu_webhook_url'), session))
        if config.get_value('telegram_notify', fallback=False):
            handlers.append(self._telegram_logger(config.get_value('telegram_token'), config.get_value('telegram_chat_id'), session))

        # 使用 QueueListener 实现异步日志
        from queue import Queue
        log_queue = Queue(-1)  # -1 表示无限大小
        queue_handler = QueueHandler(log_queue)
        
        listener = QueueListener(log_queue, *handlers, respect_handler_level=True)
        
        logger.addHandler(queue_handler)
        
        # 在所有 handlers 都添加完毕后，设置 propagate=False 防止日志向根 logger 传播导致重复输出
        logger.propagate = False
        
        # 启动监听器
        listener.start()
        
        # 你可能需要一种方法来在程序退出时停止监听器，例如使用 atexit
        import atexit
        atexit.register(listener.stop)

        return logger

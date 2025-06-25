import json
import logging
import socket
import threading
import ssl
from datetime import datetime

from tool.session.syncSession import SyncSession


class TelegramHandler(logging.Handler):
    def __init__(self, bot_token: str,chat_id: str,session: SyncSession):
        super().__init__()
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.session = session

    def emit(self, record):
        try:
            message = self.format(record)
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            data = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": "Markdown"
            }
            self.session.post(url, json=data, timeout=5)
        except Exception as e:
            print(f"Telegram logging failed: {e}")
        
class FeishuHandler(logging.Handler):
    def __init__(self, webhook_url: str,session: SyncSession):
        super().__init__()
        self.webhook_url = webhook_url
        self.session = session

    def emit(self, record):
        try:
            message = self.format(record)
            data = {
                "msg_type": "text",
                "content": {"text": message}
            }
            self.session.post(self.webhook_url, data=json.dumps(data), headers={"Content-Type": "application/json"}, timeout=3)
        except Exception as e:
            raise Exception(f"Feishu logging failed: {e}")


# 包装一个notify类，可以发送tg
class TgNotify:
    def __init__(self, bot_token: str,chat_id: str,session: SyncSession):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.session = session

    def send_message(self,message:str):
        try:
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            data = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": "Markdown"
            }
            self.session.post(url, json=data, timeout=5)
        except Exception as e:
            print(f"Telegram logging failed: {e}")
        
        

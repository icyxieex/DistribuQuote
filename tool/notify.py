import requests
from tool.session.syncSession import SyncSession
def notify_feishu(message: str,webhook_url: str,session: SyncSession):
    """
    发送飞书通知
    """
    payload = {
        "msg_type": "text",
        "content": {"text": message}
    }

    try:
        response = session.post(webhook_url, json=payload)
        response.raise_for_status()
        return {'status': 'success'}
    except requests.RequestException as e:
        return {'status': 'failed', 'error': str(e)}

    
def notify_telegram(message: str,bot_token: str,chat_id: str,session: SyncSession):
    # bot_token = CONFIG.config['telegram_token']
    # chat_id = CONFIG.config['telegram_chat_id']
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message
    }
    try:
        response = session.post(url, json=payload)
        if response.status_code == 200:
            return {'status': 'success'}
        else:
            return {'status': 'failed', 'error': response.json()}
    except Exception as e:
        return {'status': 'failed', 'error': str(e)}

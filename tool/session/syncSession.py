import requests
from .ISession import ISession


class SyncSession(ISession):
    def __init__(self):
        self.set_session()

    def set_session(self):
        self.session = requests.Session()
    
    def check_session(self):
        if self.session is None:
            self.set_session()

    def get(self, *args, **kwargs):
        self.check_session()
        return self.session.get(*args, **kwargs)

    def post(self, *args, **kwargs):
        self.check_session()
        return self.session.post(*args, **kwargs)
    
    def close_session(self):
        self.session.close()
        self.session = None

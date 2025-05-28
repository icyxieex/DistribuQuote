from abc import ABC, abstractmethod
class ISession(ABC):
    @abstractmethod
    def set_session(self):
        pass
    
    @abstractmethod
    def check_session(self):
        pass
    
    @abstractmethod
    def get(self, *args, **kwargs):
        pass
    
    @abstractmethod
    def post(self, *args, **kwargs):
        pass

    @abstractmethod
    def close_session(self):
        pass
from exchange.IExchange import BaseExchange
from tool.session.ISession import ISession
from tool.logger import Logger

class BackpackExchange(BaseExchange):
    def __init__(self,session:ISession,logger:Logger):
        self.timeout = 1
        self.second_limit = 10
        super().__init__(session=session,logger=logger,timeout=self.timeout,second_limit=self.second_limit)
        
    async def get_spot_symbols(self) -> list[str]:
        return None
    
    async def get_perp_symbols(self) -> list[str]:
        return None
    
    async def get_spot_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        return None
    
    async def get_perp_ticker(self,timestamp:float,symbolList:list | None = None) -> list | None:
        return None
    
    
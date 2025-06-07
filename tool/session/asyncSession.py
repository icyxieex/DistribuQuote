import asyncio
import aiohttp
from tool.logger import Logger
from .ISession import ISession
class AsyncSession(ISession):
    def __init__(self,logger:Logger):
        self.session = None
        self.session_lock = asyncio.Lock()
        self.logger = logger

    async def set_session(self):
        async with self.session_lock:
            if self.session is None or self.session.closed:
                try:
                    if self.session and not self.session.closed:
                        await self.session.close()
                    self.session = aiohttp.ClientSession()
                    self.logger.info("Created new session")
                except Exception as e:
                    self.logger.error(f"Failed to create session: {e}")
                    raise

    async def check_session(self):
        if self.session is None or self.session.closed:
            await self.set_session()

    async def get(self, url, headers=None, params=None):
        max_retries = 3
        retry_delay = 1
        
        for attempt in range(max_retries):
            try:
                await self.check_session()
                async with self.session.get(url, params=params) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        self.logger.warning(f"Error on Fetching Data from {url}, status: {response.status}")
                        if response.status in [418, 429]:
                            await asyncio.sleep(5)
                        if attempt < max_retries - 1:
                            await asyncio.sleep(retry_delay)
                            continue
                        return None
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                self.logger.warning(f"Network error on attempt {attempt + 1}: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    await self.set_session()
                    continue
                return None
            except Exception as e:
                self.logger.warning(f"Unexpected error on Fetching Data from {url}, {e}")
                return None

    async def post(self, url, headers=None, params=None, data=None):
        try:
            await self.check_session()
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise e
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            raise e
        except Exception as e:
            raise e

        
        
    async def close_session(self):
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None




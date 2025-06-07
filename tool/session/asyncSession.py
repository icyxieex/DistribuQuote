import asyncio
import aiohttp
from .ISession import ISession
class AsyncSession(ISession):
    def __init__(self):
        self.session = None
        self.session_lock = asyncio.Lock()

    async def set_session(self):
        async with self.session_lock:
            if self.session is None or self.session.closed:
                try:
                    if self.session and not self.session.closed:
                        await self.session.close()
                    self.session = aiohttp.ClientSession()
                except Exception as e:
                    raise Exception(f"Failed to create session: {e}")

    async def check_session(self):
        if self.session is None or self.session.closed:
            await self.set_session()

    async def get(self, url, headers=None, params=None, **kwargs):
        try:
            await self.check_session()
            async with self.session.get(url, headers=headers, params=params, **kwargs) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Error on Fetching Data from {url}, status: {response.status}")
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            raise Exception(f"Network error on GET request to {url}: {e}")
        except Exception as e:
            raise Exception(f"Unexpected error on GET request to {url}: {e}")

    async def post(self, url, headers=None, params=None, data=None, json=None, **kwargs):
        try:
            await self.check_session()
            async with self.session.post(url, headers=headers, params=params, data=data, json=json, **kwargs) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Error on POST request to {url}, status: {response.status}")
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            raise Exception(f"Network error on POST request to {url}: {e}")
        except Exception as e:
            raise Exception(f"Unexpected error on POST request to {url}: {e}")

        
        
    async def close_session(self):
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None




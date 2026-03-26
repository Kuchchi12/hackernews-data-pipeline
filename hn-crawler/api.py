import aiohttp
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential

from logger import logger


BASE = "https://hacker-news.firebaseio.com/v0"

TIMEOUT = aiohttp.ClientTimeout(total=10)

SEMAPHORE = asyncio.Semaphore(50)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
async def fetch_json(session, url):

    async with SEMAPHORE:

        try:

            async with session.get(url, timeout=TIMEOUT) as response:

                if response.status != 200:
                    raise Exception(f"HTTP {response.status}")

                return await response.json()

        except Exception as e:
            logger.error(f"API request failed: {url} | {e}")
            raise


async def get_new_stories(session):
    return await fetch_json(session, f"{BASE}/newstories.json")


async def get_top_stories(session):
    return await fetch_json(session, f"{BASE}/topstories.json")


async def get_item(session, item_id):
    return await fetch_json(session, f"{BASE}/item/{item_id}.json")


async def get_user(session, username):
    return await fetch_json(session, f"{BASE}/user/{username}.json")
import asyncio
import logging
import sys

sys.path.append(r"D:\chenxuan\jingong\jingong\jingong-bakend")

from backend.core.redis import init_redis
from backend.services.crawler_service import run_once

logging.basicConfig(level=logging.INFO)

async def test():
    await init_redis()
    res = await run_once()
    print("Increment:", res)

if __name__ == "__main__":
    asyncio.run(test())

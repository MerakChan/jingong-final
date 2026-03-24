import asyncio
import logging
import sys

sys.path.append(r"D:\chenxuan\jingong\jingong\jingong-bakend")

from backend.core.redis import init_redis
from backend.services.crawler_service import get_detail

logging.basicConfig(level=logging.INFO)

async def test():
    await init_redis()
    res = await get_detail(force_refresh=False)
    print("Competitor Monitoring:")
    print(res.get('competitor_monitoring', []))
    print("XHS Notes:")
    print(len(res.get('xiaohongshu_notes', [])))
    
if __name__ == "__main__":
    asyncio.run(test())

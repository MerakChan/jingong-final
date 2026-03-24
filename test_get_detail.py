import asyncio
import logging
import sys
import json

sys.path.append(r"D:\chenxuan\jingong\jingong\jingong-bakend")

from backend.core.redis import init_redis, get_redis
from backend.services.crawler_service import get_detail

logging.basicConfig(level=logging.INFO)

async def test():
    await init_redis()
    r = get_redis()
    
    # Try fetching directly
    res = await get_detail(force_refresh=False)
    print("Douyin Length:", len(res.get('douyin_hot', [])))
    print("Competitor Length:", len(res.get('competitor_monitoring', [])))
    print("XHS Length:", len(res.get('xiaohongshu_notes', [])))
    print("Social Length:", len(res.get('social_discussion', [])))
    
    cache_keys = []
    if hasattr(r, 'keys'):
        cache_keys = await r.keys("*")
    elif hasattr(r, '_store'):
        cache_keys = list(r._store.keys())
        
    print("All keys in Redis:", cache_keys)
    
if __name__ == "__main__":
    asyncio.run(test())

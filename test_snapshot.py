import asyncio
import logging
import sys

sys.path.append(r"D:\chenxuan\jingong\jingong\jingong-bakend")

from backend.core.redis import init_redis
from backend.services.business_data_service import get_business_snapshot

logging.basicConfig(level=logging.INFO)

async def test():
    await init_redis()
    res = await get_business_snapshot(force_refresh=False)
    print("Dashboard Data:")
    print("  todayData:", res['dashboard']['todayData'])
    print("Processing Data:")
    print("  rawSamples length:", len(res['processing']['rawSamples']))
    print("  fillRate:", res['processing']['dataQuality']['fillRate'])
    
if __name__ == "__main__":
    asyncio.run(test())

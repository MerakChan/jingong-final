import sys
import os
sys.path.append(r"D:\chenxuan\jingong\jingong\jingong-bakend")

import asyncio
import logging
from backend.crawler.spiders.competitor_spider import fetch_competitor_monitoring

logging.basicConfig(level=logging.INFO)

async def run():
    res = await fetch_competitor_monitoring(["海天", "千禾"])
    print("Competitor length:", len(res))

if __name__ == "__main__":
    asyncio.run(run())


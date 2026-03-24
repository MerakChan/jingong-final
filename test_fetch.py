import asyncio
import logging
import sys

sys.path.append(r"D:\chenxuan\jingong\jingong\jingong-bakend")
from backend.crawler.service import fetch_all_data

logging.basicConfig(level=logging.DEBUG)

async def main():
    try:
        res = await fetch_all_data('酱油', ['海天', '千禾'], ['零添加'], 30, True)
        print("Success!", len(res))
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    asyncio.run(main())

from playwright.async_api import async_playwright
from typing import List, Dict, Optional
import asyncio
import time


class DouyinCrawler:
    def __init__(self):
        self.browser = None
        self.page = None
        self.last_updated = None

    async def init_browser(self):
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(headless=True)
        self.page = await self.browser.new_page()
        await self.page.set_viewport_size({"width": 1920, "height": 1080})

    async def close_browser(self):
        if self.browser:
            await self.browser.close()

    async def get_hot_search(self) -> List[Dict]:
        try:
            await self.page.goto("https://www.douyin.com/hotsearch")
            await self.page.wait_for_selector("//div[contains(@class, 'HotSearchList')]", timeout=10000)
            
            hot_searches = []
            items = await self.page.query_selector_all("//div[contains(@class, 'HotSearchItem')]")
            
            for item in items[:20]:  # Get top 20 hot searches
                rank = await item.text_content() if await item.query_selector("//span[contains(@class, 'HotSearchItem-rank')]") else ""
                title = await item.query_selector("//div[contains(@class, 'HotSearchItem-title')]")
                title_text = await title.text_content() if title else ""
                heat = await item.query_selector("//span[contains(@class, 'HotSearchItem-heat')]")
                heat_text = await heat.text_content() if heat else ""
                
                hot_searches.append({
                    "rank": rank.strip(),
                    "title": title_text.strip(),
                    "heat": heat_text.strip() if heat_text else ""
                })
            
            self.last_updated = time.time()
            return hot_searches
        except Exception as e:
            print(f"Error getting hot search: {e}")
            return []

    async def search_competitor(self, keyword: str) -> List[Dict]:
        try:
            search_url = f"https://www.douyin.com/search/{keyword}?source=normal_search"
            await self.page.goto(search_url)
            await self.page.wait_for_selector("//div[contains(@class, 'search-result-container')]", timeout=10000)
            
            results = []
            items = await self.page.query_selector_all("//div[contains(@class, 'aweme-list')]/div[contains(@class, 'aweme-item')]")
            
            for item in items[:10]:
                title = await item.query_selector("//h3[contains(@class, 'video-title')]")
                title_text = await title.text_content() if title else ""
                author = await item.query_selector("//span[contains(@class, 'author-name')]")
                author_text = await author.text_content() if author else ""
                stats = await item.query_selector("//div[contains(@class, 'video-stats')]")
                stats_text = await stats.text_content() if stats else ""
                
                results.append({
                    "title": title_text.strip(),
                    "author": author_text.strip(),
                    "stats": stats_text.strip()
                })
            
            return results
        except Exception as e:
            print(f"Error searching competitor: {e}")
            return []

    async def get_industry_hotwords(self, hotwords: List[str]) -> Dict[str, int]:
        results = {}
        
        for word in hotwords:
            try:
                search_url = f"https://www.douyin.com/search/{word}?source=normal_search"
                await self.page.goto(search_url)
                await self.page.wait_for_selector("//div[contains(@class, 'search-result-header')]", timeout=5000)
                
                count_elem = await self.page.query_selector("//span[contains(@class, 'search-result-count')]")
                if count_elem:
                    count_text = await count_elem.text_content()
                    results[word] = int(count_text.replace("万", "0000").replace("+", "")) if count_text else 0
                else:
                    results[word] = 0
            except Exception as e:
                print(f"Error getting hotword {word}: {e}")
                results[word] = 0
        
        return results


# Singleton instance
crawler = DouyinCrawler()
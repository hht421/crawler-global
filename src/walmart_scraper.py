"""
Walmart 商品爬虫
基于 Crawlee + Playwright

使用方式:
    python -m src.walmart_scraper --keyword "tv" --max-items 20
"""
import asyncio
import argparse
from datetime import datetime
from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext
from crawlee.router import Router
from crawlee.storages import Dataset
from src.utils import save_to_json, save_to_csv

router = Router[PlaywrightCrawlingContext]()
_active_dataset_name = "walmart-latest"
_active_max_items = 20


@router.default_handler
async def walmart_search_handler(context: PlaywrightCrawlingContext) -> None:
    """Walmart 搜索页商品提取"""
    page = context.page
    # Walmart 页面加载较慢，等待关键元素
    await page.wait_for_selector('[data-testid="product-list"]', timeout=20000)

    # 模拟人类滚动
    for _ in range(3):
        await page.evaluate("window.scrollBy(0, 800)")
        await asyncio.sleep(1)

    products = await page.evaluate("""(maxItems) => {
        const items = document.querySelectorAll('[data-testid="product-list"] [data-testid="item-stack"]');
        return Array.from(items).slice(0, maxItems).map(item => {
            const title = item.querySelector('[data-testid="product-title"]')?.textContent?.trim() ||
                          item.querySelector('.w_iUH7')?.textContent?.trim() || '';
            const price = item.querySelector('[data-testid="price"]')?.textContent?.trim() ||
                          item.querySelector('.w_iUH7')?.textContent?.trim() || '';
            const url = item.querySelector('a[link-identifier]')?.href ||
                        item.querySelector('a[data-testid="item-link"]')?.href || '';
            const rating = item.querySelector('[data-testid="rating"]')?.textContent?.trim() || '';
            const reviews = item.querySelector('.w_iUH7')?.textContent?.trim() || '';
            const image = item.querySelector('img[data-testid="product-image"]')?.src ||
                          item.querySelector('img[loading="lazy"]')?.src || '';
            return { title, price, url, rating, reviews, image };
        }).filter(item => item.title);
    }""", _active_max_items)

    dataset = await Dataset.open(name=_active_dataset_name)
    for product in products:
        await dataset.push_data(product)

    print(f"✅ Walmart 找到 {len(products)} 个商品")
    for i, p in enumerate(products[:5]):
        print(f"  {i+1}. {p['title'][:60]}... | {p['price']}")


async def search_walmart(keyword: str, max_items: int = 20) -> list:
    """
    Walmart 关键词搜索

    Args:
        keyword: 搜索关键词
        max_items: 最大抓取数量
    """
    search_url = f"https://www.walmart.com/search?q={keyword.replace(' ', '+')}"
    global _active_dataset_name, _active_max_items
    _active_dataset_name = f"walmart-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}"
    _active_max_items = max_items

    print(f"🔍 搜索 Walmart: {keyword}")
    print(f"📍 URL: {search_url}")

    crawler = PlaywrightCrawler(
        max_requests_per_crawl=max_items,
        headless=False,
        request_handler=router,
    )

    await crawler.run([search_url])

    dataset = await Dataset.open(name=_active_dataset_name)
    items = await dataset.get_data()
    items_list = items.items if items else []

    if items_list:
        save_to_json(items_list, f"walmart_{keyword.replace(' ', '_')}", platform="walmart")
        save_to_csv(items_list, f"walmart_{keyword.replace(' ', '_')}", platform="walmart")

    print(f"🎯 总共抓取 {len(items_list)} 个 Walmart 商品")
    return items_list


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Walmart 商品爬虫")
    parser.add_argument("--keyword", "-k", type=str, default="tv", help="搜索关键词")
    parser.add_argument("--max-items", "-n", type=int, default=20, help="最大抓取数量")
    args = parser.parse_args()

    asyncio.run(search_walmart(args.keyword, args.max_items))

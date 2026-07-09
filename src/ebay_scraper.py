"""
eBay 商品爬虫
基于 Crawlee + Playwright

使用方式:
    python -m src.ebay_scraper --keyword "iphone" --max-items 20
"""
import asyncio
import argparse
import random
from datetime import datetime
from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext
from crawlee.router import Router
from crawlee.storages import Dataset
from src.utils import save_to_json, save_to_csv

router = Router[PlaywrightCrawlingContext]()
_active_dataset_name = "ebay-latest"
_active_max_items = 20


@router.default_handler
async def ebay_search_handler(context: PlaywrightCrawlingContext) -> None:
    """eBay 搜索页商品提取"""
    page = context.page
    await page.wait_for_selector('.srp-results .s-item, li.s-card, .s-card', timeout=15000)

    await asyncio.sleep(random.uniform(0.8, 2.0))
    for _ in range(random.randint(2, 4)):
        await page.evaluate("(y) => window.scrollBy(0, y)", random.randint(450, 900))
        await asyncio.sleep(random.uniform(0.5, 1.4))

    products = await page.evaluate("""(maxItems) => {
        const text = (el) => el?.textContent?.replace(/\\s+/g, ' ').trim() || '';
        const firstMatchingText = (rows, pattern) => {
            const row = rows.find(row => pattern.test(row));
            return row || '';
        };
        const items = Array.from(new Set([
            ...document.querySelectorAll('.srp-results .s-item'),
            ...document.querySelectorAll('li.s-card'),
            ...document.querySelectorAll('.s-card')
        ]));
        return items.slice(0, maxItems).map(item => {
            const titleEl = item.querySelector('.s-card__title .su-styled-text.primary') ||
                            item.querySelector('.s-card__title') ||
                            item.querySelector('.s-item__title span') ||
                            item.querySelector('.s-item__title');
            const linkEl = titleEl?.closest?.('a') ||
                           item.querySelector('a.s-card__link[href*="/itm/"]') ||
                           item.querySelector('.s-item__link');
            const imageEl = item.querySelector('.s-card__image') ||
                            item.querySelector('.s-item__image img');
            const attributeRows = Array.from(item.querySelectorAll('.s-card__attribute-row'))
                .map(row => text(row))
                .filter(Boolean);
            const title = text(titleEl)
                .replace(/Opens in a new window or tab/g, '')
                .trim() || imageEl?.alt?.trim() || '';
            const url = linkEl?.href || '';
            const price = text(item.querySelector('.s-card__price')) ||
                          text(item.querySelector('.s-item__price'));
            const condition = text(item.querySelector('.s-card__subtitle .su-styled-text')) ||
                              text(item.querySelector('.SECONDARY_INFO'));
            const shipping = text(item.querySelector('.s-item__shipping')) ||
                             firstMatchingText(attributeRows, /shipping|delivery|free returns/i);
            const bids = text(item.querySelector('.s-item__bidCount')) ||
                         firstMatchingText(attributeRows, /\\bbids?\\b|sold/i);
            const buyNow = text(item.querySelector('.s-item__purchase-options')) ||
                           firstMatchingText(attributeRows, /buy it now|auction|best offer/i);
            const seller = text(item.querySelector('.su-card-container__attributes__secondary .s-card__attribute-row'));
            const image = imageEl?.src || '';
            const listingId = item.getAttribute('data-listingid') || '';
            return { title, url, price, condition, shipping, bids, buyNow, seller, image, listingId };
        }).filter(item => item.title && item.url);
    }""", _active_max_items)

    dataset = await Dataset.open(name=_active_dataset_name)
    for product in products:
        await dataset.push_data(product)

    print(f"✅ eBay 找到 {len(products)} 个商品")
    for i, p in enumerate(products[:5]):
        print(f"  {i+1}. {p['title'][:60]}... | {p['price']} | {p['condition']}")


async def search_ebay(keyword: str, max_items: int = 20, site: str = "com") -> list:
    """
    eBay 关键词搜索

    Args:
        keyword: 搜索关键词
        max_items: 最大抓取数量
        site: eBay 站点 (com, co.uk, de, com.au)
    """
    domain_map = {
        "com": "https://www.ebay.com",
        "co.uk": "https://www.ebay.co.uk",
        "de": "https://www.ebay.de",
        "com.au": "https://www.ebay.com.au",
    }
    base_url = domain_map.get(site, f"https://www.ebay.{site}")
    search_url = f"{base_url}/sch/i.html?_nkw={keyword.replace(' ', '+')}"
    global _active_dataset_name, _active_max_items
    _active_dataset_name = f"ebay-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}"
    _active_max_items = max_items

    print(f"🔍 搜索 eBay.{site}: {keyword}")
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
        save_to_json(items_list, f"ebay_{keyword.replace(' ', '_')}", platform="ebay")
        save_to_csv(items_list, f"ebay_{keyword.replace(' ', '_')}", platform="ebay")

    print(f"🎯 总共抓取 {len(items_list)} 个 eBay 商品")
    return items_list


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="eBay 商品爬虫")
    parser.add_argument("--keyword", "-k", type=str, default="iphone", help="搜索关键词")
    parser.add_argument("--max-items", "-n", type=int, default=20, help="最大抓取数量")
    parser.add_argument("--site", "-s", type=str, default="com", help="eBay 站点")
    args = parser.parse_args()

    asyncio.run(search_ebay(args.keyword, args.max_items, args.site))

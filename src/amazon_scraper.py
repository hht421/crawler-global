"""
Amazon 商品爬虫
基于 Crawlee + Playwright，支持关键词搜索、商品详情、评论抓取

使用方式:
    python -m src.amazon_scraper --keyword "laptop" --max-items 20
"""
import asyncio
import argparse
from datetime import datetime
from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext
from crawlee.router import Router
from crawlee.storages import Dataset
from src.utils import save_to_json, save_to_csv

router = Router[PlaywrightCrawlingContext]()
_active_dataset_name = "amazon-latest"
_active_max_items = 20


@router.default_handler
async def default_handler(context: PlaywrightCrawlingContext) -> None:
    """默认处理：提取搜索结果页的商品信息"""
    page = context.page
    await page.wait_for_selector('[data-component-type="s-search-result"]', timeout=10000)
    await page.wait_for_selector('[data-component-type="s-search-result"] h2, [data-component-type="s-search-result"] .s-image', timeout=10000)

    products = await page.evaluate("""(maxItems) => {
        const items = document.querySelectorAll('[data-component-type="s-search-result"]');
        return Array.from(items).slice(0, maxItems).map(item => {
            const imageEl = item.querySelector('.s-image');
            const titleEl = item.querySelector('[data-cy="title-recipe"] h2 span') ||
                            item.querySelector('h2 span') ||
                            item.querySelector('a[aria-label][href*="/dp/"]');
            const linkEl = titleEl?.closest?.('a') ||
                           item.querySelector('[data-cy="title-recipe"] a[href*="/dp/"]') ||
                           item.querySelector('a[href*="/dp/"]') ||
                           item.querySelector('a[href*="/gp/product/"]');
            const title = titleEl?.textContent?.trim() ||
                          item.querySelector('[data-cy="title-recipe"] h2')?.getAttribute('aria-label')?.trim() ||
                          item.querySelector('h2')?.getAttribute('aria-label')?.trim() ||
                          linkEl?.getAttribute('aria-label')?.trim() ||
                          imageEl?.alt?.trim() || '';
            const url = linkEl?.href || '';
            const price = item.querySelector('[data-cy="price-recipe"] .a-price .a-offscreen')?.textContent?.trim() ||
                          item.querySelector('.a-price .a-offscreen')?.textContent?.trim() ||
                          ((item.querySelector('.a-price-whole')?.textContent?.trim() || '') +
                           (item.querySelector('.a-price-fraction')?.textContent?.trim() || ''));
            const rating = item.querySelector('[data-cy="reviews-block"] .a-icon-alt')?.textContent?.trim() ||
                           item.querySelector('.a-icon-alt')?.textContent?.trim() || '';
            const reviews = item.querySelector('.a-size-base.s-underline-text')?.textContent?.trim() || '';
            const image = imageEl?.src || '';
            const asin = item.getAttribute('data-asin') || '';
            return { title, url, price, rating, reviews, image, asin };
        }).filter(item => item.title);
    }""", _active_max_items)

    # 存入 Dataset
    dataset = await Dataset.open(name=_active_dataset_name)
    for product in products:
        await dataset.push_data(product)

    print(f"✅ 提取到 {len(products)} 个商品")
    for i, p in enumerate(products[:5]):
        print(f"  {i+1}. {p['title'][:60]}... | 价格: {p['price']} | 评分: {p['rating']}")


@router.handler("product_detail")
async def product_detail_handler(context: PlaywrightCrawlingContext) -> None:
    """处理商品详情页"""
    page = context.page
    await page.wait_for_selector('#productTitle', timeout=10000)

    detail = await page.evaluate("""() => {
        const title = document.querySelector('#productTitle')?.textContent?.trim() || '';
        const price = document.querySelector('.a-price .a-offscreen')?.textContent?.trim() || '';
        const rating = document.querySelector('#acrPopover .a-icon-alt')?.textContent?.trim() || '';
        const reviews = document.querySelector('#acrCustomerReviewText')?.textContent?.trim() || '';
        const description = document.querySelector('#productDescription p')?.textContent?.trim() || '';
        const brand = document.querySelector('#bylineInfo')?.textContent?.trim() || '';
        const features = Array.from(document.querySelectorAll('#feature-bullets li span'))
            .map(el => el.textContent?.trim()).filter(Boolean);
        return { title, price, rating, reviews, description, brand, features };
    }""")

    dataset = await Dataset.open(name=_active_dataset_name)
    await dataset.push_data(detail)
    print(f"✅ 商品详情: {detail['title'][:60]}... | 价格: {detail['price']}")


async def search_amazon(keyword: str, max_items: int = 20, region: str = "com") -> None:
    """
    Amazon 关键词搜索

    Args:
        keyword: 搜索关键词
        max_items: 最大抓取数量
        region: 站点区域 (com, co.uk, de, co.jp, etc.)
    """
    domain = f"https://www.amazon.{region}" if region != "com" else "https://www.amazon.com"
    search_url = f"{domain}/s?k={keyword.replace(' ', '+')}"
    global _active_dataset_name, _active_max_items
    _active_dataset_name = f"amazon-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}"
    _active_max_items = max_items

    print(f"🔍 搜索 Amazon.{region}: {keyword}")
    print(f"📍 URL: {search_url}")

    crawler = PlaywrightCrawler(
        max_requests_per_crawl=max_items,
        headless=False,  # 设为 True 可后台运行
        request_handler=router,
    )

    await crawler.run([search_url])

    # 导出数据
    dataset = await Dataset.open(name=_active_dataset_name)
    items = await dataset.get_data()
    items_list = items.items if items else []

    if items_list:
        save_to_json(items_list, f"amazon_{keyword.replace(' ', '_')}", platform="amazon")
        save_to_csv(items_list, f"amazon_{keyword.replace(' ', '_')}", platform="amazon")

    print(f"🎯 总共抓取 {len(items_list)} 个 Amazon 商品")
    return items_list


async def get_product_detail(asin: str, region: str = "com") -> dict:
    """获取单个商品详情"""
    global _active_dataset_name
    domain = f"https://www.amazon.{region}" if region != "com" else "https://www.amazon.com"
    url = f"{domain}/dp/{asin}"
    _active_dataset_name = f"amazon-detail-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}"

    print(f"📦 获取商品详情: {asin}")

    crawler = PlaywrightCrawler(
        max_requests_per_crawl=1,
        headless=False,
        request_handler=router,
    )

    await crawler.run([{"url": url, "label": "product_detail"}])

    dataset = await Dataset.open(name=_active_dataset_name)
    items = await dataset.get_data()
    items_list = items.items if items else []
    return items_list[0] if items_list else {}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Amazon 商品爬虫")
    parser.add_argument("--keyword", "-k", type=str, default="laptop", help="搜索关键词")
    parser.add_argument("--max-items", "-n", type=int, default=20, help="最大抓取数量")
    parser.add_argument("--region", "-r", type=str, default="com", help="站点区域 (com, co.uk, de, co.jp)")
    parser.add_argument("--asin", "-a", type=str, default="", help="直接抓取指定 ASIN 的商品详情")
    args = parser.parse_args()

    if args.asin:
        asyncio.run(get_product_detail(args.asin, args.region))
    else:
        asyncio.run(search_amazon(args.keyword, args.max_items, args.region))

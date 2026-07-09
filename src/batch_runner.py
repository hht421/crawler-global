import asyncio
import json
import random
import re
from pathlib import Path
from urllib.parse import urlparse

from src.amazon_scraper import get_product_detail, search_amazon
from src.ebay_scraper import search_ebay
from src.utils import save_to_csv, save_to_json
from src.walmart_scraper import search_walmart


ASIN_PATTERN = re.compile(r"(?:/dp/|/gp/product/)([A-Z0-9]{10})(?:[/?]|$)")


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _load_config(config_path: str | Path) -> dict:
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"批量任务文件不存在: {path}")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _is_enabled(value, default: bool = True) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() not in {"0", "false", "no", "off"}


def _maybe_shuffle(items: list, enabled: bool) -> list:
    items = list(items)
    if enabled and len(items) > 1:
        random.shuffle(items)
    return items


async def _random_delay(defaults: dict) -> None:
    min_delay = float(defaults.get("min_delay_seconds", 2))
    max_delay = float(defaults.get("max_delay_seconds", 6))
    if max_delay <= 0:
        return
    if min_delay < 0:
        min_delay = 0
    if max_delay < min_delay:
        max_delay = min_delay
    delay = random.uniform(min_delay, max_delay)
    print(f"随机等待 {delay:.1f}s")
    await asyncio.sleep(delay)


def extract_amazon_asin(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    if re.fullmatch(r"[A-Z0-9]{10}", value):
        return value

    parsed = urlparse(value)
    target = parsed.path if parsed.scheme else value
    match = ASIN_PATTERN.search(target)
    return match.group(1) if match else ""


async def run_batch(config_path: str | Path = "batch_tasks.json") -> dict:
    config = _load_config(config_path)
    defaults = config.get("defaults", {})
    summary = {
        "search_tasks": 0,
        "product_tasks": 0,
        "items": 0,
        "errors": [],
    }
    shuffle_tasks = _is_enabled(defaults.get("shuffle_tasks"), default=True)

    for task in _maybe_shuffle(config.get("searches", []), shuffle_tasks):
        platform = task.get("platform", "").lower().strip()
        keywords = _maybe_shuffle(_as_list(task.get("keywords", task.get("keyword"))), shuffle_tasks)
        max_items = int(task.get("max_items", defaults.get("max_items", 20)))

        for keyword in keywords:
            keyword = str(keyword).strip()
            if not keyword:
                continue

            try:
                await _random_delay(defaults)
                print(f"\n=== 批量搜索: {platform} / {keyword} ===")
                if platform == "amazon":
                    region = task.get("region", defaults.get("amazon_region", "com"))
                    items = await search_amazon(keyword, max_items=max_items, region=region)
                elif platform == "ebay":
                    site = task.get("site", defaults.get("ebay_site", "com"))
                    items = await search_ebay(keyword, max_items=max_items, site=site)
                elif platform == "walmart":
                    items = await search_walmart(keyword, max_items=max_items)
                else:
                    raise ValueError(f"不支持的搜索平台: {platform}")

                summary["search_tasks"] += 1
                summary["items"] += len(items or [])
            except Exception as exc:
                message = f"搜索失败: platform={platform}, keyword={keyword}, error={exc}"
                print(message)
                summary["errors"].append(message)

    product_details = []
    for task in _maybe_shuffle(config.get("products", []), shuffle_tasks):
        platform = task.get("platform", "").lower().strip()
        if platform != "amazon":
            message = f"商品详情暂只支持 Amazon: platform={platform}"
            print(message)
            summary["errors"].append(message)
            continue

        region = task.get("region", defaults.get("amazon_region", "com"))
        candidates = _maybe_shuffle(_as_list(task.get("asins")) + _as_list(task.get("urls")), shuffle_tasks)
        for candidate in candidates:
            asin = extract_amazon_asin(str(candidate))
            if not asin:
                message = f"无法从 Amazon 商品地址/ASIN 解析 ASIN: {candidate}"
                print(message)
                summary["errors"].append(message)
                continue

            try:
                await _random_delay(defaults)
                print(f"\n=== 批量商品详情: amazon / {asin} ===")
                detail = await get_product_detail(asin, region=region)
                if detail:
                    detail["asin"] = asin
                    product_details.append(detail)
                    summary["product_tasks"] += 1
                    summary["items"] += 1
            except Exception as exc:
                message = f"商品详情失败: platform=amazon, asin={asin}, error={exc}"
                print(message)
                summary["errors"].append(message)

    if product_details:
        save_to_json(product_details, "amazon_product_details_batch", platform="amazon")
        save_to_csv(product_details, "amazon_product_details_batch", platform="amazon")

    return summary

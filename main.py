"""
Crawlee Global - international e-commerce crawler entry point.

Common usage:
  python main.py batch
  python main.py batch -c batch_tasks.json
  python main.py amazon -k "laptop" -n 20
  python main.py ebay -k "iphone" -n 20
  python main.py walmart -k "tv" -n 20
"""
import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.amazon_scraper import get_product_detail, search_amazon
from src.batch_runner import run_batch
from src.ebay_scraper import search_ebay
from src.walmart_scraper import search_walmart


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Crawlee Global - international e-commerce crawler",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py batch
  python main.py batch -c batch_tasks.json
  python main.py amazon -k "laptop" -n 20
  python main.py amazon --asin "B09S3HNMHF"
  python main.py ebay -k "iphone" -n 20 -s co.uk
  python main.py walmart -k "tv" -n 20
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="command")

    batch_parser = subparsers.add_parser("batch", help="run tasks from batch_tasks.json")
    batch_parser.add_argument(
        "--config",
        "-c",
        default="batch_tasks.json",
        help="batch task JSON file, default: batch_tasks.json",
    )

    amazon_parser = subparsers.add_parser("amazon", help="Amazon search or product detail")
    amazon_parser.add_argument("--keyword", "-k", type=str, default="laptop", help="search keyword")
    amazon_parser.add_argument("--max-items", "-n", type=int, default=20, help="max products")
    amazon_parser.add_argument("--region", "-r", type=str, default="com", help="Amazon region, e.g. com, co.uk, de")
    amazon_parser.add_argument("--asin", "-a", type=str, default="", help="fetch product detail by ASIN")

    ebay_parser = subparsers.add_parser("ebay", help="eBay search")
    ebay_parser.add_argument("--keyword", "-k", type=str, default="iphone", help="search keyword")
    ebay_parser.add_argument("--max-items", "-n", type=int, default=20, help="max products")
    ebay_parser.add_argument("--site", "-s", type=str, default="com", help="eBay site, e.g. com, co.uk, de")

    walmart_parser = subparsers.add_parser("walmart", help="Walmart search")
    walmart_parser.add_argument("--keyword", "-k", type=str, default="tv", help="search keyword")
    walmart_parser.add_argument("--max-items", "-n", type=int, default=20, help="max products")

    return parser


async def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        print("\nTip: run `python main.py batch` after editing batch_tasks.json.")
        return

    print("=" * 60)
    print(f"Crawlee Global - {args.command.upper()}")
    print("=" * 60)

    if args.command == "batch":
        summary = await run_batch(args.config)
        print("\nBatch finished:")
        print(f"  search tasks: {summary['search_tasks']}")
        print(f"  product tasks: {summary['product_tasks']}")
        print(f"  total items: {summary['items']}")
        print(f"  errors: {len(summary['errors'])}")
        return

    if args.command == "amazon":
        if args.asin:
            detail = await get_product_detail(args.asin, args.region)
            print(f"\nAmazon product detail:\n{detail}")
        else:
            await search_amazon(args.keyword, args.max_items, args.region)
    elif args.command == "ebay":
        await search_ebay(args.keyword, args.max_items, args.site)
    elif args.command == "walmart":
        await search_walmart(args.keyword, args.max_items)

    print("\nDone.")


if __name__ == "__main__":
    asyncio.run(main())

# Crawlee Global

国际电商爬虫，基于 Crawlee + Playwright。支持 Amazon、eBay、Walmart 搜索；Amazon 支持商品详情。

## 推荐启动方式：批量任务

以后优先改 `batch_tasks.json`，然后运行：

```bash
python main.py batch
```

指定其他任务文件：

```bash
python main.py batch -c batch_tasks.json
```

`batch_tasks.json` 示例：

```json
{
  "defaults": {
    "max_items": 20,
    "amazon_region": "com",
    "ebay_site": "com"
  },
  "searches": [
    {
      "platform": "amazon",
      "keywords": ["laptop", "wireless mouse"],
      "region": "com",
      "max_items": 20
    },
    {
      "platform": "ebay",
      "keywords": ["iphone"],
      "site": "com",
      "max_items": 20
    },
    {
      "platform": "walmart",
      "keywords": ["tv"],
      "max_items": 20
    }
  ],
  "products": [
    {
      "platform": "amazon",
      "asins": ["B09S3HNMHF"],
      "urls": [],
      "region": "com"
    }
  ]
}
```

说明：

- `searches` 用来批量搜索商品。
- `keywords` 可以写一个或多个搜索词。
- `products` 用来批量抓 Amazon 商品详情。
- Amazon 商品详情可以填 `asins`，也可以把商品链接填到 `urls`。
- 批量结果仍会自动保存到 `data/amazon/`、`data/ebay/`、`data/walmart/`。

## 单次运行

```bash
python main.py amazon -k "laptop" -n 20
python main.py amazon -k "laptop" -n 20 -r co.uk
python main.py amazon --asin "B09S3HNMHF"
python main.py ebay -k "iphone" -n 20
python main.py ebay -k "iphone" -n 20 -s co.uk
python main.py walmart -k "tv" -n 20
```

## 安装

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## 输出目录

- `data/amazon/`
- `data/ebay/`
- `data/walmart/`

每次抓取会输出 JSON 和 CSV。

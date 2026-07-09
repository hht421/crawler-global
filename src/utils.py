"""
通用工具函数
"""
import json
import csv
import os
from datetime import datetime
from pathlib import Path

# 数据输出目录
DATA_DIR = Path(__file__).parent.parent / "data"


def ensure_data_dir():
    """确保数据目录存在"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR


def save_to_json(data: list, filename: str, platform: str = ""):
    """保存结果到 JSON 文件"""
    ensure_data_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dir_path = DATA_DIR / platform if platform else DATA_DIR
    dir_path.mkdir(parents=True, exist_ok=True)
    filepath = dir_path / f"{filename}_{timestamp}.json"
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"💾 数据已保存到: {filepath}")
    return filepath


def save_to_csv(data: list, filename: str, platform: str = ""):
    """保存结果到 CSV 文件"""
    if not data:
        print("⚠️ 没有数据可保存")
        return None
    ensure_data_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dir_path = DATA_DIR / platform if platform else DATA_DIR
    dir_path.mkdir(parents=True, exist_ok=True)
    filepath = dir_path / f"{filename}_{timestamp}.csv"
    keys = data[0].keys()
    with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(data)
    print(f"💾 数据已保存到: {filepath}")
    return filepath


def load_cookies_from_file(platform: str) -> list:
    """从文件加载 Cookie"""
    cookie_file = DATA_DIR / "cookies" / f"{platform}_cookies.json"
    if cookie_file.exists():
        with open(cookie_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

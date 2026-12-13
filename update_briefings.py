import json
import os
import re
from datetime import datetime, timezone, timedelta
import requests
from openai import OpenAI

# 使用东八区时间作为更新日期
NOW_CST = datetime.now(timezone(timedelta(hours=8)))
TODAY = NOW_CST.strftime("%Y-%m-%d")
FILE_PATH = "briefings.json"
WATCHLIST_PATH = "watchlist.json"
WATCHLIST_TTL_DAYS = 21  # 自动追踪词保留 21 天，过期自动移出

FIXED_GAMES = [
    "异环", "ANANTA", "绝区零", "鸣潮", "原神", "崩坏：星穹铁道",
    "胜利女神：妮姬", "明日方舟：终末地", "恋与深空", "无限暖暖",
    "蓝色星原：旅谣", "蔚蓝档案", "重返未来：1999"
]

BASE_QUERIES = [
    {
        "category_hint": "breaking_radar",
        "query": "world premiere OR reveal trailer OR announced OR The Game Awards OR State of Play OR Nintendo Direct RPG anime game",
        "include_domains": ["gematsu.com", "ign.com", "gamespot.com", "4gamer.net", "famitsu.com"],
        "max_results": 8,
    },
    {
        "category_hint": "game_update",
        "query": "Genshin Impact OR Honkai Star Rail OR Wuthering Waves OR Zenless Zone Zero OR NIKKE OR Love and Deepspace OR Infinity Nikki update news",
        "max_results": 7,
    },
    {
        "category_hint": "game_update",
        "query": "Neverness to Everness OR ANANTA OR Arknights Endfield OR Azur Promilia OR Blue Archive OR Reverse 1999 update news",
        "max_results": 7,
    },
    {
        "category_hint": "upcoming_acg",
        "query": "upcoming anime gacha RPG game release date beta test pre-registration",
        "max_results": 6,
    },
    {
        "category_hint": "global_market",
        "query": "gacha anime game collaboration OR VTuber OR influencer marketing OR pop-up store event",
        "max_results": 6,
    },
    {
        "category_hint": "mena_market",
        "query": "Saudi Arabia OR UAE OR MENA anime game OR gacha gaming event esports localization",
        "max_results": 6,
    },
]


def load_watchlist():
    if not os.path.exists(WATCHLIST_PATH):
        return []
    try:
        with open(WATCHLIST_PATH, "r", encoding="utf-8") as f:
            raw = json.load(f)
        cutoff = (NOW_CST - timedelta(days=WATCHLIST_TTL_DAYS)).strftime("%Y-%m-%d")
        return [x for x in raw if isinstance(x, dict) and x.get("topic") and x.get("added_at", "") >= cutoff]
    except Exception:
        return []


def save_watchlist(watchlist):
    with open(WATCHLIST_PATH, "w", encoding="utf-8") as f:
        json.dump(watchlist, f, ensure_ascii=False, indent=2)


def search_tavily(api_key: str, watchlist: list):
    queries = list(BASE_QUERIES)

    # 将 AI 自学习追踪池中的热词自动加入搜索
    if watchlist:
        topics = [x["topic"] for x in watchlist[:6]]
        dynamic_q = " OR ".join(f'"{t}"' for t in topics) + " game news update trailer"
        queries.append({
            "category_hint": "breaking_radar",
            "query": dynamic_q,
            "max_results": 6,
        })

    all_results = []
    seen_urls = set()

    for q_cfg in queries:
        payload = {
            "api_key":

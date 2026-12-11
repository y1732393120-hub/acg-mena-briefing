import json
import os
import re
from datetime import datetime, timezone, timedelta
import requests
from openai import OpenAI

# 使用东八区时间作为更新日期
TODAY = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d")
FILE_PATH = "briefings.json"

SEARCH_QUERIES = [
    ("game_update", "Genshin Impact OR Honkai Star Rail OR Wuthering Waves OR Zenless Zone Zero OR NIKKE OR Love and Deepspace OR Infinity Nikki update news"),
    ("game_update", "Neverness to Everness OR ANANTA OR Arknights Endfield OR Azur Promilia OR Blue Archive OR Reverse 1999 update news"),
    ("upcoming_acg", "upcoming anime gacha RPG game release date beta test pre-registration 2026"),
    ("global_market", "gacha anime game collaboration OR VTuber OR influencer marketing OR pop-up store event"),
    ("mena_market", "Saudi Arabia OR UAE OR MENA anime game OR gacha gaming event esports localization"),
]

def search_tavily(api_key: str):
    all_results = []
    seen_urls = set()
    for category_hint, query in SEARCH_QUERIES:
        resp = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "search_depth": "basic",
                "time_range": "week",
                "max_results": 7,
            },
            timeout=30,
        )
        resp.raise_for_status()
        for r in resp.json().get("results", []):
            url = r.get("url", "")
            if url.startswith("https://") and url not in seen_urls:
                seen_urls.add(url)
                all_results.append({
                    "category_hint": category_hint,
                    "title": r.get("title", ""),
                    "url": url,
                    "content": (r.get("content") or "")[:400],
                })
    return all_results, seen_urls

def extract_json_array(text: str):
    text = text.strip()
    match = re.search(r"\[.*\]", text, re.S)
    if not match:
        raise ValueError("模型未返回有效的 JSON 数组")
    return json.loads(match.group(0))

def main():
    tavily_key = os.environ.get("TAVILY_API_KEY")
    deepseek_key = os.environ.get("DEEPSEEK_API_KEY")
    if not tavily_key or not deepseek_key:
        raise RuntimeError("请检查 GitHub Secrets 中是否已配置 TAVILY_API_KEY 和 DEEPSEEK_API_KEY")

    raw_results, allowed_urls = search_tavily(tavily_key)
    if not raw_results:
        print("本次未搜索到新资讯。")
        return

    prompt = f"""
今天是 {TODAY}。以下是刚刚从海外实时抓取的原始网页资讯列表（JSON 格式）：
{json.dumps(raw_results, ensure_ascii=False)}

请你从中筛选出 6 到 10 条最有价值的真实资讯，翻译并整理为中文 JSON 数组返回。
严格遵守以下规则：
1. category 字段只能取以下 4 个值之一：
   - "game_update"（重点追踪 13 款二游：异环、ANANTA、绝区零、鸣潮、原神、崩坏：星穹铁道、胜利女神：妮姬、明日方舟：终末地、恋与深空、无限暖暖、蓝色星原：旅谣、蔚蓝档案、重返未来：1999）
   - "upcoming_acg"（即将上线的二次元新游定档/测试/预约）
   - "global_market"（全球市场动作：网红/KOL/VTuber 合作、跨界联动、线下活动）
   - "mena_market"（中东 GCC 沙特/阿联酋及阿语市场动态、本地化、线下活动或 KOL 营销）
2. url 字段必须原封不动使用上面原始列表中的 url，严禁修改或编造任何链接。
3. 拒绝空洞套话，title 和 summary 必须写出具体事实（版本号、角色、时间、联名方、KOL 名称或城市）。
4. game 字段尽量统一使用上述 13 款游戏的标准中文名，方便网页筛选。
5. 只输出纯 JSON 数组，不要输出任何额外解释，格式如下：
[
  {{
    "id": "简短英文唯一标识-{TODAY}",
    "date": "{TODAY}",
    "category": "game_update",
    "region": "全球 / 日韩 / 欧美 / 沙特与阿联酋",
    "game": "游戏名或机构名",
    "title": "一句话中文具体事实标题",
    "summary": "2 句话以内的中文核心事实摘要",
    "url": "必须与原始列表完全一致的 https:// 链接",
    "source_name": "来源媒体或官网名称"
  }}
]
"""

    client = OpenAI(api_key=deepseek_key, base_url="https://api.deepseek.com")
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "你是一个严谨的海外二次元与游戏市场情报编辑，只输出合法的 JSON 数组。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )

    new_items = extract_json_array(response.choices[0].message.content)
    valid_new = [
        item for item in new_items
        if isinstance(item, dict)
        and item.get("url") in allowed_urls
        and item.get("title")
    ]

    if os.path.exists(FILE_PATH):
        with open(FILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"updated_at": TODAY, "items": []}

    existing_items = data.get("items", [])
    seen_urls = {x.get("url") for x in existing_items}
    seen_ids = {x.get("id") for x in existing_items}

    added = 0
    for item in valid_new:
        if item["url"] not in seen_urls and item.get("id") not in seen_ids:
            existing_items.insert(0, item)
            seen_urls.add(item["url"])
            seen_ids.add(item["id"])
            added += 1

    existing_items.sort(key=lambda x: x.get("date", ""), reverse=True)
    data["updated_at"] = TODAY
    data["items"] = existing_items

    with open(FILE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"更新完成：搜索到 {len(raw_results)} 条原始结果，新增入库 {added} 条，总计 {len(existing_items)} 条。")

if __name__ == "__main__":
    main()

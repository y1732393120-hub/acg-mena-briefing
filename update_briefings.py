import json
import os
import re
from datetime import datetime, timezone, timedelta
from google import genai
from google.genai import types

# 使用东八区时间作为更新日期
TODAY = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d")
FILE_PATH = "briefings.json"

PROMPT = f"""
今天是 {TODAY}。请你联网搜索最近 48 小时内的真实公开资讯，整理为 JSON 数组返回。
严格遵守以下要求：
1. 覆盖四个板块（category 字段只能取以下 4 个值之一）：
   - "game_update"：重点二游近期更新，重点追踪以下 13 款产品：
     异环、ANANTA、绝区零、鸣潮、原神、崩坏：星穹铁道、胜利女神：妮姬、明日方舟：终末地、恋与深空、无限暖暖、蓝色星原：旅谣、蔚蓝档案、重返未来：1999
   - "upcoming_acg"：即将上线的二次元新游（定档、测试招募、预约、PV 发布等）
   - "global_market"：二游全球市场动作，重点关注品牌/IP 跨界联动、海外网红/KOL/VTuber 合作推广、线下展会、快闪店及社媒破圈事件
   - "mena_market"：中东 GCC（沙特、阿联酋为主）及阿语市场的二次元/游戏发行、本地网红/KOL 营销、线下活动、本地化合作与生态动态
2. 拒绝任何空洞套话、趋势废话或编造内容，每条必须包含具体事实（时间、版本号、角色名、合作网红/KOL 名称、联名品牌或具体活动城市）。
3. 每条必须附带 100% 真实、完整、以 https:// 开头的可访问原文链接（url 字段），找不到真实链接的条目直接丢弃。
4. 总共输出 6 到 10 条最有价值的新动态，尽量兼顾不同板块。
5. game 字段请尽量统一使用上述中文游戏名（如“胜利女神：妮姬”、“恋与深空”等），方便网页端筛选。
6. 只输出纯 JSON 数组，不要加任何解释文字，格式如下：
[
  {{
    "id": "简短英文唯一标识-日期",
    "date": "{TODAY}",
    "category": "game_update",
    "region": "具体区域，如 全球 / 日韩 / 沙特与阿联酋",
    "game": "游戏名或新游名称",
    "title": "一句话具体事实标题（中文）",
    "summary": "2 句话以内的核心事实摘要（中文）",
    "url": "https://真实完整链接",
    "source_name": "来源媒体或官网名称"
  }}
]
"""

def extract_json_array(text: str):
    text = text.strip()
    match = re.search(r"\[.*\]", text, re.S)
    if not match:
        raise ValueError("模型未返回有效的 JSON 数组")
    return json.loads(match.group(0))

def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("未检测到 GEMINI_API_KEY 环境变量")

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=PROMPT,
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}],
            temperature=0.2,
        ),
    )

    new_items = extract_json_array(response.text)
    valid_new = [
        item for item in new_items
        if isinstance(item, dict)
        and isinstance(item.get("url"), str)
        and item["url"].startswith("https://")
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

    print(f"更新完成：新增 {added} 条，总计 {len(existing_items)} 条。")

if __name__ == "__main__":
    main()

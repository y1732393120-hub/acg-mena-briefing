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
WATCHLIST_TTL_DAYS = 21  # AI 自动追踪词保留 21 天

FIXED_GAMES = [
    "异环", "ANANTA", "绝区零", "鸣潮", "原神", "崩坏：星穹铁道",
    "胜利女神：妮姬", "明日方舟：终末地", "恋与深空", "无限暖暖",
    "蓝色星原：旅谣", "蔚蓝档案", "重返未来：1999"
]

BASE_QUERIES = [
    {
        "category_hint": "breaking_radar",
        "topic": "news",
        "query": "The Game Awards State of Play Nintendo Direct Summer Game Fest biggest new game announcements world premiere trailers",
        "max_results": 10,
    },
    {
        "category_hint": "breaking_radar",
        "topic": "news",
        "query": "new AAA action RPG open world anime JRPG game reveal trailer announced release date",
        "include_domains": ["gematsu.com", "ign.com", "gamespot.com", "videogameschronicle.com", "eurogamer.net", "automaton-media.com"],
        "max_results": 8,
    },
    {
        "category_hint": "game_update",
        "topic": "general",
        "query": "Genshin Impact Honkai Star Rail Wuthering Waves Zenless Zone Zero NIKKE Love and Deepspace Infinity Nikki update news",
        "max_results": 7,
    },
    {
        "category_hint": "game_update",
        "topic": "general",
        "query": "Neverness to Everness ANANTA Arknights Endfield Azur Promilia Blue Archive Reverse 1999 update news",
        "max_results": 7,
    },
    {
        "category_hint": "upcoming_acg",
        "topic": "general",
        "query": "upcoming anime gacha RPG game release date beta test pre-registration",
        "max_results": 6,
    },
    {
        "category_hint": "global_market",
        "topic": "general",
        "query": "gacha anime game collaboration VTuber influencer marketing pop-up store event",
        "max_results": 6,
    },
    {
        "category_hint": "mena_market",
        "topic": "general",
        "query": "Saudi Arabia UAE MENA anime game gacha gaming event esports localization",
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


def format_watchlist_display(watchlist):
    result = []
    for x in watchlist:
        en = x.get("topic", "").strip()
        cn = x.get("cn", "").strip()
        if cn and cn.lower() != en.lower():
            result.append(f"{cn} ({en})")
        else:
            result.append(en)
    return result


def search_tavily(api_key: str, watchlist: list):
    queries = list(BASE_QUERIES)

    # 将 AI 自学习追踪池中的热词自动加入新闻搜索
    if watchlist:
        topics = [x["topic"] for x in watchlist[:5]]
        dynamic_q = " ".join(topics) + " game news update"
        queries.append({
            "category_hint": "breaking_radar",
            "topic": "news",
            "query": dynamic_q,
            "max_results": 6,
        })

    all_results = []
    seen_urls = set()

    for q_cfg in queries:
        payload = {
            "api_key": api_key,
            "query": q_cfg["query"],
            "topic": q_cfg.get("topic", "general"),
            "search_depth": "basic",
            "time_range": "week",
            "max_results": q_cfg.get("max_results", 6),
        }
        if q_cfg.get("include_domains"):
            payload["include_domains"] = q_cfg["include_domains"]

        resp = requests.post("https://api.tavily.com/search", json=payload, timeout=30)
        resp.raise_for_status()
        for r in resp.json().get("results", []):
            url = r.get("url", "")
            if url.startswith("https://") and url not in seen_urls:
                seen_urls.add(url)
                all_results.append({
                    "category_hint": q_cfg["category_hint"],
                    "title": r.get("title", ""),
                    "url": url,
                    "content": (r.get("content") or "")[:450],
                })
    return all_results, seen_urls


def extract_json_object(text: str):
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("模型未返回有效的 JSON 对象")
    return json.loads(match.group(0))


def main():
    tavily_key = os.environ.get("TAVILY_API_KEY")
    deepseek_key = os.environ.get("DEEPSEEK_API_KEY")
    if not tavily_key or not deepseek_key:
        raise RuntimeError("请检查 GitHub Secrets 中是否已配置 TAVILY_API_KEY 和 DEEPSEEK_API_KEY")

    watchlist = load_watchlist()
    raw_results, allowed_urls = search_tavily(tavily_key, watchlist)
    if not raw_results:
        print("本次未搜索到新资讯。")
        save_watchlist(watchlist)
        return

    prompt = f"""
今天是 {TODAY}。以下是刚刚从全球一线游戏媒体和海外搜索抓取的原始资讯列表（JSON 格式）：
{json.dumps(raw_results, ensure_ascii=False)}

请你作为资深游戏行业战略分析师，从中筛选出 10 到 14 条最有价值的真实资讯，翻译并整理为中文 JSON 对象返回。
严格遵守以下规则：
1. category 字段只能取以下 5 个值之一：
   - "breaking_radar"：【最高优先级，必须挑选 4 到 6 条】全球游戏前沿重磅雷达。
     * 优先收录：TGA 等全球顶级展会公布的重磅新作、高规格二次元新作、中重度跨端 RPG/开放世界/3A 大作首发（如《女神异闻录6》《巫师4》《最终幻想》《生化奇兵》《战神》等大厂动向），以及行业投融资/战略大事件。
     * 严格排除：纯休闲/超休闲手游、无名小作坊独立恶搞游戏、纯攻略/打折促销水文。
   - "game_update"：常规重点追踪的 13 款二游更新（{"、".join(FIXED_GAMES)}）。
   - "upcoming_acg"：即将上线的中重度二次元新游定档/测试/预约。
   - "global_market"：全球市场动作（网红/KOL/VTuber 合作、跨界联动、线下活动）。
   - "mena_market"：中东 GCC（沙特/阿联酋）及阿语市场动态、本地化、线下活动或 KOL 营销。
2. 【强制中英双语】：
   - game 字段：13 款重点二游直接用标准中文名；其他所有海外新作、大作或厂商，**必须给出中文译名并附带英文原名**，格式为 `中文名（English Name）`（例如：`女神异闻录6（Persona 6）`、`巫师4（The Witcher 4）`），严禁只写纯英文！
   - title 和 summary 中提到的英文游戏名，首次出现时也必须配上中文译名。
3. 【强制输出行业洞察（Insight）】：
   - summary 字段不能只做新闻复读机，必须采用两段式结构：`具体核心事实（时间/平台/内容）。💡 洞察：一句话点破其商业价值、赛道竞争冲击、IP 破圈信号或大厂战略意图。`
4. url 字段必须原封不动使用上面原始列表中的 url，严禁修改或编造任何链接。
5. 自学习追踪池（new_watchlist_topics）：仅从 breaking_radar 中提取 1 到 3 个高规格二次元新作、中重度 RPG 或 3A 大作，每个必须同时提供英文官方名（en）和中文译名（cn）。
6. 只输出纯 JSON 对象，不要输出任何额外解释，格式如下：
{{
  "items": [
    {{
      "id": "简短英文唯一标识-{TODAY}",
      "date": "{TODAY}",
      "category": "breaking_radar",
      "region": "全球 / 日韩 / 欧美 / 沙特与阿联酋",
      "game": "女神异闻录6（Persona 6）",
      "title": "一句话中文具体事实标题",
      "summary": "ATLUS 在 TGA 2026 正式首曝《女神异闻录6》（Persona 6）先导预告。💡 洞察：作为日式潮酷 RPG 标杆，其新作动向将直接影响未来两年二次元都市题材的美术与叙事风向标。",
      "url": "必须与原始列表完全一致的 https:// 链接",
      "source_name": "来源媒体或官网名称"
    }}
  ],
  "new_watchlist_topics": [
    {{"en": "Persona 6", "cn": "女神异闻录6"}}
  ]
}}
"""

    client = OpenAI(api_key=deepseek_key, base_url="https://api.deepseek.com")
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "你是一个专注于二次元与中重度 3A/跨端大作的全球游戏行业战略分析师，擅长提炼商业洞察，所有海外游戏必配中文译名，只输出合法的 JSON 对象。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.25,
    )

    parsed = extract_json_object(response.choices[0].message.content)
    new_items = parsed.get("items", [])
    new_topics = parsed.get("new_watchlist_topics", [])

    # 更新 AI 自学习追踪池（支持中英双语展示，去重，最多保留 8 个）
    existing_topics_lower = {x["topic"].lower() for x in watchlist}
    for t in new_topics:
        if isinstance(t, dict) and t.get("en"):
            clean_en = str(t["en"]).strip()
            clean_cn = str(t.get("cn") or "").strip()
        elif isinstance(t, str):
            clean_en = t.strip()
            clean_cn = ""
        else:
            continue

        if 2 <= len(clean_en) <= 45 and clean_en.lower() not in existing_topics_lower:
            watchlist.insert(0, {"topic": clean_en, "cn": clean_cn, "added_at": TODAY})
            existing_topics_lower.add(clean_en.lower())

    watchlist = watchlist[:8]
    save_watchlist(watchlist)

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
    data["watchlist"] = format_watchlist_display(watchlist)
    data["items"] = existing_items

    with open(FILE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"更新完成：原始结果 {len(raw_results)} 条，新增入库 {added} 条，当前动态追踪词：{data['watchlist']}")


if __name__ == "__main__":
    main()

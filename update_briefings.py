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

GENERIC_NAMES = {"行业动态", "全球市场", "中东市场", "游戏行业", "新游动态", "未知", ""}

BASE_QUERIES = [
    # 1. 全球重磅展会与前沿大作雷达
    {
        "category_hint": "breaking_radar",
        "topic": "news",
        "query": "The Game Awards State of Play Nintendo Direct new AAA anime RPG open world reveal trailer",
        "max_results": 9,
    },
    {
        "category_hint": "breaking_radar",
        "topic": "news",
        "query": "new AAA action RPG open world anime JRPG game reveal trailer announced release date",
        "include_domains": ["gematsu.com", "ign.com", "gamespot.com", "videogameschronicle.com", "automaton-media.com"],
        "max_results": 7,
    },
    # 2. 中文深度文化与测评雷达（触乐 / 机核 / 游研社）
    {
        "category_hint": "breaking_radar",
        "topic": "general",
        "query": "新游 测评 试玩 访谈 行业观察 二次元 3A 游戏",
        "include_domains": ["chuapp.com", "gcores.com", "yystv.cn"],
        "max_results": 6,
    },
    # 3. 上游商业数据与榜单异动雷达（七麦 / 点点 / Sensor Tower / AppMagic）
    {
        "category_hint": "global_market",
        "topic": "general",
        "query": "七麦数据 OR 点点数据 OR Sensor Tower OR AppMagic 二次元 手游 流水 创新高 畅销榜 收入",
        "max_results": 7,
    },
    # 4. 国内产业媒体与深度复盘雷达（葡萄 / 茶馆 / 竞核 / 罗斯基 / 手游矩阵 / 水母花生）
    {
        "category_hint": "global_market",
        "topic": "general",
        "query": "游戏 复盘 商业化 出海 二次元 竞核 罗斯基 手游矩阵 水母花生 游戏葡萄",
        "max_results": 7,
    },
    # 5. 重点二游版本福利与社区归因雷达（TapTap / NGA / B站 福利/立绘/卡池）
    {
        "category_hint": "game_update",
        "topic": "general",
        "query": "妮姬 鸣潮 原神 星穹铁道 绝区零 恋与深空 无限暖暖 版本 更新 福利 送立绘 卡池 流水",
        "max_results": 8,
    },
    # 6. 重点二游海外英文动态
    {
        "category_hint": "game_update",
        "topic": "general",
        "query": "Genshin Honkai Wuthering Waves Zenless NIKKE Love and Deepspace Infinity Nikki Arknights Endfield update",
        "max_results": 8,
    },
    # 7. 即将上线二次元新游（含中英双语）
    {
        "category_hint": "upcoming_acg",
        "topic": "general",
        "query": "异环 ANANTA 蓝色星原 明日方舟终末地 二重螺旋 新游 测试 定档 预约 anime gacha RPG release",
        "max_results": 7,
    },
    # 8. 全球 KOL 联动与中东 GCC 市场
    {
        "category_hint": "global_market",
        "topic": "general",
        "query": "anime gacha game collaboration VTuber influencer pop-up store event",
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


def normalize_sources(item: dict) -> list:
    sources = []
    seen = set()
    raw_sources = item.get("sources")
    if isinstance(raw_sources, list):
        for s in raw_sources:
            if isinstance(s, dict) and str(s.get("url", "")).startswith("https://"):
                u = s["url"].strip()
                if u not in seen:
                    seen.add(u)
                    sources.append({"name": (s.get("name") or "查看原文").strip(), "url": u})
    main_url = str(item.get("url", "")).strip()
    if main_url.startswith("https://") and main_url not in seen:
        seen.add(main_url)
        sources.insert(0, {"name": (item.get("source_name") or "查看原文").strip(), "url": main_url})
    return sources[:3]


def get_game_keys(game_str: str) -> set:
    if not game_str:
        return set()
    raw = game_str.strip()
    if raw in GENERIC_NAMES:
        return set()
    keys = set()
    outside = re.sub(r"[（(][^）)]*[）)]", "", raw).strip()
    cn_only = "".join(re.findall(r"[\u4e00-\u9fff0-9]+", outside))
    if len(cn_only) >= 2 and cn_only not in GENERIC_NAMES:
        keys.add(cn_only.lower())
    en_only = "".join(re.findall(r"[a-zA-Z0-9]+", raw)).lower()
    if len(en_only) >= 3:
        keys.add(en_only)
    return keys


def merge_same_game_items(items: list) -> list:
    merged = []
    for item in items:
        item["sources"] = normalize_sources(item)
        if item["sources"]:
            item["url"] = item["sources"][0]["url"]
            item["source_name"] = item["sources"][0]["name"]

        keys = get_game_keys(item.get("game", ""))
        matched = None
        if keys:
            for existing in merged:
                if (
                    existing.get("date") == item.get("date")
                    and existing.get("category") == item.get("category")
                    and (keys & get_game_keys(existing.get("game", "")))
                ):
                    matched = existing
                    break

        if matched:
            existing_urls = {s["url"] for s in matched["sources"]}
            for s in item["sources"]:
                if s["url"] not in existing_urls and len(matched["sources"]) < 3:
                    matched["sources"].append(s)
                    existing_urls.add(s["url"])
            # 保留信息量更完整、带洞察的摘要
            if "洞察" in item.get("summary", "") and "洞察" not in matched.get("summary", ""):
                matched["summary"] = item["summary"]
                matched["title"] = item["title"]
        else:
            merged.append(item)
    return merged


def search_tavily(api_key: str, watchlist: list):
    queries = list(BASE_QUERIES)
    if watchlist:
        topics = [x["topic"] for x in watchlist[:5]]
        queries.append({
            "category_hint": "breaking_radar",
            "topic": "news",
            "query": " ".join(topics) + " game news update",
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
                    "content": (r.get("content") or "")[:1200],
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
今天是 {TODAY}。以下是刚刚从全球一线游戏媒体、商业数据平台（七麦/点点/Sensor Tower/AppMagic）及国内核心行业媒体抓取的原始资讯列表（JSON 格式）：
{json.dumps(raw_results, ensure_ascii=False)}

请你作为资深游戏行业战略分析师，从中筛选并整合成 12 到 15 条高价值简报，返回纯 JSON 对象。
严格遵守以下规则：
1. 【同游戏自动合并】：如果多条原始资讯报道的是**同一款游戏的同一事件或同期动态**，请务必合并为**1 条**输出，整合各篇核心事实，并把多个来源放入 `sources` 数组中（最多放 2~3 个不同媒体的链接），绝不输出重复卡片！
2. category 字段只能取以下 5 个值之一：
   - "breaking_radar"：【必须挑选 4 到 6 条】全球游戏前沿重磅与深度观察雷达（TGA 等顶级展会新作、高规格二次元新作、中重度跨端 RPG/3A 大作、以及触乐/机核/游研社/游戏葡萄的深度测评与产业复盘）。严格排除休闲小游戏和打折水文。
   - "game_update"：常规重点追踪的 13 款二游更新与商业里程碑（{"、".join(FIXED_GAMES)}）。
   - "upcoming_acg"：即将上线的中重度二次元新游定档/测试/预约。
   - "global_market"：全球市场动作（七麦/点点/Sensor Tower 流水榜单异动、出海买量复盘、KOL/VTuber 合作与跨界联动）。
   - "mena_market"：中东 GCC（沙特/阿联酋）及阿语市场动态、本地化与线下活动。
3. 【强制中英双语】：
   - game 字段：13 款重点二游用标准中文名；其他海外新作或厂商必须写 `中文名（English Name）`（如 `巫师4（The Witcher 4）`），严禁只写纯英文。
4. 【数据 + 归因洞察（Insight）】：
   - summary 字段采用两段式：`具体核心事实（如果涉及流水或热度上涨，必须结合同步抓取到的版本更新、送立绘/福利或新卡池说明原因）。💡 洞察：一句话点破商业价值、赛道竞争冲击或大厂战略意图。`
5. 所有 url 必须原封不动使用原始列表中的 url，严禁修改或编造。
6. 自学习追踪池（new_watchlist_topics）：从 breaking_radar 中提取 1 到 3 个高规格二次元新作或 3A 大作，同时提供英文名（en）和中文译名（cn）。
7. 只输出纯 JSON 对象，格式如下：
{{
  "items": [
    {{
      "id": "简短英文唯一标识-{TODAY}",
      "date": "{TODAY}",
      "category": "breaking_radar",
      "region": "全球 / 中国 / 日韩 / 欧美 / 沙特与阿联酋",
      "game": "巫师4（The Witcher 4）",
      "title": "一句话中文具体事实标题",
      "summary": "具体核心事实与归因。💡 洞察：一句话点破商业价值或行业趋势。",
      "url": "主来源 https:// 链接",
      "source_name": "主来源媒体名",
      "sources": [
        {{"name": "来源媒体1", "url": "必须与原始列表一致的 https:// 链接1"}},
        {{"name": "来源媒体2", "url": "必须与原始列表一致的 https:// 链接2"}}
      ]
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
            {"role": "system", "content": "你是一个专注于二次元与中重度 3A 大作的全球游戏行业战略分析师，擅长将商业榜单异动与版本运营福利做归因整合，会自动合并同一游戏的重复报道，所有海外游戏必配中文译名，只输出合法的 JSON 对象。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.25,
    )

    parsed = extract_json_object(response.choices[0].message.content)
    new_items = parsed.get("items", [])
    new_topics = parsed.get("new_watchlist_topics", [])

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

    valid_new = []
    for item in new_items:
        if not isinstance(item, dict) or not item.get("title"):
            continue
        # 严格校验所有来源链接均来自原始搜索结果
        raw_srcs = item.get("sources") if isinstance(item.get("sources"), list) else []
        clean_srcs = [
            {"name": str(s.get("name") or "查看原文").strip(), "url": s["url"].strip()}
            for s in raw_srcs
            if isinstance(s, dict) and str(s.get("url", "")).strip() in allowed_urls
        ]
        main_u = str(item.get("url", "")).strip()
        if main_u in allowed_urls and all(s["url"] != main_u for s in clean_srcs):
            clean_srcs.insert(0, {"name": str(item.get("source_name") or "查看原文").strip(), "url": main_u})
        if clean_srcs:
            item["sources"] = clean_srcs[:3]
            item["url"] = clean_srcs[0]["url"]
            item["source_name"] = clean_srcs[0]["name"]
            valid_new.append(item)

    if os.path.exists(FILE_PATH):
        with open(FILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"updated_at": TODAY, "items": []}

    existing_items = data.get("items", [])
    seen_urls = set()
    for ex in existing_items:
        for s in normalize_sources(ex):
            seen_urls.add(s["url"])

    before_count = len(existing_items)
    for item in valid_new:
        if any(s["url"] not in seen_urls for s in item["sources"]):
            existing_items.insert(0, item)
            for s in item["sources"]:
                seen_urls.add(s["url"])

    # 对新旧所有条目执行同游戏自动合并去重
    merged_items = merge_same_game_items(existing_items)
    merged_items.sort(key=lambda x: x.get("date", ""), reverse=True)

    data["updated_at"] = TODAY
    data["watchlist"] = format_watchlist_display(watchlist)
    data["items"] = merged_items

    with open(FILE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"更新完成：原始结果 {len(raw_results)} 条，合并后总库 {len(merged_items)} 条（原 {before_count} 条），当前追踪：{data['watchlist']}")


if __name__ == "__main__":
    main()

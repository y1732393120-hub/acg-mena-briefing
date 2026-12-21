import json
import os
import re
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
import requests
from openai import OpenAI

# 使用东八区时间
CST = timezone(timedelta(hours=8))
NOW_CST = datetime.now(CST)
TODAY = NOW_CST.strftime("%Y-%m-%d")

FILE_PATH = "briefings.json"
WATCHLIST_PATH = "watchlist.json"
WATCHLIST_TTL_DAYS = 10   # 追踪词保留缩短为 10 天，加速轮换旧展会热游
HISTORY_DEDUP_DAYS = 14   # 跨天去重记忆窗口（14 天内不重复发同一事件）

FIXED_GAMES = [
    "异环", "ANANTA", "绝区零", "鸣潮", "原神", "崩坏：星穹铁道",
    "胜利女神：妮姬", "明日方舟：终末地", "恋与深空", "无限暖暖",
    "蓝色星原：旅谣", "蔚蓝档案", "重返未来：1999"
]

GENERIC_NAMES = {"行业动态", "全球市场", "中东市场", "游戏行业", "新游动态", "未知", ""}

STOP_WORDS = {
    "the", "and", "for", "with", "new", "game", "games", "trailer", "news",
    "update", "video", "announced", "reveal", "revealed", "release", "date",
    "2026", "2027", "2028", "from", "into", "this", "that", "more", "about",
    "官方", "发布", "公布", "正式", "游戏", "今日", "最新", "全新", "表示", "确认",
    "预计", "即将", "我们", "已经", "目前", "此外", "宣布", "公开", "迎来", "开启",
    "上线", "登陆", "平台", "玩家", "支持", "同步", "相关", "内容", "活动", "消息"
}

BASE_QUERIES = [
    # 1. 全球突发重磅（仅搜近 24 小时新闻，移除写死的 TGA 词）
    {
        "category_hint": "breaking_radar",
        "topic": "news",
        "time_range": "day",
        "max_age_days": 2,
        "query": "new game announced reveal trailer world premiere AAA RPG anime showcase",
        "max_results": 8,
    },
    {
        "category_hint": "breaking_radar",
        "topic": "news",
        "time_range": "day",
        "max_age_days": 2,
        "query": "action RPG open world anime JRPG reveal trailer delay demo release date",
        "include_domains": ["gematsu.com", "ign.com", "gamespot.com", "videogameschronicle.com", "automaton-media.com"],
        "max_results": 8,
    },
    # 2. 中文深度文化与测评（触乐 / 机核 / 游研社）
    {
        "category_hint": "breaking_radar",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": "新游 测评 试玩 访谈 行业观察 二次元 3A 游戏",
        "include_domains": ["chuapp.com", "gcores.com", "yystv.cn"],
        "max_results": 6,
    },
    # 3. 商业数据与榜单异动（七麦 / 点点 / Sensor Tower / AppMagic）
    {
        "category_hint": "global_market",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": "七麦数据 OR 点点数据 OR Sensor Tower OR AppMagic 二次元 手游 流水 创新高 畅销榜 收入",
        "max_results": 6,
    },
    # 4. 国内产业媒体与深度复盘
    {
        "category_hint": "global_market",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": "游戏 复盘 商业化 出海 二次元 竞核 罗斯基 手游矩阵 水母花生 游戏葡萄",
        "max_results": 6,
    },
    # 5. 重点二游版本福利与归因（中文）
    {
        "category_hint": "game_update",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 4,
        "query": "妮姬 鸣潮 原神 星穹铁道 绝区零 恋与深空 无限暖暖 版本 更新 福利 送立绘 卡池 流水",
        "max_results": 8,
    },
    # 6. 重点二游海外英文新闻（近 24 小时）
    {
        "category_hint": "game_update",
        "topic": "news",
        "time_range": "day",
        "max_age_days": 2,
        "query": "Genshin Honkai Wuthering Waves Zenless NIKKE Love and Deepspace Infinity Nikki Arknights Endfield",
        "max_results": 8,
    },
    # 7. 即将上线二次元新游
    {
        "category_hint": "upcoming_acg",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 4,
        "query": "异环 ANANTA 蓝色星原 明日方舟终末地 二重螺旋 新游 测试 定档 预约 anime gacha RPG release",
        "max_results": 6,
    },
    # 8. 全球 KOL 联动与中东 GCC 市场
    {
        "category_hint": "global_market",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": "anime gacha game collaboration VTuber influencer pop-up store event",
        "max_results": 5,
    },
    {
        "category_hint": "mena_market",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": "Saudi Arabia UAE MENA anime game gacha gaming event esports localization",
        "max_results": 5,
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


def parse_published_date(raw_val):
    if not raw_val:
        return None
    s = str(raw_val).strip()
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(CST)
    except Exception:
        pass
    try:
        dt = parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(CST)
    except Exception:
        pass
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        try:
            return datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=CST)
        except Exception:
            return None
    return None


def is_too_old(pub_val, max_age_days: int) -> bool:
    dt = parse_published_date(pub_val)
    if dt is None:
        return False
    return (NOW_CST - dt) > timedelta(days=max_age_days, hours=6)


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


def clean_markdown_noise(text: str) -> str:
    if not text:
        return ""
    s = str(text).strip()
    s = s.replace("**", "")
    # 去除单个包裹的斜体星号，保留内容
    s = re.sub(r"\*([^*\n]+)\*", r"\1", s)
    return s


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


def extract_tokens(text: str) -> set:
    if not text:
        return set()
    t = text.lower()
    tokens = set()
    for w in re.findall(r"[a-z0-9]{3,}", t):
        if w not in STOP_WORDS:
            tokens.add(w)
    for chunk in re.findall(r"[\u4e00-\u9fff]+", t):
        if len(chunk) == 2:
            if chunk not in STOP_WORDS:
                tokens.add(chunk)
        elif len(chunk) > 2:
            for i in range(len(chunk) - 1):
                bg = chunk[i:i + 2]
                if bg not in STOP_WORDS:
                    tokens.add(bg)
    return tokens


def overlap_ratio(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def find_cross_day_duplicate(item: dict, recent_items: list):
    item_keys = get_game_keys(item.get("game", ""))
    item_title_tokens = extract_tokens(item.get("title", ""))
    item_full_tokens = extract_tokens(f"{item.get('title', '')} {item.get('summary', '')}")
    item_mentions_tga = "tga" in item_full_tokens or "the game awards" in (item.get("summary", "").lower() + item.get("title", "").lower())
    is_declared_update = bool(item.get("is_update", False))

    for ex in recent_items:
        ex_keys = get_game_keys(ex.get("game", ""))
        ex_title_tokens = extract_tokens(ex.get("title", ""))
        ex_full_tokens = extract_tokens(f"{ex.get('title', '')} {ex.get('summary', '')}")
        ex_mentions_tga = "tga" in ex_full_tokens or "the game awards" in (ex.get("summary", "").lower() + ex.get("title", "").lower())

        t_ov = overlap_ratio(item_title_tokens, ex_title_tokens)
        f_ov = overlap_ratio(item_full_tokens, ex_full_tokens)

        same_game = bool(item_keys and ex_keys and (item_keys & ex_keys))
        if same_game:
            # 同一款游戏若都在聊 TGA，直接视为重复炒冷饭
            if item_mentions_tga and ex_mentions_tga:
                return ex
            # 模型明确标记了“新进展”，提高拦截阈值仅防完全相同的标题复读
            if is_declared_update:
                if t_ov >= 0.50:
                    return ex
            else:
                if t_ov >= 0.32 or f_ov >= 0.38:
                    return ex
        else:
            # 不同游戏标签但标题几乎一模一样（如媒体报道同一大事件）
            if t_ov >= 0.58:
                return ex
    return None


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
            if "洞察" in item.get("summary", "") and "洞察" not in matched.get("summary", ""):
                matched["summary"] = item["summary"]
                matched["title"] = item["title"]
        else:
            merged.append(item)
    return merged


def search_tavily(api_key: str, watchlist: list):
    queries = list(BASE_QUERIES)
    if watchlist:
        topics = [x["topic"] for x in watchlist[:4]]
        queries.append({
            "category_hint": "breaking_radar",
            "topic": "news",
            "time_range": "day",
            "max_age_days": 2,
            "query": " ".join(topics) + " new update announcement",
            "max_results": 5,
        })

    all_results = []
    seen_urls = set()
    dropped_stale = 0

    for q_cfg in queries:
        payload = {
            "api_key": api_key,
            "query": q_cfg["query"],
            "topic": q_cfg.get("topic", "general"),
            "search_depth": "basic",
            "time_range": q_cfg.get("time_range", "week"),
            "max_results": q_cfg.get("max_results", 6),
        }
        if q_cfg.get("include_domains"):
            payload["include_domains"] = q_cfg["include_domains"]

        resp = requests.post("https://api.tavily.com/search", json=payload, timeout=30)
        resp.raise_for_status()
        max_age = q_cfg.get("max_age_days", 4)
        for r in resp.json().get("results", []):
            url = (r.get("url") or "").strip()
            if not url.startswith("https://") or url in seen_urls:
                continue
            pub = r.get("published_date")
            if is_too_old(pub, max_age):
                dropped_stale += 1
                continue
            seen_urls.add(url)
            all_results.append({
                "category_hint": q_cfg["category_hint"],
                "title": r.get("title", ""),
                "published_date": pub or "",
                "url": url,
                "content": (r.get("content") or "")[:1100],
            })
    return all_results, seen_urls, dropped_stale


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

    if os.path.exists(FILE_PATH):
        with open(FILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"updated_at": TODAY, "items": []}

    existing_items = data.get("items", [])
    cutoff_str = (NOW_CST - timedelta(days=HISTORY_DEDUP_DAYS)).strftime("%Y-%m-%d")
    recent_items = [x for x in existing_items if x.get("date", "") >= cutoff_str]
    history_brief = [
        {"date": x.get("date", ""), "game": x.get("game", ""), "title": x.get("title", "")}
        for x in recent_items[:55]
    ]

    watchlist = load_watchlist()
    raw_results, allowed_urls, dropped_stale = search_tavily(tavily_key, watchlist)
    if not raw_results:
        print(f"本次未搜索到足够新鲜的资讯（已过滤过期文章 {dropped_stale} 篇）。")
        save_watchlist(watchlist)
        return

    prompt = f"""
今天是 {TODAY}。

【近 {HISTORY_DEDUP_DAYS} 天已发布的历史情报清单（严禁重复！）】：
{json.dumps(history_brief, ensure_ascii=False)}

【本次抓取到的原始资讯候选（JSON）】：
{json.dumps(raw_results, ensure_ascii=False)}

请你作为资深游戏行业战略分析师，严格过滤旧闻与重复内容，从中筛选出 **0 到 12 条真正新鲜、有增量价值** 的资讯，返回纯 JSON 对象。

严格遵守以下规则：
1. 【最高优先级 — 严禁重复炒冷饭！】：
   - 凡是与上面历史清单报道的是**同一事件、同一支预告片、同一场发布会（例如 TGA 2026 的首曝/定档/配置需求/盘点汇总）**，哪怕换了一家媒体或发表日期更晚，**一律直接丢弃，严禁再次入选！**
   - 只有当某游戏出现了**明确的新进展**（如：发布了新的实机/新版本上线、公布新营收里程碑、突然宣布延期、新开测试或新联动），才允许再次收录，并把该条目的 `"is_update"` 设为 `true`，在摘要开头写清相对于此前的新变化。
   - 宁缺毋滥：若某板块今天没有新鲜事，允许 0 条，绝不强行凑数。
2. 【同游戏合并】：同一天多篇报道同一款游戏的新鲜事件，合并为 1 条，最多 3 个来源放入 `sources`。
3. category 仅限以下 5 个值：
   - "breaking_radar"：全球前沿重磅新游动态、重大投融资/战略事件、以及触乐/机核/游研社/游戏葡萄等最新深度观察与测评（严格排除休闲小游戏、打折促销水文）。
   - "game_update"：13 款重点二游最新更新与商业里程碑（{"、".join(FIXED_GAMES)}）。
   - "upcoming_acg"：即将上线的中重度二次元新游新定档/新测试/预约突破。
   - "global_market"：七麦/点点/Sensor Tower/AppMagic 榜单异动、出海复盘、KOL/VTuber 合作与跨界联动。
   - "mena_market"：中东 GCC（沙特/阿联酋）及阿语市场动态、本地化与线下活动。
4. 【强制中英双语】：13 款重点二游用标准中文名；其他海外游戏或厂商写 `中文名（English Name）`。
5. 【事实 + 归因洞察】：
   - summary 采用纯文本两段式（**严禁使用 `*` 或 `**` 等 Markdown 符号**）：`具体核心事实（涉及流水/热度变化须结合版本更新、福利送礼或卡池节奏归因）。💡 洞察：一句话点破商业价值、竞争冲击或大厂意图。`
6. 所有 url 必须原封不动使用原始列表中的 url，严禁编造或修改。
7. 自学习追踪池（new_watchlist_topics）：仅从本次**新出现的** breaking_radar 中提取 0 到 2 个值得长期跟进的高规格新游（需含 `en` 与 `cn`）。

只输出合法的纯 JSON 对象，格式如下：
{{
  "items": [
    {{
      "id": "简短英文标识-{TODAY}",
      "date": "{TODAY}",
      "category": "breaking_radar",
      "region": "全球 / 中国 / 日韩 / 欧美 / 沙特与阿联酋",
      "game": "游戏中文名（English Name）",
      "is_update": false,
      "title": "一句话中文具体事实标题",
      "summary": "具体核心事实与归因。💡 洞察：一句话点破商业价值或行业趋势。",
      "url": "主来源 https:// 链接",
      "source_name": "主来源媒体名",
      "sources": [
        {{"name": "来源媒体1", "url": "必须与原始列表一致的 https:// 链接1"}}
      ]
    }}
  ],
  "new_watchlist_topics": [
    {{"en": "Game English Name", "cn": "游戏中文名"}}
  ]
}}
"""

    client = OpenAI(api_key=deepseek_key, base_url="https://api.deepseek.com")
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "你是一个极度注重信息增量和时效性的全球游戏行业战略分析师。你宁可少输出也不重复报道前几天已经发过的旧闻，严禁在文本里使用 * 或 ** 等 Markdown 符号，所有海外游戏必配中文译名，只输出合法 JSON 对象。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )

    parsed = extract_json_object(response.choices[0].message.content)
    new_items = parsed.get("items", [])
    new_topics = parsed.get("new_watchlist_topics", [])

    # 更新追踪池（最多 8 个）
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

    seen_urls = set()
    for ex in existing_items:
        for s in normalize_sources(ex):
            seen_urls.add(s["url"])

    added = 0
    blocked_dups = 0
    for item in new_items:
        if not isinstance(item, dict) or not item.get("title"):
            continue
        item["title"] = clean_markdown_noise(item.get("title", ""))
        item["summary"] = clean_markdown_noise(item.get("summary", ""))
        item["is_update"] = bool(item.get("is_update", False))

        raw_srcs = item.get("sources") if isinstance(item.get("sources"), list) else []
        clean_srcs = [
            {"name": str(s.get("name") or "查看原文").strip(), "url": s["url"].strip()}
            for s in raw_srcs
            if isinstance(s, dict) and str(s.get("url", "")).strip() in allowed_urls
        ]
        main_u = str(item.get("url", "")).strip()
        if main_u in allowed_urls and all(s["url"] != main_u for s in clean_srcs):
            clean_srcs.insert(0, {"name": str(item.get("source_name") or "查看原文").strip(), "url": main_u})
        if not clean_srcs:
            continue

        # 全部链接均已在库中 -> 跳过
        fresh_srcs = [s for s in clean_srcs if s["url"] not in seen_urls]
        if not fresh_srcs:
            blocked_dups += 1
            continue

        item["sources"] = clean_srcs[:3]
        item["url"] = item["sources"][0]["url"]
        item["source_name"] = item["sources"][0]["name"]

        # 跨天相似度去重：若撞车近 14 天已有事件，只补外链到原卡片，不发新卡片
        dup_target = find_cross_day_duplicate(item, recent_items)
        if dup_target is not None:
            target_srcs = normalize_sources(dup_target)
            target_urls = {s["url"] for s in target_srcs}
            for s in fresh_srcs:
                if s["url"] not in target_urls and len(target_srcs) < 3:
                    target_srcs.append(s)
                    target_urls.add(s["url"])
                    seen_urls.add(s["url"])
            dup_target["sources"] = target_srcs
            blocked_dups += 1
            continue

        existing_items.insert(0, item)
        recent_items.insert(0, item)
        for s in item["sources"]:
            seen_urls.add(s["url"])
        added += 1

    merged_items = merge_same_game_items(existing_items)
    merged_items.sort(key=lambda x: x.get("date", ""), reverse=True)

    data["updated_at"] = TODAY
    data["watchlist"] = format_watchlist_display(watchlist)
    data["items"] = merged_items

    with open(FILE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(
        f"更新完成：抓取 {len(raw_results)} 篇（过滤过期 {dropped_stale} 篇），"
        f"新增 {added} 条，拦截跨天重复 {blocked_dups} 条，总库 {len(merged_items)} 条。"
    )


if __name__ == "__main__":
    main()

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
WATCHLIST_TTL_DAYS = 10
HISTORY_DEDUP_DAYS = 14

SHOOTER_MOBILE_GAMES = [
    "PUBG Mobile", "Free Fire", "使命召唤手游", "三角洲行动",
    "暗区突围", "无畏契约手游", "和平精英"
]

ACG_CORE_GAMES = [
    "原神", "崩坏：星穹铁道", "绝区零", "鸣潮", "胜利女神：妮姬",
    "恋与深空", "无限大", "异环", "明日方舟：终末地"
]

VALID_CATEGORIES = {
    "shooter_mobile",
    "acg_core",
    "breaking_radar",
    "mena_market",
    "global_market",
}

GENERIC_NAMES = {"行业动态", "全球市场", "中东市场", "游戏行业", "新游动态", "射击手游", "未知", ""}

STOP_WORDS = {
    "the", "and", "for", "with", "new", "game", "games", "trailer", "news",
    "update", "video", "announced", "reveal", "revealed", "release", "date",
    "2026", "2027", "2028", "from", "into", "this", "that", "more", "about",
    "官方", "发布", "公布", "正式", "游戏", "今日", "最新", "全新", "表示", "确认",
    "预计", "即将", "我们", "已经", "目前", "此外", "宣布", "公开", "迎来", "开启",
    "上线", "登陆", "平台", "玩家", "支持", "同步", "相关", "内容", "活动", "消息"
}

BASE_QUERIES = [
    # 1. 射击手游（海外英文近 24 小时新闻）
    {
        "category_hint": "shooter_mobile",
        "topic": "news",
        "time_range": "day",
        "max_age_days": 2,
        "query": '"PUBG Mobile" OR "Free Fire" OR "Call of Duty Mobile" OR "Delta Force Mobile" OR "Arena Breakout" OR "Valorant Mobile" update tournament collaboration revenue',
        "max_results": 8,
    },
    # 2. 射击手游（中文市场/流水/出海/联动）
    {
        "category_hint": "shooter_mobile",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 4,
        "query": "PUBG Mobile OR Free Fire OR 使命召唤手游 OR 三角洲行动 OR 暗区突围 OR 无畏契约手游 OR 和平精英 流水 联动 电竞 市场 活跃 出海",
        "max_results": 8,
    },
    # 3. 射击手游中东专项（英阿双语）
    {
        "category_hint": "shooter_mobile",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": '("PUBG Mobile" OR "Free Fire" OR "ببجي موبايل" OR "فري فاير" OR "Delta Force") (Saudi OR UAE OR MENA OR السعودية OR بطولة OR تعاون OR event)',
        "max_results": 6,
    },
    # 4. 头部二游（中文核心动态、流水与大节点）
    {
        "category_hint": "acg_core",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 4,
        "query": "原神 星穹铁道 绝区零 鸣潮 妮姬 恋与深空 无限大 异环 终末地 版本 流水 畅销榜 福利 联动 定档 测试",
        "max_results": 8,
    },
    # 5. 头部二游（海外英文近 24 小时新闻）
    {
        "category_hint": "acg_core",
        "topic": "news",
        "time_range": "day",
        "max_age_days": 2,
        "query": '"Genshin Impact" OR "Honkai Star Rail" OR "Zenless Zone Zero" OR "Wuthering Waves" OR NIKKE OR "Love and Deepspace" OR ANANTA OR "Neverness to Everness" OR Endfield',
        "max_results": 8,
    },
    # 6. 前沿重磅（只捞全行业级爆款/大厂动作，屏蔽小众和玩法细枝末节）
    {
        "category_hint": "breaking_radar",
        "topic": "news",
        "time_range": "day",
        "max_age_days": 2,
        "query": "record breaking game launch viral hit AAA studio acquisition shutdown major announcement",
        "include_domains": ["gematsu.com", "ign.com", "gamespot.com", "videogameschronicle.com", "pocketgamer.biz"],
        "max_results": 6,
    },
    # 7. 行业商业大盘与榜单（七麦 / 点点 / Sensor Tower / AppMagic / 行业媒体）
    {
        "category_hint": "global_market",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": '七麦数据 OR 点点数据 OR "Sensor Tower" OR AppMagic OR 游戏葡萄 OR 竞核 手游 流水 畅销榜 出海 射击 二次元',
        "max_results": 7,
    },
    # 8. 中东与出海（GCC 政策、电竞赛事、阿语本地化、网红营销）
    {
        "category_hint": "mena_market",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": "Saudi Arabia UAE MENA gaming esports mobile game localization influencer marketing Riyadh",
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
    is_declared_update = bool(item.get("is_update", False))

    for ex in recent_items:
        ex_keys = get_game_keys(ex.get("game", ""))
        ex_title_tokens = extract_tokens(ex.get("title", ""))
        ex_full_tokens = extract_tokens(f"{ex.get('title', '')} {ex.get('summary', '')}")

        t_ov = overlap_ratio(item_title_tokens, ex_title_tokens)
        f_ov = overlap_ratio(item_full_tokens, ex_full_tokens)

        same_game = bool(item_keys and ex_keys and (item_keys & ex_keys))
        if same_game:
            if is_declared_update:
                if t_ov >= 0.50:
                    return ex
            else:
                if t_ov >= 0.32 or f_ov >= 0.38:
                    return ex
        else:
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
            if item.get("priority") == "high":
                matched["priority"] = "high"
            if "洞察" in item.get("summary", "") and "洞察" not in matched.get("summary", ""):
                matched["summary"] = item["summary"]
                matched["title"] = item["title"]
        else:
            merged.append(item)
    return merged


def search_tavily(api_key: str, watchlist: list):
    queries = list(BASE_QUERIES)
    if watchlist:
        topics = [x["topic"] for x in watchlist[:3]]
        queries.append({
            "category_hint": "breaking_radar",
            "topic": "news",
            "time_range": "day",
            "max_age_days": 2,
            "query": " ".join(topics) + " release launch sales news",
            "max_results": 4,
        })

    all_results = []
    seen_urls = set()
    dropped_stale = 0

    for idx, q_cfg in enumerate(queries, start=1):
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

        try:
            resp = requests.post("https://api.tavily.com/search", json=payload, timeout=30)
            resp.raise_for_status()
        except Exception as e:
            print(f"第 {idx} 组查询失败（已跳过）：{e}")
            continue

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
今天是 {TODAY}。你在为「SGG游戏情报站」筛选每日决策简报，读者包含**不天天玩游戏的业务负责人与中东/海外发行及营销团队**。

【近 {HISTORY_DEDUP_DAYS} 天已发布的历史情报清单（严禁重复！）】：
{json.dumps(history_brief, ensure_ascii=False)}

【本次抓取到的原始资讯候选（JSON）】：
{json.dumps(raw_results, ensure_ascii=False)}

请严格筛选出 **0 到 10 条**真正有商业或市场价值的新鲜资讯（宁缺毋滥，没有大新闻允许少于 6 条），返回纯 JSON 对象。

严格遵守以下规则：
1. 【必须“说人话” — 解决看不懂、懒得看】：
   - **直接丢弃**：纯武器系统/数值平衡补丁、单机玩法细节拆解、小众独立游戏首曝、角色小立绘爆料、社区小吵架、纯 PC/主机端游射击（如 CS2、PC 端 Valorant、彩虹六号、守望先锋等无手游关联新闻）。
   - **标题**：用 1 句大白话直接说清结果或核心动作（建议 16～30 字），禁止圈内黑话和冗长副标题。
   - **正文 summary**：严格用纯文本两段式（**严禁 `*` 或 `**` 等 Markdown 符号**）：
     `用 1～2 句大白话讲清关键事实、数据、时间节点或玩法变化。💡 洞察：用 1 句大白话说明对市场竞争、变现或中东/海外营销有什么实际影响。`
2. 【严禁重复炒冷饭】：
   - 与近 {HISTORY_DEDUP_DAYS} 天历史清单报道同一事件/同一支预告片的，哪怕换了媒体或日期更新，**一律丢弃**。
   - 只有出现明确新进展（新流水峰值、新定档、重大延期、新大型联动）才可收录，并将 `is_update` 设为 `true`。
3. 【板块分类 category 仅限以下 5 个值】：
   - `"shooter_mobile"`：**射击手游**（重点：{"、".join(SHOOTER_MOBILE_GAMES)}，及其他爆款射击手游的重大版本/新模式、流水活跃、电竞大赛、KOL 商单与中东本地动作；**不收纯 PC/主机端游射击**）。
   - `"acg_core"`：**头部二游**（仅限重点追踪名单：{"、".join(ACG_CORE_GAMES)} 的大版本流水峰值、重大福利/争议、重磅联动、定档与测试节点）。
   - `"breaking_radar"`：**前沿重磅**（只留全行业刷屏级的现象爆款、头部大厂关停/并购/战略转向，严控质量，当天没有可 0 条）。
   - `"mena_market"`：**中东与出海**（沙特/阿联酋 GCC 重大展会、电竞政策、实质阿语本地化案例与当地头部网红动作）。
   - `"global_market"`：**行业大盘**（七麦/点点/Sensor Tower/AppMagic 榜单收入报告、出海商业化复盘、头部大盘趋势）。
4. 【重要性标记 priority】：
   - `"high"`：流水大幅异动、重大定档/上线、重磅 IP 联动、大厂战略事件、中东重大落地（标为「重要」）。
   - `"normal"`：常规值得关注的节点动态（标为「关注」）。
5. 【游戏名规范】：
   - 射击手游和 9 款头部二游优先使用标准名称（如 `PUBG Mobile`、`Free Fire`、`使命召唤手游`、`三角洲行动`、`暗区突围`、`无畏契约手游`、`和平精英`、`无限大`、`异环`、`明日方舟：终末地` 等）；其他海外游戏写 `中文名（English Name）`。
6. 所有 url 必须原封不动使用原始列表中的 url，严禁编造或修改；同天同游戏多篇报道合并为 1 条放入 `sources`（最多 3 个）。
7. `new_watchlist_topics`：仅从本次新出现的爆款大作中提取 0～1 个值得追踪的对象（含 `en` 与 `cn`），没有则输出空数组 `[]`。

只输出合法纯 JSON 对象，格式如下：
{{
  "items": [
    {{
      "id": "简短英文标识-{TODAY}",
      "date": "{TODAY}",
      "category": "shooter_mobile",
      "priority": "high",
      "region": "全球 / 中国 / 中东 / 东南亚 / 欧美 / 日韩",
      "game": "PUBG Mobile",
      "is_update": false,
      "title": "一句大白话结论标题",
      "summary": "一句大白话核心事实与关键数据。💡 洞察：一句大白话点明商业或中东市场价值。",
      "url": "主来源 https:// 链接",
      "source_name": "主来源媒体名",
      "sources": [
        {{"name": "来源媒体1", "url": "必须与原始列表一致的 https:// 链接1"}}
      ]
    }}
  ],
  "new_watchlist_topics": []
}}
"""

    client = OpenAI(api_key=deepseek_key, base_url="https://api.deepseek.com")
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "你是擅长把复杂游戏行业新闻翻译成大白话的商业情报主编。你严格排除纯端游射击、小众玩法细节和旧闻复读，只输出简洁易懂、有商业价值的合法 JSON 对象，严禁使用 * 或 ** 等 Markdown 符号。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )

    parsed = extract_json_object(response.choices[0].message.content)
    new_items = parsed.get("items", [])
    new_topics = parsed.get("new_watchlist_topics", [])

    # 更新追踪池（最多 6 个，保持精简）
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

    watchlist = watchlist[:6]
    save_watchlist(watchlist)

    seen_urls = set()
    for ex in existing_items:
        for s in normalize_sources(ex):
            seen_urls.add(s["url"])

    added = 0
    blocked_dups = 0
    for item in new_items[:10]:
        if not isinstance(item, dict) or not item.get("title"):
            continue
        cat = item.get("category")
        if cat not in VALID_CATEGORIES:
            cat = "global_market"
        item["category"] = cat
        item["priority"] = "high" if item.get("priority") == "high" else "normal"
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

        fresh_srcs = [s for s in clean_srcs if s["url"] not in seen_urls]
        if not fresh_srcs:
            blocked_dups += 1
            continue

        item["sources"] = clean_srcs[:3]
        item["url"] = item["sources"][0]["url"]
        item["source_name"] = item["sources"][0]["name"]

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

import json
import os
import re
from collections import Counter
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
EN_BACKFILL_DAYS = 14
EN_BACKFILL_BATCH_SIZE = 15

SHOOTER_MOBILE_GAMES = [
    "PUBG Mobile", "Free Fire", "使命召唤手游", "三角洲行动",
    "暗区突围", "无畏契约手游", "和平精英"
]

ACG_CORE_GAMES = [
    "原神", "崩坏：星穹铁道", "绝区零", "鸣潮", "胜利女神：妮姬",
    "恋与深空", "无限大", "异环", "明日方舟：终末地"
]

STANDARD_GAME_EN_MAP = {
    "PUBG Mobile": "PUBG Mobile",
    "Free Fire": "Free Fire",
    "使命召唤手游": "Call of Duty: Mobile",
    "三角洲行动": "Delta Force",
    "暗区突围": "Arena Breakout",
    "无畏契约手游": "Valorant Mobile",
    "和平精英": "Game for Peace",
    "原神": "Genshin Impact",
    "崩坏：星穹铁道": "Honkai: Star Rail",
    "绝区零": "Zenless Zone Zero",
    "鸣潮": "Wuthering Waves",
    "胜利女神：妮姬": "GODDESS OF VICTORY: NIKKE",
    "恋与深空": "Love and Deepspace",
    "无限大": "ANANTA",
    "异环": "Neverness to Everness",
    "明日方舟：终末地": "Arknights: Endfield",
}

REGION_EN_MAP = {
    "全球": "Global",
    "中国": "China",
    "国内": "China",
    "中东": "MENA",
    "东南亚": "SEA",
    "欧美": "West",
    "日韩": "JP/KR",
    "海外": "Global",
    "拉美": "LATAM",
}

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

CN_NOISE_DOMAINS = [
    "taobao.com", "tmall.com", "jd.com", "pinduoduo.com",
    "mydrivers.com", "zol.com.cn", "pconline.com.cn"
]

BASE_QUERIES = [
    # 1. 射击手游海外（PUBG Mobile / Free Fire / CODM）
    {
        "category_hint": "shooter_mobile",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": "PUBG Mobile Free Fire Call of Duty Mobile esports tournament collaboration update revenue news",
        "max_results": 8,
    },
    # 2. 射击手游海外新锐与多端（Delta Force / Arena Breakout / Valorant Mobile）
    {
        "category_hint": "shooter_mobile",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": "Delta Force Mobile Arena Breakout Valorant Mobile update event tournament launch news",
        "max_results": 8,
    },
    # 3. 射击手游中东专项（英阿双语）
    {
        "category_hint": "shooter_mobile",
        "topic": "general",
        "time_range": "month",
        "max_age_days": 14,
        "query": "PUBG Mobile Free Fire ببجي موبايل فري فاير Saudi Arabia UAE MENA esports event collaboration",
        "max_results": 6,
    },
    # 4. 射击手游中文动态
    {
        "category_hint": "shooter_mobile",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": "三角洲行动 暗区突围 和平精英 无畏契约手游 版本 联动 电竞 流水 畅销榜 公告",
        "exclude_domains": CN_NOISE_DOMAINS,
        "max_results": 8,
    },
    # 5. 头部二游（中文核心动态、流水与大节点）
    {
        "category_hint": "acg_core",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 4,
        "query": "原神 星穹铁道 绝区零 鸣潮 妮姬 恋与深空 无限大 异环 终末地 版本 流水 畅销榜 联动 定档",
        "exclude_domains": CN_NOISE_DOMAINS,
        "max_results": 7,
    },
    # 6. 头部二游（海外英文新闻）
    {
        "category_hint": "acg_core",
        "topic": "news",
        "time_range": "day",
        "max_age_days": 2,
        "query": "Genshin Impact Honkai Star Rail Zenless Zone Zero Wuthering Waves NIKKE ANANTA Endfield",
        "max_results": 7,
    },
    # 7. 前沿重磅（全行业级爆款与大厂战略动态）
    {
        "category_hint": "breaking_radar",
        "topic": "news",
        "time_range": "day",
        "max_age_days": 2,
        "query": "record breaking game launch viral hit AAA studio acquisition shutdown major announcement",
        "include_domains": ["gematsu.com", "ign.com", "gamespot.com", "videogameschronicle.com", "pocketgamer.biz"],
        "max_results": 6,
    },
    # 8. 行业商业大盘与榜单
    {
        "category_hint": "global_market",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 5,
        "query": "七麦数据 点点数据 Sensor Tower AppMagic 游戏葡萄 竞核 手游 流水 畅销榜 出海 射击 二次元",
        "max_results": 6,
    },
    # 9. 中东与出海（GCC 政策、电竞赛事、阿语本地化、网红营销）
    {
        "category_hint": "mena_market",
        "topic": "general",
        "time_range": "week",
        "max_age_days": 7,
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


def normalize_item_date(raw_date: str) -> str:
    m = re.search(r"\d{4}-\d{2}-\d{2}", str(raw_date or ""))
    if not m:
        return TODAY
    d = m.group(0)
    return TODAY if d > TODAY else d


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


def infer_game_en(game_cn: str, provided_en: str = "") -> str:
    if provided_en and clean_markdown_noise(provided_en):
        return clean_markdown_noise(provided_en)
    raw = str(game_cn or "").strip()
    if raw in STANDARD_GAME_EN_MAP:
        return STANDARD_GAME_EN_MAP[raw]
    m = re.search(r"[（(]([^）)]+)[）)]", raw)
    if m and re.search(r"[A-Za-z]", m.group(1)):
        return m.group(1).strip()
    base = re.sub(r"\s*[（(][^）)]*[）)]", "", raw).strip()
    if base in STANDARD_GAME_EN_MAP:
        return STANDARD_GAME_EN_MAP[base]
    return raw if re.search(r"[A-Za-z]", raw) else "Industry Update"


def infer_region_en(region_cn: str, provided_en: str = "") -> str:
    if provided_en and clean_markdown_noise(provided_en):
        return clean_markdown_noise(provided_en)
    raw = str(region_cn or "").strip()
    for k, v in REGION_EN_MAP.items():
        if k in raw:
            return v
    return raw if re.search(r"[A-Za-z]", raw) else "Global"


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
                if item.get("title_en"):
                    matched["title_en"] = item["title_en"]
                if item.get("summary_en"):
                    matched["summary_en"] = item["summary_en"]
            else:
                for k in ("title_en", "summary_en", "game_en", "region_en"):
                    if item.get(k) and not matched.get(k):
                        matched[k] = item[k]
        else:
            merged.append(item)
    return merged


def search_tavily(api_key: str, watchlist: list, shooter_backfill: bool):
    queries = [dict(q) for q in BASE_QUERIES]
    if shooter_backfill:
        for q in queries:
            if q["category_hint"] == "shooter_mobile":
                q["time_range"] = "month"
                q["max_age_days"] = 14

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
    fetched_by_hint = Counter()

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
        if q_cfg.get("exclude_domains"):
            payload["exclude_domains"] = q_cfg["exclude_domains"]

        try:
            resp = requests.post("https://api.tavily.com/search", json=payload, timeout=30)
            resp.raise_for_status()
        except Exception as e:
            print(f"第 {idx} 组查询失败（已跳过）：{e}")
            continue

        max_age = q_cfg.get("max_age_days", 5)
        for r in resp.json().get("results", []):
            url = (r.get("url") or "").strip()
            if not url.startswith("https://") or url in seen_urls:
                continue
            pub = r.get("published_date")
            if is_too_old(pub, max_age):
                dropped_stale += 1
                continue
            seen_urls.add(url)
            hint = q_cfg["category_hint"]
            fetched_by_hint[hint] += 1
            all_results.append({
                "category_hint": hint,
                "title": r.get("title", ""),
                "published_date": pub or "",
                "url": url,
                "content": (r.get("content") or "")[:1000],
            })
    return all_results, seen_urls, dropped_stale, fetched_by_hint


def extract_json_object(text: str):
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("模型未返回有效的 JSON 对象")
    return json.loads(match.group(0))


def backfill_recent_english(items: list, client: OpenAI, cutoff_str: str) -> int:
    """自动为近 14 天内缺少英文翻译的旧情报补齐英文（不耗 Tavily 额度，分批执行）。"""
    targets = [
        it for it in items
        if it.get("date", "") >= cutoff_str
        and (not it.get("title_en") or not it.get("summary_en"))
    ]
    if not targets:
        return 0

    translated_count = 0
    for start in range(0, len(targets), EN_BACKFILL_BATCH_SIZE):
        batch = targets[start:start + EN_BACKFILL_BATCH_SIZE]
        payload = [
            {
                "idx": i,
                "game": it.get("game", ""),
                "region": it.get("region", ""),
                "title": it.get("title", ""),
                "summary": it.get("summary", ""),
            }
            for i, it in enumerate(batch)
        ]

        prompt = f"""Translate the following gaming industry briefing items into crisp, executive plain English for international colleagues ("SGG Gaming Radar").

Input JSON:
{json.dumps(payload, ensure_ascii=False)}

Rules:
1. Use standard global game names (e.g., PUBG Mobile, Free Fire, Call of Duty: Mobile, Delta Force, Arena Breakout, Valorant Mobile, Game for Peace, Genshin Impact, Honkai: Star Rail, Zenless Zone Zero, Wuthering Waves, GODDESS OF VICTORY: NIKKE, Love and Deepspace, ANANTA, Neverness to Everness, Arknights: Endfield).
2. Use natural industry terms (e.g., "Top Grossing", "revenue", "pre-registration", "crossover", "esports"). Avoid robotic literal translation and gaming jargon.
3. `title_en`: 1 sharp headline sentence (under 18 words).
4. `summary_en`: Preserve the 2-part structure in plain text (NO `*` or `**` markdown):
   `<1-2 concise sentences of facts & numbers>. 💡 Insight: <1 plain-English sentence on business, monetization, or MENA/global marketing impact>.`
5. `region_en`: Short tag such as Global / China / MENA / SEA / West / JP/KR / LATAM.
6. Return ONLY a valid JSON object matching this exact schema:
{{
  "translations": [
    {{
      "idx": 0,
      "game_en": "Standard English Game Name or Topic",
      "region_en": "Global",
      "title_en": "Crisp English headline",
      "summary_en": "Key facts. 💡 Insight: Business takeaway."
    }}
  ]
}}"""

        try:
            resp = client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "You are a senior global gaming business editor translating Chinese intelligence briefings into crisp executive English. Output valid JSON only, with zero markdown asterisks."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=8192,
            )
            parsed = extract_json_object(resp.choices[0].message.content)
            for tr in parsed.get("translations", []):
                if not isinstance(tr, dict):
                    continue
                idx = tr.get("idx")
                if not isinstance(idx, int) or idx < 0 or idx >= len(batch):
                    continue
                target_item = batch[idx]
                t_en = clean_markdown_noise(tr.get("title_en", ""))
                s_en = clean_markdown_noise(tr.get("summary_en", ""))
                if t_en:
                    target_item["title_en"] = t_en
                if s_en:
                    target_item["summary_en"] = s_en
                target_item["game_en"] = infer_game_en(target_item.get("game", ""), tr.get("game_en", ""))
                target_item["region_en"] = infer_region_en(target_item.get("region", ""), tr.get("region_en", ""))
                if t_en and s_en:
                    translated_count += 1
        except Exception as e:
            print(f"历史英文补翻批次（{start}~{start + len(batch) - 1}）失败，已跳过：{e}")

    return translated_count


def main():
    tavily_key = os.environ.get("TAVILY_API_KEY")
    deepseek_key = os.environ.get("DEEPSEEK_API_KEY")
    if not tavily_key or not deepseek_key:
        raise RuntimeError("请检查 GitHub Secrets 中是否已配置 TAVILY_API_KEY 和 DEEPSEEK_API_KEY")

    client = OpenAI(api_key=deepseek_key, base_url="https://api.deepseek.com")

    if os.path.exists(FILE_PATH):
        with open(FILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"updated_at": TODAY, "items": []}

    existing_items = data.get("items", [])
    cutoff_str = (NOW_CST - timedelta(days=HISTORY_DEDUP_DAYS)).strftime("%Y-%m-%d")
    en_cutoff_str = (NOW_CST - timedelta(days=EN_BACKFILL_DAYS)).strftime("%Y-%m-%d")
    recent_items = [x for x in existing_items if x.get("date", "") >= cutoff_str]
    history_brief = [
        {"date": x.get("date", ""), "game": x.get("game", ""), "title": x.get("title", "")}
        for x in recent_items[:55]
    ]

    existing_shooter_cnt = sum(1 for x in existing_items if x.get("category") == "shooter_mobile")
    shooter_backfill = existing_shooter_cnt < 5

    watchlist = load_watchlist()
    raw_results, allowed_urls, dropped_stale, fetched_by_hint = search_tavily(
        tavily_key, watchlist, shooter_backfill
    )
    print(f"抓取分布（冷启动补抓射击={shooter_backfill}）：{dict(fetched_by_hint)}，过滤过期 {dropped_stale} 篇")

    added = 0
    added_by_cat = Counter()
    blocked_dups = 0

    if raw_results:
        max_pick = 12 if shooter_backfill else 10
        shooter_quota_note = (
            "【射击手游补齐优先】：本次为射击手游赛道补抓，只要候选里有 PUBG Mobile / Free Fire / 使命召唤手游 / 三角洲行动（Delta Force）/ 暗区突围（Arena Breakout）/ 无畏契约手游 / 和平精英 的真实版本活动、赛事、联动、流水或反作弊动态，请优先挑出 3～5 条放入 shooter_mobile！"
            if shooter_backfill
            else "【名额分配】：每次筛选请优先保证 shooter_mobile（若有合格候选则留 2～4 条），避免全被二游和大盘占满。"
        )

        prompt = f"""
今天是 {TODAY}。你在为「SGG游戏情报站 / SGG Gaming Radar」筛选每日中英双语决策简报，读者包含**不天天玩游戏的中国与海外业务负责人及中东/全球发行营销团队**。

【近 {HISTORY_DEDUP_DAYS} 天已发布的历史情报清单（严禁重复！）】：
{json.dumps(history_brief, ensure_ascii=False)}

【本次抓取到的原始资讯候选（JSON）】：
{json.dumps(raw_results, ensure_ascii=False)}

请严格筛选出 **0 到 {max_pick} 条**真正有商业或市场价值的新鲜资讯（宁缺毋滥），返回纯 JSON 对象。

{shooter_quota_note}

严格遵守以下规则：
1. 【中英双语同步输出，均须“说人话”】：
   - **直接丢弃**：手机导购评测、电商外设商品页、纯数值微调补丁、单机玩法细节拆解、小众独立游戏首曝、角色小立绘爆料、纯端游射击（如 CS2、彩虹六号、守望先锋等无手游版的纯端游）。
   - **多端射击明确放行**：《三角洲行动（Delta Force）》《暗区突围（Arena Breakout）》《无畏契约手游》《使命召唤手游》属于重点追踪射击产品，**即使报道同时提及 PC/Steam 端数据或活动，只要属于大型节日活动、赛事、联动、流水或运营治理，一律正常收录进 `shooter_mobile`**。
   - **中文 `title` / `summary`**：标题 16～30 字大白话结论；正文两段式（严禁 `*` 或 `**`）：`1～2 句核心事实与数据。💡 洞察：1 句大白话商业或中东市场意义。`
   - **英文 `title_en` / `summary_en`**：面向海外同事的 executive plain English（严禁 `*` 或 `**`）：`title_en` 为 18 词以内的清晰标题；`summary_en` 格式固定为 `<1-2 concise sentences of facts & numbers>. 💡 Insight: <1 plain-English sentence on market, monetization, or MENA/global impact>.`
2. 【严禁重复炒冷饭】：
   - 与近 {HISTORY_DEDUP_DAYS} 天历史清单报道同一事件的，**一律丢弃**；只有出现明确新进展才可收录，并将 `is_update` 设为 `true`。
3. 【板块分类 category 仅限以下 5 个值】：
   - `"shooter_mobile"`：**射击手游**（重点：{"、".join(SHOOTER_MOBILE_GAMES)} 及其他爆款射击手游的大版本/节日活动、流水活跃、电竞赛事、IP 联动与中东本地动作）。
   - `"acg_core"`：**头部二游**（仅限：{"、".join(ACG_CORE_GAMES)} 的大版本流水峰值、重大福利/争议、重磅联动、定档与测试节点）。
   - `"breaking_radar"`：**前沿重磅**（只留全行业刷屏级的现象爆款、头部大厂关停/并购/战略转向，当天没有可 0 条）。
   - `"mena_market"`：**中东与出海**（沙特/阿联酋 GCC 重大展会、电竞政策、实质阿语本地化案例与当地头部网红动作）。
   - `"global_market"`：**行业大盘**（七麦/点点/Sensor Tower/AppMagic 榜单收入报告、出海商业化复盘、头部大盘趋势）。
4. 【日期 date】：优先使用原文 `published_date` 对应的 `YYYY-MM-DD`（不能早于 {cutoff_str}，也不能晚于 {TODAY}）；若原文未提供日期则填 `{TODAY}`。
5. 【重要性 priority】：`"high"`（流水异动、大型赛事、重磅联动、重大定档、中东落地）或 `"normal"`。
6. 【标准名称规范】：
   - `game` 用中文标准名（如 `PUBG Mobile`、`使命召唤手游`、`三角洲行动`、`暗区突围`、`无限大`、`明日方舟：终末地`）；`game_en` 用官方英文标准名（如 `Call of Duty: Mobile`、`Delta Force`、`Arena Breakout`、`Honkai: Star Rail`、`ANANTA`、`Arknights: Endfield`）。
   - `region` 填 `全球 / 中国 / 中东 / 东南亚 / 欧美 / 日韩`；`region_en` 填对应 `Global / China / MENA / SEA / West / JP/KR`。
7. 所有 url 必须原封不动使用原始列表中的 url，严禁编造或修改；同天同游戏多篇报道合并为 1 条放入 `sources`（最多 3 个）。
8. `new_watchlist_topics`：仅从本次新出现的爆款大作中提取 0～1 个（含 `en` 与 `cn`），没有则输出 `[]`。

只输出合法纯 JSON 对象，格式如下：
{{
  "items": [
    {{
      "id": "short-slug-{TODAY}",
      "date": "{TODAY}",
      "category": "shooter_mobile",
      "priority": "high",
      "region": "中东",
      "region_en": "MENA",
      "game": "PUBG Mobile",
      "game_en": "PUBG Mobile",
      "is_update": false,
      "title": "一句大白话中文结论标题",
      "title_en": "Crisp plain-English headline",
      "summary": "大白话核心事实与数据。💡 洞察：大白话商业或中东市场价值。",
      "summary_en": "Concise key facts and numbers. 💡 Insight: Plain-English business or MENA takeaway.",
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

        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "你是擅长把复杂游戏行业新闻翻译成中英双语大白话的商业情报主编。你确保重点射击手游（含三角洲行动、暗区突围等多端射击）不被误杀，严格排除电商外设、手机导购和旧闻复读，只输出合法 JSON 对象，严禁使用 * 或 ** 等 Markdown 符号。"},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=8192,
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

        watchlist = watchlist[:6]
        save_watchlist(watchlist)

        seen_urls = set()
        for ex in existing_items:
            for s in normalize_sources(ex):
                seen_urls.add(s["url"])

        for item in new_items[:max_pick]:
            if not isinstance(item, dict) or not item.get("title"):
                continue
            cat = item.get("category")
            if cat not in VALID_CATEGORIES:
                cat = "global_market"
            item["category"] = cat
            item["date"] = normalize_item_date(item.get("date"))
            item["priority"] = "high" if item.get("priority") == "high" else "normal"
            item["title"] = clean_markdown_noise(item.get("title", ""))
            item["summary"] = clean_markdown_noise(item.get("summary", ""))
            item["title_en"] = clean_markdown_noise(item.get("title_en", ""))
            item["summary_en"] = clean_markdown_noise(item.get("summary_en", ""))
            item["game_en"] = infer_game_en(item.get("game", ""), item.get("game_en", ""))
            item["region_en"] = infer_region_en(item.get("region", ""), item.get("region_en", ""))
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
            added_by_cat[cat] += 1
    else:
        save_watchlist(watchlist)

    merged_items = merge_same_game_items(existing_items)
    merged_items.sort(key=lambda x: x.get("date", ""), reverse=True)

    # 自动补翻近 14 天缺少英文的历史条目
    en_backfilled = backfill_recent_english(merged_items, client, en_cutoff_str)

    data["updated_at"] = TODAY
    data["watchlist"] = format_watchlist_display(watchlist)
    data["items"] = merged_items

    with open(FILE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(
        f"更新完成：抓取 {len(raw_results)} 篇，新增 {added} 条（分布：{dict(added_by_cat)}），"
        f"拦截重复 {blocked_dups} 条，补翻近 14 天英文 {en_backfilled} 条，总库 {len(merged_items)} 条。"
    )


if __name__ == "__main__":
    main()

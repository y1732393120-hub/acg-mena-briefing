import base64
import hashlib
import hmac
import json
import os
import re
import time
from datetime import datetime, timezone, timedelta
import requests

CST = timezone(timedelta(hours=8))
NOW_CST = datetime.now(CST)
TODAY = NOW_CST.strftime("%Y-%m-%d")

BRIEFINGS_PATH = "briefings.json"
STATE_PATH = "feishu_state.json"
BOARD_URL_ZH = "https://y1732393120-hub.github.io/acg-mena-briefing/"
BOARD_URL_EN = "https://y1732393120-hub.github.io/acg-mena-briefing/?lang=en"

CATEGORY_CONFIG = [
    ("shooter_mobile", "射击手游", "Mobile Shooters", "🎯"),
    ("acg_core", "头部二游", "Anime & Gacha", "🎨"),
    ("breaking_radar", "前沿重磅", "Breaking News", "🔥"),
    ("mena_market", "中东出海", "MENA", "🌍"),
    ("global_market", "行业大盘", "Market & Revenue", "📊"),
]
VALID_CATS = {k for k, _, _, _ in CATEGORY_CONFIG}


def normalize_category(cat: str) -> str:
    if cat in ("game_update", "upcoming_acg"):
        return "acg_core"
    return cat if cat in VALID_CATS else "global_market"


def gen_sign(secret: str, timestamp: str) -> str:
    string_to_sign = f"{timestamp}\n{secret}"
    hmac_code = hmac.new(string_to_sign.encode("utf-8"), digestmod=hashlib.sha256).digest()
    return base64.b64encode(hmac_code).decode("utf-8")


def load_json(path: str, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path: str, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def short_game_name(raw: str) -> str:
    name = re.sub(r"\s*[（(][^）)]*[）)]", "", str(raw or "")).strip()
    return name or "行业动态"


def short_game_name_en(item: dict) -> str:
    en = str(item.get("game_en") or "").strip()
    if en:
        return en
    raw = str(item.get("game") or "").strip()
    m = re.search(r"[（(]([^）)]+)[）)]", raw)
    if m and re.search(r"[A-Za-z]", m.group(1)):
        return m.group(1).strip()
    return raw if re.search(r"[A-Za-z]", raw) else "Industry Update"


def strip_redundant_prefix(title: str, game: str) -> str:
    t = str(title or "").strip().replace("\n", " ")
    g = short_game_name(game)
    if not g or g == "行业动态":
        return t
    for pat in (rf"^《{re.escape(g)}》\s*[:：]?\s*", rf"^{re.escape(g)}\s*[:：]\s*"):
        nt = re.sub(pat, "", t)
        if nt and nt != t:
            return nt.strip()
    return t


def split_fact_and_insight(summary: str):
    s = str(summary or "").strip().replace("\n", " ")
    if "💡" in s:
        parts = s.split("💡", 1)
        insight = re.sub(r"^(?:洞察|商业意义|Insight|Takeaway)\s*[：:]\s*", "", parts[1].strip(), flags=re.I)
        return parts[0].strip()[:160], insight[:120]
    return s[:160], ""


def source_count(item: dict) -> int:
    srcs = item.get("sources")
    if isinstance(srcs, list) and srcs:
        return len([s for s in srcs if isinstance(s, dict) and s.get("url")])
    return 1 if item.get("url") else 0


def sort_candidates(items: list) -> list:
    return [
        pair[1]
        for pair in sorted(
            enumerate(items),
            key=lambda p: (
                -1 if p[1].get("priority") == "high" else 0,
                -source_count(p[1]),
                -1 if p[1].get("is_update") else 0,
                p[0],
            ),
        )
    ]


def group_by_category(items: list) -> dict:
    grouped = {}
    for cat_key, _, _, _ in CATEGORY_CONFIG:
        cands = [x for x in items if normalize_category(x.get("category", "")) == cat_key]
        if cands:
            grouped[cat_key] = sort_candidates(cands)
    return grouped


def sanitize_line(line: str) -> str:
    s = str(line or "").strip().replace("\n", " ")
    s = s.replace("**", "").replace("*", "")
    s = re.sub(r"^[•·\-\*]\s*", "", s).strip()
    return s


def format_bullet_md_zh(line: str) -> str:
    s = sanitize_line(line)
    if not s:
        return ""
    if "：" in s:
        head, tail = s.split("：", 1)
        head, tail = head.strip(), tail.strip()
        if head.startswith(("其余", "其他", "另有")):
            return f"• <font color='grey'>{head}：</font>{tail}"
        if 1 <= len(head) <= 16:
            return f"• **{head}**：{tail}"
    return f"• {s}"


def format_bullet_md_en(line: str) -> str:
    s = sanitize_line(line)
    if not s:
        return ""
    if ":" in s:
        head, tail = s.split(":", 1)
        head, tail = head.strip(), tail.strip()
        if head.lower().startswith(("more", "also", "other")):
            return f"• <font color='grey'>{head}:</font> {tail}"
        if 1 <= len(head) <= 30:
            return f"• **{head}**: {tail}"
    return f"• {s}"


def build_fallback_lines_zh(candidates: list) -> list:
    top = candidates[0]
    g = short_game_name(top.get("game", ""))
    t = strip_redundant_prefix(top.get("title", ""), top.get("game", ""))
    mark = "（新进展）" if top.get("is_update") else ""
    lines = [f"• **{g}**：{t}{mark}"]
    if len(candidates) > 1:
        rest = candidates[1:]
        rest_names = "、".join(dict.fromkeys(short_game_name(x.get("game", "")) for x in rest[:4]))
        lines.append(f"• <font color='grey'>另有 {len(rest)} 条：</font>{rest_names} 等动态见网页")
    return lines


def build_fallback_lines_en(candidates: list) -> list:
    top = candidates[0]
    g = short_game_name_en(top)
    title = str(top.get("title_en") or top.get("title") or "").strip().replace("\n", " ")
    mark = " (Update)" if top.get("is_update") else ""
    lines = [f"• **{g}**: {title}{mark}"]
    if len(candidates) > 1:
        rest = candidates[1:]
        rest_names = ", ".join(dict.fromkeys(short_game_name_en(x) for x in rest[:4]))
        lines.append(f"• <font color='grey'>More (+{len(rest)}):</font> {rest_names} on full board")
    return lines


def call_deepseek_digest_zh(grouped: dict, api_key: str):
    if not api_key:
        return None
    payload_input = {}
    for cat_key, label_zh, _, _ in CATEGORY_CONFIG:
        if cat_key not in grouped:
            continue
        items_brief = []
        for it in grouped[cat_key][:5]:
            fact, insight = split_fact_and_insight(it.get("summary", ""))
            items_brief.append({
                "game": short_game_name(it.get("game", "")),
                "priority": it.get("priority", "normal"),
                "is_update": bool(it.get("is_update")),
                "title": str(it.get("title") or "").strip(),
                "fact": fact,
                "insight": insight,
            })
        payload_input[cat_key] = {"label": label_zh, "count": len(grouped[cat_key]), "items": items_brief}

    prompt = f"""请把下面今日游戏情报浓缩成飞书群 10 秒能扫完的「大白话头条速递」，读者包含不日常玩游戏的管理层与业务团队。返回纯 JSON 对象。

输入数据：
{json.dumps(payload_input, ensure_ascii=False)}

严格规则：
1. 每个有数据的板块**只输出 1 条最核心的白话头条**（格式：`游戏名或主体：大白话结论 + 关键数字或影响`，30～55 字，禁止黑话，不要截断成半句话）。
2. 如果该板块 `count >= 2`，可在数组第 2 项补 1 条极简尾巴句（不超过 35 字），格式：`其余 X 条：用短词带过其他重点游戏和动向`；如果 `count == 1`，数组只放 1 项。
3. 严禁输出 `*`、`**` 等 Markdown 符号，严禁编造数据。

只输出 JSON 对象，键名与输入板块一致，值为字符串数组。"""

    try:
        resp = requests.post(
            "https://api.deepseek.com/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": "你是面向管理层的大白话商业情报编辑，字少重点清、绝不说圈内黑话，只输出合法 JSON 对象。"},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            },
            timeout=25,
        )
        resp.raise_for_status()
        match = re.search(r"\{.*\}", resp.json()["choices"][0]["message"]["content"].strip(), re.S)
        return json.loads(match.group(0)) if match else None
    except Exception as e:
        print(f"中文 DeepSeek 浓缩失败，自动回退基础排版：{e}")
        return None


def call_deepseek_digest_en(grouped: dict, api_key: str):
    if not api_key:
        return None
    payload_input = {}
    for cat_key, _, label_en, _ in CATEGORY_CONFIG:
        if cat_key not in grouped:
            continue
        items_brief = []
        for it in grouped[cat_key][:5]:
            raw_sum = it.get("summary_en") or it.get("summary") or ""
            fact, insight = split_fact_and_insight(raw_sum)
            items_brief.append({
                "game": short_game_name_en(it),
                "priority": it.get("priority", "normal"),
                "is_update": bool(it.get("is_update")),
                "title": str(it.get("title_en") or it.get("title") or "").strip(),
                "fact": fact,
                "insight": insight,
            })
        payload_input[cat_key] = {"label": label_en, "count": len(grouped[cat_key]), "items": items_brief}

    prompt = f"""Condense today's gaming intelligence into a 10-second executive English digest for a Lark/Feishu group ("SGG Gaming Radar"). Return ONLY a valid JSON object.

Input:
{json.dumps(payload_input, ensure_ascii=False)}

Strict Rules:
1. For each active category, output **1 top headline** in plain executive English (Format: `Game or Topic: clear takeaway + key metric or impact`, 14-26 words, zero jargon, never cut off mid-sentence).
2. If `count >= 2`, add a 2nd ultra-brief line (max 15 words) formatted as `More (+X): brief phrases covering other notable games/moves`. If `count == 1`, output an array of length 1.
3. No `*` or `**` markdown symbols. Never invent numbers.

Return ONLY a JSON object whose keys match the input category keys and values are arrays of strings, e.g.:
{{
  "shooter_mobile": ["PUBG Mobile: Winter MENA tournament kicks off alongside crossover skins to boost holiday engagement", "More (+2): Free Fire seasonal event; Delta Force global milestone"]
}}"""

    try:
        resp = requests.post(
            "https://api.deepseek.com/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": "You are a concise executive gaming intelligence editor. Write crisp plain English with zero markdown asterisks and output valid JSON only."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            },
            timeout=25,
        )
        resp.raise_for_status()
        match = re.search(r"\{.*\}", resp.json()["choices"][0]["message"]["content"].strip(), re.S)
        return json.loads(match.group(0)) if match else None
    except Exception as e:
        print(f"英文 DeepSeek 浓缩失败，自动回退基础排版：{e}")
        return None


def build_card_zh(grouped: dict, total_count: int, display_date: str, is_preview: bool, ai_digest) -> dict:
    short_date = display_date[5:].replace("-", ".") if len(display_date) >= 10 else display_date
    title_prefix = "【预览】" if is_preview else ""

    elements = [
        {
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"**{title_prefix}SGG游戏情报站**  ·  {short_date}  ·  精选 {len(grouped)} 大板块（共 {total_count} 条）",
            },
            "extra": {
                "tag": "button",
                "text": {"tag": "plain_text", "content": "完整看板 ↗"},
                "type": "primary",
                "url": BOARD_URL_ZH,
            },
        },
        {"tag": "hr"},
    ]

    for cat_key, label_zh, _, icon in CATEGORY_CONFIG:
        if cat_key not in grouped:
            continue
        candidates = grouped[cat_key]
        raw_ai_lines = ai_digest.get(cat_key) if isinstance(ai_digest, dict) else None
        if isinstance(raw_ai_lines, list) and raw_ai_lines:
            bullet_lines = [b for b in (format_bullet_md_zh(x) for x in raw_ai_lines[:2]) if b]
        else:
            bullet_lines = build_fallback_lines_zh(candidates)
        if not bullet_lines:
            bullet_lines = build_fallback_lines_zh(candidates)

        block_md = f"{icon} **{label_zh}** <font color='grey'>· {len(candidates)}条</font>\n" + "\n".join(bullet_lines)
        elements.append({"tag": "markdown", "content": block_md})

    elements.append({
        "tag": "note",
        "elements": [{"tag": "plain_text", "content": "完整商业意义拆解、按游戏筛选与原文出处，请点右上角「完整看板 ↗」"}],
    })

    return {"config": {"wide_screen_mode": True}, "elements": elements}


def build_card_en(grouped: dict, total_count: int, display_date: str, is_preview: bool, ai_digest) -> dict:
    short_date = display_date[5:].replace("-", ".") if len(display_date) >= 10 else display_date
    title_prefix = "[Preview] " if is_preview else ""

    elements = [
        {
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"**{title_prefix}SGG Gaming Radar**  ·  {short_date}  ·  {total_count} updates",
            },
            "extra": {
                "tag": "button",
                "text": {"tag": "plain_text", "content": "Full Board ↗"},
                "type": "primary",
                "url": BOARD_URL_EN,
            },
        },
        {"tag": "hr"},
    ]

    for cat_key, _, label_en, icon in CATEGORY_CONFIG:
        if cat_key not in grouped:
            continue
        candidates = grouped[cat_key]
        raw_ai_lines = ai_digest.get(cat_key) if isinstance(ai_digest, dict) else None
        if isinstance(raw_ai_lines, list) and raw_ai_lines:
            bullet_lines = [b for b in (format_bullet_md_en(x) for x in raw_ai_lines[:2]) if b]
        else:
            bullet_lines = build_fallback_lines_en(candidates)
        if not bullet_lines:
            bullet_lines = build_fallback_lines_en(candidates)

        block_md = f"{icon} **{label_en}** <font color='grey'>· {len(candidates)}</font>\n" + "\n".join(bullet_lines)
        elements.append({"tag": "markdown", "content": block_md})

    elements.append({
        "tag": "note",
        "elements": [{"tag": "plain_text", "content": "Full takeaways, game filters & verified sources on the Full Board ↗"}],
    })

    return {"config": {"wide_screen_mode": True}, "elements": elements}


def send_webhook(webhook_url: str, secret: str, card: dict):
    payload = {"msg_type": "interactive", "card": card}
    if secret:
        ts = str(int(time.time()))
        payload["timestamp"] = ts
        payload["sign"] = gen_sign(secret, ts)

    resp = requests.post(webhook_url, json=payload, timeout=20)
    resp.raise_for_status()
    res_json = resp.json()
    code = res_json.get("code") if "code" in res_json else res_json.get("StatusCode")
    if code != 0:
        raise RuntimeError(f"Webhook 返回错误：{res_json}")


def main():
    webhook_zh = (os.environ.get("FEISHU_WEBHOOK_URL") or "").strip()
    secret_zh = (os.environ.get("FEISHU_SECRET") or "").strip()
    webhook_en = (os.environ.get("FEISHU_WEBHOOK_URL_EN") or "").strip()
    secret_en = (os.environ.get("FEISHU_SECRET_EN") or "").strip()
    deepseek_key = (os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    force_send = (os.environ.get("FORCE_SEND") or "").strip().lower() == "true"

    if not webhook_zh and not webhook_en:
        raise RuntimeError("未检测到 FEISHU_WEBHOOK_URL 或 FEISHU_WEBHOOK_URL_EN，请在 GitHub Secrets 中配置。")

    state = load_json(STATE_PATH, {})
    need_zh = bool(webhook_zh) and (force_send or state.get("last_sent_date") != TODAY)
    need_en = bool(webhook_en) and (force_send or state.get("last_sent_date_en") != TODAY)

    if not need_zh and not need_en:
        print(f"今天（{TODAY}）中/英文群消息均已推送过，本次跳过。")
        return

    data = load_json(BRIEFINGS_PATH, {})
    all_items = data.get("items", []) if isinstance(data, dict) else []

    today_items = [x for x in all_items if x.get("date") == TODAY]
    is_preview = False
    display_date = TODAY

    if today_items:
        target_pool = today_items
    elif force_send and all_items:
        dates = sorted({x.get("date", "") for x in all_items if x.get("date")}, reverse=True)
        display_date = dates[0]
        target_pool = [x for x in all_items if x.get("date") == display_date]
        is_preview = True
    else:
        print(f"今日（{TODAY}）暂无新增情报，本次跳过推送。")
        return

    grouped = group_by_category(target_pool)
    if not grouped:
        print(f"日期（{display_date}）未匹配到五大板块条目，本次跳过推送。")
        return

    state_changed = False

    if need_zh:
        ai_zh = call_deepseek_digest_zh(grouped, deepseek_key)
        card_zh = build_card_zh(grouped, len(target_pool), display_date, is_preview, ai_zh)
        send_webhook(webhook_zh, secret_zh, card_zh)
        print(f"中文群推送成功（{'AI浓缩' if ai_zh else '规则兜底'}）：{len(grouped)} 个板块，日期 {display_date}，预览={is_preview}。")
        if not is_preview:
            state["last_sent_date"] = TODAY
            state["last_sent_count"] = len(target_pool)
            state["last_sent_at"] = NOW_CST.strftime("%Y-%m-%d %H:%M:%S")
            state_changed = True

    if need_en:
        ai_en = call_deepseek_digest_en(grouped, deepseek_key)
        card_en = build_card_en(grouped, len(target_pool), display_date, is_preview, ai_en)
        send_webhook(webhook_en, secret_en, card_en)
        print(f"英文群推送成功（{'AI Digest' if ai_en else 'Fallback'}）：{len(grouped)} categories, date {display_date}, preview={is_preview}.")
        if not is_preview:
            state["last_sent_date_en"] = TODAY
            state["last_sent_at_en"] = NOW_CST.strftime("%Y-%m-%d %H:%M:%S")
            state_changed = True
    elif not webhook_en:
        print("未配置 FEISHU_WEBHOOK_URL_EN，本次仅处理中文群。")

    if state_changed:
        save_json(STATE_PATH, state)


if __name__ == "__main__":
    main()

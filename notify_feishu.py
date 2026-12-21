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
BOARD_URL = "https://y1732393120-hub.github.io/acg-mena-briefing/"

CATEGORY_CONFIG = [
    ("breaking_radar", "前沿重磅", "🔥"),
    ("game_update", "重点二游", "🎮"),
    ("upcoming_acg", "新游预告", "🚀"),
    ("global_market", "全球市场", "📊"),
    ("mena_market", "中东市场", "🏜️"),
]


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


def fact_only(summary: str) -> str:
    s = str(summary or "").strip().replace("\n", " ")
    if "💡" in s:
        s = s.split("💡", 1)[0].strip()
    return s[:160]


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
                -source_count(p[1]),
                -1 if p[1].get("is_update") else 0,
                p[0],
            ),
        )
    ]


def group_by_category(items: list) -> dict:
    grouped = {}
    for cat_key, _, _ in CATEGORY_CONFIG:
        cands = [x for x in items if x.get("category") == cat_key]
        if cands:
            grouped[cat_key] = sort_candidates(cands)
    return grouped


def sanitize_line(line: str) -> str:
    s = str(line or "").strip().replace("\n", " ")
    s = s.replace("**", "").replace("*", "")
    s = re.sub(r"^[•·\-\*]\s*", "", s).strip()
    return s


def format_bullet_md(line: str) -> str:
    s = sanitize_line(line)
    if not s:
        return ""
    if "：" in s:
        head, tail = s.split("：", 1)
        head = head.strip()
        tail = tail.strip()
        if head.startswith(("其余", "其他", "另有")):
            return f"• <font color='grey'>{head}：</font>{tail}"
        if 1 <= len(head) <= 16:
            return f"• **{head}**：{tail}"
    return f"• {s}"


def build_fallback_lines(candidates: list) -> list:
    lines = []
    if len(candidates) <= 3:
        for it in candidates:
            g = short_game_name(it.get("game", ""))
            t = strip_redundant_prefix(it.get("title", ""), it.get("game", ""))
            mark = "（新进展）" if it.get("is_update") else ""
            if len(t) > 95:
                t = t[:95] + "…"
            lines.append(f"• **{g}**：{t}{mark}")
    else:
        for it in candidates[:2]:
            g = short_game_name(it.get("game", ""))
            t = strip_redundant_prefix(it.get("title", ""), it.get("game", ""))
            mark = "（新进展）" if it.get("is_update") else ""
            if len(t) > 85:
                t = t[:85] + "…"
            lines.append(f"• **{g}**：{t}{mark}")
        rest = candidates[2:]
        rest_brief = "；".join(
            f"{short_game_name(x.get('game', ''))}"
            for x in rest[:5]
        )
        suffix = " 等" if len(rest) > 5 else ""
        lines.append(f"• <font color='grey'>其余 {len(rest)} 条：</font>{rest_brief}{suffix}")
    return lines


def call_deepseek_digest(grouped: dict, api_key: str):
    if not api_key:
        return None

    payload_input = {}
    for cat_key, label, _ in CATEGORY_CONFIG:
        if cat_key not in grouped:
            continue
        payload_input[cat_key] = {
            "label": label,
            "count": len(grouped[cat_key]),
            "items": [
                {
                    "game": short_game_name(it.get("game", "")),
                    "is_update": bool(it.get("is_update")),
                    "title": str(it.get("title") or "").strip(),
                    "fact": fact_only(it.get("summary", "")),
                }
                for it in grouped[cat_key][:10]
            ],
        }

    prompt = f"""请把下面按板块分好的今日游戏行业情报，浓缩为适合飞书/Lark 群手机一屏扫读的精简速递，返回纯 JSON 对象。

输入数据：
{json.dumps(payload_input, ensure_ascii=False)}

严格规则（根据每个板块当日实际条数 count 弹性处理）：
1. 若某板块 count == 1：输出 1 条字符串，格式为 `游戏名或主体：关键事实`，保留关键日期/数字/结论，不丢信息，长度约 25~55 字（不要截断成半句话）。
2. 若某板块 count == 2 或 3：输出 2~3 条简短要点（每条约 20~42 字），格式为 `游戏名或主体：关键事实`；不要重复写两次游戏名。
3. 若某板块 count >= 4：输出 2 条最重要头条要点（每条约 20~42 字），再加 1 条浓缩汇总句，格式固定为 `其余 X 条：要点1；要点2；要点3`（X 为剩余条数，把其余重要游戏与关键动作一口气带到，总长不超过 65 字）。
4. 若某条目 is_update 为 true，可在句尾带 `（新进展）`。
5. 严禁输出 `*`、`**` 等 Markdown 符号，严禁编造数据。

只输出 JSON 对象，键名与输入板块完全一致，值为字符串数组，例如：
{{
  "breaking_radar": ["地铁2039：IGN First 揭秘废土拼装武器系统", "其余 2 条：某新作曝实机；某厂商确认档期"],
  "game_update": ["崩坏：星穹铁道：4.7 版本带动 11 月收入榜升至 Top 12，登顶中日韩新四地畅销榜"]
}}"""

    try:
        resp = requests.post(
            "https://api.deepseek.com/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": "你是精炼干练的游戏情报编辑，擅长在极少字数内保留关键数据与结论，只输出合法 JSON 对象。"},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            },
            timeout=25,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"].strip()
        match = re.search(r"\{.*\}", content, re.S)
        if not match:
            return None
        parsed = json.loads(match.group(0))
        return parsed if isinstance(parsed, dict) else None
    except Exception as e:
        print(f"DeepSeek 浓缩失败，自动回退基础排版：{e}")
        return None


def build_card(grouped: dict, total_count: int, display_date: str, watchlist: list, is_preview: bool, ai_digest) -> dict:
    short_date = display_date[5:].replace("-", ".") if len(display_date) >= 10 else display_date
    title_prefix = "【预览】" if is_preview else ""

    # 紧凑单行顶部栏（移除原本留白过大的 header 横幅）+ 右上角直达按钮
    elements = [
        {
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"**{title_prefix}二游 × 全球情报速递**  ·  {short_date}  ·  共 {total_count} 条",
            },
            "extra": {
                "tag": "button",
                "text": {"tag": "plain_text", "content": "完整看板 ↗"},
                "type": "primary",
                "url": BOARD_URL,
            },
        },
        {"tag": "hr"},
    ]

    # 每个板块独立成块，视觉区分清晰、块内紧凑
    for cat_key, label, icon in CATEGORY_CONFIG:
        if cat_key not in grouped:
            continue
        candidates = grouped[cat_key]
        raw_ai_lines = ai_digest.get(cat_key) if isinstance(ai_digest, dict) else None
        if isinstance(raw_ai_lines, list) and raw_ai_lines:
            bullet_lines = [format_bullet_md(x) for x in raw_ai_lines[:3]]
            bullet_lines = [b for b in bullet_lines if b]
        else:
            bullet_lines = build_fallback_lines(candidates)

        if not bullet_lines:
            bullet_lines = build_fallback_lines(candidates)

        block_md = f"{icon} **{label}** <font color='grey'>· {len(candidates)}条</font>\n" + "\n".join(bullet_lines)
        elements.append({"tag": "markdown", "content": block_md})

    # 底部压缩成单行浅灰备注，去掉多层留白
    if watchlist:
        wl_short = " / ".join(short_game_name(w) for w in watchlist[:4])
        footer_text = f"AI 追踪：{wl_short}  ·  完整洞察与原文出处见右上角看板"
    else:
        footer_text = "完整洞察拆解与原文出处请点右上角「完整看板 ↗」"

    elements.append(
        {
            "tag": "note",
            "elements": [{"tag": "plain_text", "content": footer_text}],
        }
    )

    return {
        "config": {"wide_screen_mode": True},
        "elements": elements,
    }


def main():
    webhook_url = (os.environ.get("FEISHU_WEBHOOK_URL") or "").strip()
    secret = (os.environ.get("FEISHU_SECRET") or "").strip()
    deepseek_key = (os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    force_send = (os.environ.get("FORCE_SEND") or "").strip().lower() == "true"

    if not webhook_url:
        raise RuntimeError("未检测到 FEISHU_WEBHOOK_URL，请在 GitHub Secrets 中配置。")

    state = load_json(STATE_PATH, {})
    if not force_send and state.get("last_sent_date") == TODAY:
        print(f"今天（{TODAY}）已推送过飞书群消息，本次跳过。")
        return

    data = load_json(BRIEFINGS_PATH, {})
    all_items = data.get("items", []) if isinstance(data, dict) else []
    watchlist = data.get("watchlist", []) if isinstance(data, dict) else []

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
        print(f"今日（{TODAY}）暂无新增情报，本次跳过飞书推送。")
        return

    grouped = group_by_category(target_pool)
    if not grouped:
        print(f"日期（{display_date}）未匹配到五大板块条目，本次跳过推送。")
        return

    ai_digest = call_deepseek_digest(grouped, deepseek_key)
    mode_tag = "AI浓缩" if ai_digest else "规则兜底"

    payload = {
        "msg_type": "interactive",
        "card": build_card(grouped, len(target_pool), display_date, watchlist, is_preview, ai_digest),
    }

    if secret:
        ts = str(int(time.time()))
        payload["timestamp"] = ts
        payload["sign"] = gen_sign(secret, ts)

    resp = requests.post(webhook_url, json=payload, timeout=20)
    resp.raise_for_status()
    res_json = resp.json()
    code = res_json.get("code") if "code" in res_json else res_json.get("StatusCode")
    if code != 0:
        raise RuntimeError(f"飞书推送返回错误：{res_json}")

    if not is_preview:
        state["last_sent_date"] = TODAY
        state["last_sent_count"] = len(target_pool)
        state["last_sent_at"] = NOW_CST.strftime("%Y-%m-%d %H:%M:%S")
        save_json(STATE_PATH, state)

    print(f"飞书推送成功（{mode_tag}）：覆盖 {len(grouped)} 个板块，当日总计 {len(target_pool)} 条，日期 {display_date}，预览={is_preview}。")


if __name__ == "__main__":
    main()

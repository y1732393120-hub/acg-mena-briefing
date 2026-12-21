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

CATEGORY_ORDER = [
    ("breaking_radar", "前沿"),
    ("game_update", "二游"),
    ("upcoming_acg", "新游"),
    ("global_market", "市场"),
    ("mena_market", "中东"),
]
CAT_LABEL = dict(CATEGORY_ORDER)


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


def source_count(item: dict) -> int:
    srcs = item.get("sources")
    if isinstance(srcs, list) and srcs:
        return len([s for s in srcs if isinstance(s, dict) and s.get("url")])
    return 1 if item.get("url") else 0


def pick_headlines_per_category(items: list) -> list:
    """每个板块最多挑 1 条头条，当天无更新的板块直接跳过不补位。"""
    selected = []
    for cat_key, _ in CATEGORY_ORDER:
        candidates = [x for x in items if x.get("category") == cat_key]
        if not candidates:
            continue
        best = max(
            enumerate(candidates),
            key=lambda pair: (
                source_count(pair[1]),
                1 if pair[1].get("is_update") else 0,
                -pair[0],
            ),
        )[1]
        selected.append(best)
    return selected


def build_card(items: list, total_count: int, display_date: str, watchlist: list, is_preview: bool) -> dict:
    short_date = display_date[5:].replace("-", ".") if len(display_date) >= 10 else display_date
    title_prefix = "【预览】" if is_preview else ""
    header_title = f"{title_prefix}二游 × 中东与全球情报速递｜{short_date}"

    lines = []
    for it in items:
        cat = it.get("category", "global_market")
        tag = CAT_LABEL.get(cat, "资讯")
        game = short_game_name(it.get("game", ""))
        update_mark = " ↗新进展" if it.get("is_update") else ""
        title = str(it.get("title") or "").strip().replace("\n", " ")
        if len(title) > 48:
            title = title[:48] + "…"
        lines.append(f"**[{tag}] {game}**{update_mark}\n{title}")

    body_md = "\n\n".join(lines)
    more_count = max(0, total_count - len(items))
    note_parts = [f"本期共更新 {total_count} 条"]
    if more_count > 0:
        note_parts.append(f"另有 {more_count} 条未展开")
    note_parts.append("完整洞察拆解与原文出处请点下方按钮查看")

    elements = [
        {
            "tag": "div",
            "text": {"tag": "lark_md", "content": body_md},
        }
    ]

    if watchlist:
        wl_short = " / ".join(short_game_name(w) for w in watchlist[:4])
        elements.append(
            {
                "tag": "note",
                "elements": [
                    {"tag": "plain_text", "content": f"AI 持续追踪中：{wl_short}"}
                ],
            }
        )

    elements.extend(
        [
            {"tag": "hr"},
            {
                "tag": "note",
                "elements": [
                    {"tag": "plain_text", "content": " · ".join(note_parts)}
                ],
            },
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "打开完整情报看板 ↗"},
                        "type": "primary",
                        "url": BOARD_URL,
                    }
                ],
            },
        ]
    )

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "template": "indigo",
            "title": {"tag": "plain_text", "content": header_title},
        },
        "elements": elements,
    }


def main():
    webhook_url = (os.environ.get("FEISHU_WEBHOOK_URL") or "").strip()
    secret = (os.environ.get("FEISHU_SECRET") or "").strip()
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
        # 手动强制测试且今日暂无新增时，取最近一天的真实数据做预览
        dates = sorted({x.get("date", "") for x in all_items if x.get("date")}, reverse=True)
        display_date = dates[0]
        target_pool = [x for x in all_items if x.get("date") == display_date]
        is_preview = True
    else:
        print(f"今日（{TODAY}）暂无新增情报，本次跳过飞书推送。")
        return

    selected = pick_headlines_per_category(target_pool)
    if not selected:
        print(f"日期（{display_date}）未匹配到五大板块的头条条目，本次跳过飞书推送。")
        return

    payload = {
        "msg_type": "interactive",
        "card": build_card(selected, len(target_pool), display_date, watchlist, is_preview),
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

    # 仅在推送了今日真实数据时记录已发送日期，预览测试不占用当日名额
    if not is_preview:
        state["last_sent_date"] = TODAY
        state["last_sent_count"] = len(target_pool)
        state["last_sent_at"] = NOW_CST.strftime("%Y-%m-%d %H:%M:%S")
        save_json(STATE_PATH, state)

    print(f"飞书推送成功：按板块各选头条共 {len(selected)} 条（当日总计 {len(target_pool)} 条，日期 {display_date}，预览模式={is_preview}）。")


if __name__ == "__main__":
    main()

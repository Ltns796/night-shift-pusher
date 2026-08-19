#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
夜班班次每日推送（服务端版，独立于本机）
- 按规则计算当天班次（上半夜/下半夜）
- 通过 PushPlus 把消息推送到个人微信（服务通知）
- 部署在服务器/Serverless 上用 cron 每天中午触发，与本机是否在线无关

环境变量：
  PUSHPLUS_TOKEN  你的 PushPlus 令牌（必填，sent via secret/env）
命令行：
  python3 push_shift.py            # 真正推送
  python3 push_shift.py --dry-run  # 只打印将要发送的内容，不发请求（用于本地验证）
"""

import os
import sys
import json
import urllib.parse
import urllib.request
from datetime import date, timedelta

# ===== 规则配置（与网页应用保持一致）=====
# 锚点：2026年8月，该月1号为「下半夜」(index 1)；故8月11-20为上半夜、21-月末为下半夜
ANCHOR_YEAR = 2026
ANCHOR_MONTH = 8
ANCHOR_SHIFT = 1  # 0 = 上半夜, 1 = 下半夜

PUSHPLUS_URL = "https://www.pushplus.plus/send"


def node_of_day(d: int) -> int:
    """每月节点：1-10 -> 0, 11-20 -> 1, 21-月末 -> 2"""
    if d <= 10:
        return 0
    if d <= 20:
        return 1
    return 2


def shift_index(d: date) -> int:
    months = (d.year - ANCHOR_YEAR) * 12 + (d.month - ANCHOR_MONTH)
    total = months * 3 + node_of_day(d.day)
    return (ANCHOR_SHIFT + total) % 2


def shift_name(i: int) -> str:
    return "上半夜" if i == 0 else "下半夜"


def is_node(day: int) -> bool:
    return day in (1, 11, 21)


def next_switch(from_date: date):
    """返回 from_date 之后的下一个切换节点日期"""
    d = from_date + timedelta(days=1)
    for _ in range(400):
        if is_node(d.day):
            return d
        d += timedelta(days=1)
    return None


def build_message(today: date):
    idx = shift_index(today)
    name = shift_name(idx)
    nx = next_switch(today)
    if nx:
        nx_name = shift_name(shift_index(nx))
        next_part = f"下次切换在{nx.month}月{nx.day}日（将变为【{nx_name}】）。"
    else:
        next_part = ""
    week = "日一二三四五六"[today.weekday()]
    msg = (f"今天是{today.month}月{today.day}日（周{week}），"
           f"今晚为【{name}】工作。{next_part}")
    if is_node(today.day):
        msg += "⚠️ 今天切换班次"
    return "🌙 夜班提醒｜" + msg, msg


def send_pushplus(token: str, title: str, content: str) -> dict:
    params = {
        "token": token,
        "title": title,
        "content": content,
    }
    url = PUSHPLUS_URL + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "night-shift-pusher"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body)


def main():
    today = date.today()
    title, content = build_message(today)

    if "--dry-run" in sys.argv:
        print("[DRY-RUN] 今天:", today.isoformat())
        print("[DRY-RUN] 标题:", title)
        print("[DRY-RUN] 内容:", content)
        print("[DRY-RUN] 未发送请求。")
        return

    token = os.environ.get("PUSHPLUS_TOKEN")
    if not token:
        print("ERROR: 未设置环境变量 PUSHPLUS_TOKEN", file=sys.stderr)
        sys.exit(1)

    try:
        result = send_pushplus(token, title, content)
        print("PushPlus 返回:", result)
        if result.get("code") != 200:
            print("WARNING: 推送可能失败，请检查 token 与额度。", file=sys.stderr)
            sys.exit(2)
    except Exception as e:  # noqa
        print("ERROR: 调用 PushPlus 失败:", e, file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()

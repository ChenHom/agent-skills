#!/usr/bin/env python3
"""派工前看 Codex、Agy 的剩餘額度、重置時間與配速餘裕。

配速餘裕＝剩餘% −（距重置分鐘 − 30）÷ 視窗分鐘 × 100。
負數：照目前的平均速度，會在重置前 30 分鐘以上就用完。
Codex 先讀環境變數 QUOTA_JSON_URL 指的 quota.json，沒設、讀不到、太舊或沒資料就問本機
codex app-server；Agy 用 agy usage。
"""
import json
import os
import ssl
import subprocess
import tempfile
import threading
import urllib.request
from datetime import datetime, timezone

QUOTA_URL = os.environ.get("QUOTA_JSON_URL")
WINDOW_MIN = {"five_hour": 300, "5h": 300, "seven_day": 10080, "weekly": 10080}
now = datetime.now(timezone.utc)
rows = []  # (工具, 視窗分鐘, 剩餘%, 重置時間)


def codex_from_quota_json():
    if not QUOTA_URL:
        raise RuntimeError("沒設 QUOTA_JSON_URL")
    ctx = ssl._create_unverified_context()  # 區網自簽憑證；只讀額度數字
    q = json.load(urllib.request.urlopen(QUOTA_URL, timeout=10, context=ctx))
    age = (now - datetime.fromisoformat(q["generatedAt"])).total_seconds() / 60
    if age > 15:
        raise RuntimeError(f"資料是 {age:.0f} 分鐘前的")
    found = [("Codex", WINDOW_MIN[w], v["all"]["remainingPercent"], datetime.fromisoformat(v["all"]["resetsAt"]))
             for acc in q["providers"].get("codex", []) for w, v in acc["windows"].items() if v and v.get("all")]
    if not found:
        raise RuntimeError("沒有 Codex 資料")
    return found


def codex_from_app_server():
    p = subprocess.Popen(["codex", "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, cwd=tempfile.gettempdir())
    timer = threading.Timer(20, p.kill)  # 卡住時最多等 20 秒
    timer.start()
    try:
        for m in ({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"clientInfo": {"name": "quota", "version": "0"}}},
                  {"jsonrpc": "2.0", "method": "initialized"},
                  {"jsonrpc": "2.0", "id": 2, "method": "account/rateLimits/read"}):
            p.stdin.write(json.dumps(m) + "\n")
        p.stdin.flush()
        for line in p.stdout:
            msg = json.loads(line)
            if msg.get("id") == 2:
                rl = msg["result"]["rateLimits"]
                return [("Codex", w["windowDurationMins"], 100 - w["usedPercent"],
                         datetime.fromtimestamp(w["resetsAt"], timezone.utc))
                        for w in (rl.get("primary"), rl.get("secondary")) if w]
        raise RuntimeError("app-server 沒回額度")
    finally:
        timer.cancel()
        p.kill()


try:
    rows += codex_from_quota_json()
except Exception as e:
    print(f"Codex：quota.json 不能用（{e}），改問本機 codex app-server")
    try:
        rows += codex_from_app_server()
    except Exception as e2:
        print(f"Codex：本機也查不到（{e2}）")

try:
    out = subprocess.run(["agy", "usage", "--json"], capture_output=True, text=True, timeout=30).stdout
    for g in json.loads(out)["command"]["data"]["groups"]:
        tool = "Agy Gemini" if g["name"].startswith("Gemini") else "Agy Claude"
        for b in g["buckets"]:
            # 視窗還沒開始用時沒有 reset_time，當成現在重置
            reset = datetime.fromisoformat(b["reset_time"]) if "reset_time" in b else now
            rows.append((tool, WINDOW_MIN[b["window"]], b["remaining_fraction"] * 100, reset))
except Exception as e:
    print(f"Agy：agy usage 讀不到（{e}）")


def dur(minutes):
    d, rem = divmod(int(minutes), 1440)
    return f"{d}d{rem // 60}h" if d else f"{rem // 60}h{rem % 60:02d}m"


print("工具\t\t視窗\t剩餘\t重置（本地）\t距重置\t配速餘裕")
for tool, wmin, rem, reset in rows:
    left = max(0, (reset - now).total_seconds() / 60)
    margin = rem - max(0, left - 30) / wmin * 100
    flag = "用完" if rem < 1 and left > 30 else ("超速" if margin < 0 else "")
    print(f"{tool:<10}\t{'5h' if wmin == 300 else '週'}\t{rem:.0f}%\t"
          f"{reset.astimezone():%m-%d %H:%M}\t{dur(left)}\t{margin:+.0f} {flag}")

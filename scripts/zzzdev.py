"""一条龙后端调试 CLI（免手动截图/点界面）。

前置：以管理员身份在 app 目录启动后端
  PYTHONPATH=src PYTHONUNBUFFERED=1 ./.venv/Scripts/python.exe -m zzz_od.backend.entry.server

用法（在任意目录）：
  python scripts/zzzdev.py status                  # 后端健康 + 上次运行结果
  python scripts/zzzdev.py capture out.png         # 保存 1920x1080 截图
  python scripts/zzzdev.py analyze [out.png]       # 截图 + OCR 文本 + 画面识别
  python scripts/zzzdev.py run bangshou_training   # 触发运行并轮询到结束
  python scripts/zzzdev.py stop                    # 停止当前运行
  python scripts/zzzdev.py log 40                  # 后端日志尾部
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.parse
import urllib.request

BASE = os.environ.get("ZZZ_BACKEND", "http://127.0.0.1:23001")
APP_DIR = os.environ.get("ZZZ_APP_DIR", r"C:\Users\wr\ZenlessZoneZero-OneDragon-v2.6.1-Full-Environment\app")
LOG = os.path.join(APP_DIR, ".debug", "zzz_od_mcp", "main_server.log")


def _get(path: str, timeout: float = 30) -> bytes:
    with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
        return r.read()


def _post(path: str, timeout: float = 30) -> bytes:
    req = urllib.request.Request(BASE + path, method="POST", data=b"")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _json(path: str, timeout: float = 30) -> dict:
    return json.loads(_get(path, timeout).decode("utf-8", "replace"))


def cmd_status() -> int:
    try:
        print("health:", _json("/health", 3))
    except Exception as e:  # noqa: BLE001
        print("后端未启动:", e)
        return 1
    st = _json("/game/status", 5)
    keys = ("state", "app", "current_node", "last_status", "failed_node", "duration_seconds", "started_at")
    print("status:", {k: st.get(k) for k in keys if k in st})
    return 0


def cmd_capture(out: str) -> int:
    data = _get("/game/capture", 30)
    with open(out, "wb") as f:
        f.write(data)
    print("saved", out, len(data), "bytes")
    return 0


def cmd_analyze(out: str | None) -> int:
    res = _json("/game/analyze", 60)
    if out:
        cmd_capture(out)
    print("screens:", res.get("screens"))
    for t in res.get("ocr_texts") or []:
        if isinstance(t, dict):
            cx, cy = t["x"] + t["width"] // 2, t["y"] + t["height"] // 2
            print(f"  {t['text']!r} rect=({t['x']},{t['y']},{t['x'] + t['width']},{t['y'] + t['height']}) center=({cx},{cy})")
        else:
            print("  ", t)
    if res.get("screenshot_path"):
        print("screenshot_path:", res["screenshot_path"])
    return 0


def cmd_run(app_id: str, block: bool = True, timeout: int = 300) -> int:
    q = urllib.parse.urlencode({"app_id": app_id, "block": "true" if block else "false"})
    print("start:", _post(f"/game/run/standalone?{q}", 30).decode("utf-8", "replace"))
    t0 = time.time()
    time.sleep(1.5)
    while time.time() - t0 < timeout:
        st = _json("/game/status", 10)
        state = st.get("state")
        if state != "running":
            print("result:", json.dumps(st, ensure_ascii=False))
            return 0 if state == "success" else 1
        print(f"  running node={st.get('current_node')} retry={st.get('retry_count')}")
        time.sleep(3)
    print("timeout")
    return 1


def cmd_stop() -> int:
    print(_post("/game/stop", 10).decode("utf-8", "replace"))
    return 0


def cmd_log(n: int) -> int:
    with open(LOG, "rb") as f:
        lines = f.read().decode("utf-8", "replace").splitlines()
    print("\n".join(lines[-n:]))
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "status":
        return cmd_status()
    if cmd == "capture":
        return cmd_capture(args[0] if args else "now.png")
    if cmd == "analyze":
        return cmd_analyze(args[0] if args else None)
    if cmd == "run":
        return cmd_run(args[0] if args else "bangshou_training")
    if cmd == "stop":
        return cmd_stop()
    if cmd == "log":
        return cmd_log(int(args[0]) if args else 40)
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

"""静态服务 + 素材一键更新接口。

用法：
    python web\\serve.py [port]

页面仍是 http://127.0.0.1:8080/web/site/ ，额外提供：
    POST /api/update            启动更新流水线（已在跑则忽略）
    POST /api/update?offline=1  跳过 git 拉取（仅重建映射/清单/网页）
    GET  /api/update/status     查询进度与日志
"""
import json
import os
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = r"D:\Live2D"
PY = sys.executable
MODELS = os.path.join(ROOT, "AzurLaneLive2D")

STEPS_ONLINE = [
    ("拉取模型仓库", ["git", "-C", MODELS, "pull", "--ff-only"]),
    ("拉取模型文件", ["git", "-C", MODELS, "lfs", "pull",
                    "--include=Live2D/*/*.moc3,Live2D/*/textures/*.png"]),
    ("重建皮肤映射", [PY, "voice-tools/build_skin_map.py"]),
    ("抓取语音", [PY, "voice-tools/fetch_many.py", "6"]),
    ("校验语音", [PY, "voice-tools/verify_voices.py", "--fix"]),
    ("生成动作名副本", [PY, "voice-tools/rename_by_action.py"]),
    ("重建清单", [PY, "voice-tools/build_manifest.py"]),
    ("重建台词", [PY, "tools/build_voice_texts.py"]),
    ("补中文名", [PY, "tools/build_zh_names.py"]),
    ("重建网页", ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", os.path.join(ROOT, "web", "rebuild.ps1")]),
]

STEPS_OFFLINE = [s for s in STEPS_ONLINE if s[0] not in ("拉取模型仓库", "拉取模型文件")]

STATE = {
    "running": False,
    "step": 0,
    "total": 0,
    "label": "",
    "log": [],
    "done": False,
    "ok": False,
    "startedAt": 0,
    "finishedAt": 0,
}
LOCK = threading.Lock()


def run_pipeline(steps):
    global STATE
    ok = True
    with LOCK:
        STATE.update(running=True, done=False, ok=False, step=0, total=len(steps),
                     log=[], label="准备中", startedAt=time.time(), finishedAt=0)
    for i, (label, cmd) in enumerate(steps):
        with LOCK:
            STATE["step"] = i
            STATE["label"] = label
            STATE["log"].append(f"[{i + 1}/{len(steps)}] {label} ...")
        try:
            proc = subprocess.run(
                cmd, cwd=ROOT, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=3600,
            )
            tail = (proc.stdout or "").strip().splitlines()[-6:]
            for line in tail:
                with LOCK:
                    STATE["log"].append("    " + line[:300])
            if proc.returncode != 0:
                ok = False
                with LOCK:
                    STATE["log"].append(f"    失败（exit {proc.returncode}）：{(proc.stderr or '').strip()[:300]}")
                break
        except Exception as exc:  # noqa: BLE001
            ok = False
            with LOCK:
                STATE["log"].append(f"    异常：{exc}")
            break
    with LOCK:
        STATE.update(running=False, done=True, ok=ok, finishedAt=time.time(),
                     label="完成" if ok else "失败")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def log_message(self, fmt, *args):  # 静音，避免刷屏
        pass

    def _json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/update/status":
            with LOCK:
                self._json(dict(STATE))
            return
        if parsed.path == "/api/ping":
            self._json({"ok": True})
            return
        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/update":
            self._json({"error": "not found"}, 404)
            return

        with LOCK:
            if STATE["running"]:
                self._json({"started": False, "reason": "already running"})
                return

        offline = parse_qs(parsed.query).get("offline", ["0"])[0] in ("1", "true", "yes")
        steps = STEPS_OFFLINE if offline else STEPS_ONLINE
        threading.Thread(target=run_pipeline, args=(steps,), daemon=True).start()
        self._json({"started": True, "steps": len(steps), "offline": offline})


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    os.chdir(ROOT)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"服务已启动： http://127.0.0.1:{port}/web/site/")
    print("一键更新接口： POST /api/update（加 ?offline=1 跳过 git 拉取）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")


if __name__ == "__main__":
    main()

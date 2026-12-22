"""补齐待机语音的空闲/动作判断（CRLF 安全）。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

ok = True

# 1) 状态变量
if "IDLE_QUIET_MS" in text:
    print("状态变量: 已存在")
else:
    pattern = re.compile(r"let idleTimer = 0;\r?\nlet idleVoiceEnabled = true;")
    if pattern.search(text):
        replacement = (
            "let idleTimer = 0;\r\n"
            "let idleVoiceEnabled = true;\r\n"
            "\r\n"
            "/** 待机语音：至少静默这么久没操作才允许说话 */\r\n"
            "const IDLE_QUIET_MS = 45000;\r\n"
            "/** 最后一次用户操作的时间戳 */\r\n"
            "let lastActionAt = performance.now();\r\n"
            "/** 用户触发的动作预计结束时间（期间不插待机语音） */\r\n"
            "let motionBusyUntil = 0;\r\n"
            "\r\n"
            "function markAction(): void {\r\n"
            "  lastActionAt = performance.now();\r\n"
            "}\r\n"
            "\r\n"
            "function markMotionBusy(ms: number): void {\r\n"
            "  motionBusyUntil = Math.max(motionBusyUntil, performance.now() + ms);\r\n"
            "}"
        )
        text = pattern.sub(lambda m: replacement, text, count=1)
        print("状态变量: 完成")
    else:
        print("状态变量: !! 锚点缺失")
        ok = False

# 2) 待机说话逻辑
if "quiet" in text and "motionBusy" in text:
    print("待机逻辑: 已存在")
else:
    pattern2 = re.compile(
        r"/\*\* 隔一段时间（22–40s）自己说一句，像游戏里的秘书舰 \*/\r?\n"
        r"function idleTalk\(\): void \{.*?\r?\n\}\r?\n\r?\n"
        r"function scheduleIdleTalk\(\): void \{.*?\r?\n\}",
        re.S,
    )
    if pattern2.search(text):
        replacement2 = (
            "/**\r\n"
            " * 待机说话：只有「长时间没有操作」且「没有动作在播」时才开口，\r\n"
            " * 否则推迟 5 秒再看，避免动作播放期间突然插一句。\r\n"
            " */\r\n"
            "function idleTalk(): void {\r\n"
            "  const now = performance.now();\r\n"
            "  const quiet = now - lastActionAt >= IDLE_QUIET_MS;\r\n"
            "  const motionBusy = now < motionBusyUntil;\r\n"
            "\r\n"
            "  if (!idleVoiceEnabled || !currentEntry || !audio.paused || !quiet || motionBusy) {\r\n"
            "    scheduleIdleTalk(5000);\r\n"
            "    return;\r\n"
            "  }\r\n"
            "\r\n"
            "  const file = pickIdleVoice();\r\n"
            "  if (file) playVoice(currentAsset, file);\r\n"
            "  scheduleIdleTalk();\r\n"
            "}\r\n"
            "\r\n"
            "function scheduleIdleTalk(delay?: number): void {\r\n"
            "  window.clearTimeout(idleTimer);\r\n"
            "  const wait = delay ?? 22000 + Math.random() * 18000;\r\n"
            "  idleTimer = window.setTimeout(idleTalk, wait);\r\n"
            "}"
        )
        text = pattern2.sub(lambda m: replacement2, text, count=1)
        print("待机逻辑: 完成")
    else:
        print("待机逻辑: !! 锚点缺失")
        ok = False

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

sys.exit(0 if ok else 1)

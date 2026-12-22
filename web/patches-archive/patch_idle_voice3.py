"""切换皮肤时重置待机语音计时。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

old = "  // 切皮肤的第一件事：立刻掐掉上一个角色的语音\r\n  stopVoice();\r\n  flashTransition();"
new = (
    "  // 切皮肤的第一件事：立刻掐掉上一个角色的语音\r\n"
    "  stopVoice();\r\n"
    "  flashTransition();\r\n"
    "  markAction();\r\n"
    "  motionBusyUntil = 0;\r\n"
    "  scheduleIdleTalk();"
)

if "markAction();\r\n  motionBusyUntil = 0;" in text:
    print("已存在")
elif old in text:
    text = text.replace(old, new, 1)
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("已加入切皮肤重置")
else:
    print("!! 锚点缺失")
    sys.exit(1)

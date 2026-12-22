"""视线跟随只在画布上生效（CRLF 安全）。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

if "UI 上时不做视线跟随" in text:
    print("已存在")
    sys.exit(0)

pattern = re.compile(
    r"      const now = performance\.now\(\);\r?\n"
    r"      if \(now - lastPointer < 33\) return;\r?\n"
    r"      lastPointer = now;\r?\n"
    r"      lookAt\(event\.clientX, event\.clientY\);"
)

replacement = (
    "      // 指针在抽屉/列表等 UI 上时不做视线跟随\r\n"
    "      if (!(event.target instanceof HTMLCanvasElement)) return;\r\n"
    "      const now = performance.now();\r\n"
    "      if (now - lastPointer < 33) return;\r\n"
    "      lastPointer = now;\r\n"
    "      lookAt(event.clientX, event.clientY);"
)

if not pattern.search(text):
    print("!! 未匹配")
    sys.exit(1)

text = pattern.sub(replacement, text, count=1)
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("视线跟随已加画布判断")

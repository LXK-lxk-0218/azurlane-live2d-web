"""把 resolveStartIndex 移到模块作用域（之前误插进 reloadManifest 里）。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

pattern = re.compile(
    r"/\*\*\r?\n \* 挑选启动要显示的皮肤：.*?\r?\nasync function resolveStartIndex\(all: SkinEntry\[\], preferred: string\): Promise<number> \{.*?\r?\n\}\r?\n\r?\n",
    re.S,
)
m = pattern.search(text)
if not m:
    print("!! 找不到已插入的 helper")
    sys.exit(1)

helper = m.group(0)
text = text[:m.start()] + text[m.end():]
print("已从原位置移除 helper")

anchor = "export async function initSkinPicker(): Promise<void> {"
if anchor not in text:
    print("!! 找不到 initSkinPicker")
    sys.exit(1)

text = text.replace(anchor, helper + anchor, 1)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

for line_no, line in enumerate(text.splitlines(), 1):
    if "resolveStartIndex" in line or "export async function initSkinPicker" in line:
        print(f"L{line_no}: {line.strip()}")

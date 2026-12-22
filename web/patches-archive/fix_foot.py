"""Repair the drawer foot markup (PowerShell inserted literal `r`n) and check canvas z-index."""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\index.html"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

before = text
text = text.replace("BGM</button>`r`n      <span>", "BGM</button>\n      <span>")
if text != before:
    print("foot 修复完成")
else:
    print("foot 无需修复")

# 确认 canvas 的 z-index 是 1
m = re.search(r"body > canvas \{[^}]*\}", text)
print("canvas 规则:", " ".join(m.group(0).split()) if m else "未找到")

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

"""修正文档里过时的双击说明。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

text = text.replace(
    "| 双击画布 | 复位到 1.0× |\r\n| `F` 键 | 切全屏（原来双击是全屏，已让位给复位） |",
    "| 双击画布 | 切换全屏 |\r\n| **Ctrl + 双击画布** | 缩放复位到 1.0× |\r\n| `F` 键 | 也能切全屏 |",
)
text = text.replace(
    "| 双击画布 | 复位到 1.0× |\n| `F` 键 | 切全屏（原来双击是全屏，已让位给复位） |",
    "| 双击画布 | 切换全屏 |\n| **Ctrl + 双击画布** | 缩放复位到 1.0× |\n| `F` 键 | 也能切全屏 |",
)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("已更新：")
for line in text.splitlines():
    if "双击" in line and "README" not in line:
        print("  ", line.strip())

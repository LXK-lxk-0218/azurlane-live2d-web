"""移除右键热区提示功能。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
HTML = rf"{DEMO}\index.html"
SKINS = rf"{DEMO}\src\skins.ts"

# ---------- index.html ----------
with io.open(HTML, encoding="utf-8", newline="") as f:
    html = f.read()

html = html.replace('  <div id="hotzone-layer"></div>\n', "")

start = html.find("    #hotzone-layer {")
end = html.find("    #bubble {")
if start >= 0 and end > start:
    html = html[:start] + html[end:]
    print("index.html: 移除 CSS 与元素")
else:
    print("index.html: 未找到对应块（可能已删）")

with io.open(HTML, "w", encoding="utf-8", newline="") as f:
    f.write(html)

# ---------- skins.ts ----------
with io.open(SKINS, encoding="utf-8", newline="") as f:
    ts = f.read()

pattern = re.compile(
    r"let hotzoneOn = false;.*?(?=function bindGestures\(\): void \{)",
    re.S,
)
if "hotzoneOn" in ts:
    ts = pattern.sub("", ts, count=1)
    print("skins.ts: 移除 toggleHotzones")
else:
    print("skins.ts: toggleHotzones 不存在")

listener = """  const hotzoneCanvas = document.querySelector('canvas');
  hotzoneCanvas?.addEventListener('contextmenu', (event) => {
    event.preventDefault();
    toggleHotzones();
  });
"""
if listener in ts:
    ts = ts.replace(listener, "", 1)
    print("skins.ts: 移除右键监听")
else:
    print("skins.ts: 右键监听不存在")

cleanup = "  if (hotzoneOn) toggleHotzones();\n"
if cleanup in ts:
    ts = ts.replace(cleanup, "", 1)
    print("skins.ts: 移除切皮肤清理")

with io.open(SKINS, "w", encoding="utf-8", newline="") as f:
    f.write(ts)

left = [l for l in ts.splitlines() if "hotzone" in l.lower()]
print("残留 hotzone 行数:", len(left))
for l in left[:5]:
    print("  ", l.strip())

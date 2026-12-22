"""Switch the demo build to a relative base path and drop sample resources."""
import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"

path = os.path.join(DEMO, "vite.config.mts")
text = io.open(path, encoding="utf-8", newline="").read()
if "base: './'" not in text:
    text = text.replace("base: '/',", "base: './',", 1)
    io.open(path, "w", encoding="utf-8", newline="").write(text)
    print("vite.config.mts: base -> './'")
else:
    print("vite.config.mts: already relative")

path2 = os.path.join(DEMO, "copy_resources.js")
text2 = io.open(path2, encoding="utf-8", newline="").read()
old = "  {src: '../../Resources', dst: './public/Resources'},"
if old in text2:
    text2 = text2.replace(old, "", 1)
    io.open(path2, "w", encoding="utf-8", newline="").write(text2)
    print("copy_resources.js: 不再复制示例 Resources")
else:
    print("copy_resources.js: already trimmed")

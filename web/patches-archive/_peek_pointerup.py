"""打印 pointerup 处理函数原文，便于精确改写。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

idx = text.find("addEventListener('pointerup'")
print(repr(text[idx - 40 : idx + 320]))

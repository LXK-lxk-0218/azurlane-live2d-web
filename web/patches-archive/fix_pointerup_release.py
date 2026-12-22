"""手势收尾不再依赖 pointerup 的位置：只要是在画布上按下的，松手/取消都要复位状态。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

# pointerup：去掉 target 判断（downAt 已能保证只处理从画布开始的手势）
pattern = re.compile(
    r"  window\.addEventListener\('pointerup', \(event\) => \{\r?\n"
    r"    if \(!\(event\.target instanceof HTMLCanvasElement\)\) return;\r?\n"
    r"    if \(!downAt\) return;"
)

if pattern.search(text):
    text = pattern.sub(
        "  window.addEventListener('pointerup', (event) => {\r\n"
        "    // 只要是在画布上按下过（downAt 非 0），松手位置在抽屉里也要正常收尾\r\n"
        "    if (!downAt) return;",
        text,
        count=1,
    )
    print("pointerup 已放宽收尾条件")
else:
    print("pointerup 锚点未命中（可能已修改）")

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

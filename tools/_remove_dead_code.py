"""P1：删除已无调用的死代码（部件透明度复位那一套）。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\lappmodel.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

before_len = len(text)

# 1) 加载完成时的调用
text = re.sub(
    r"\s*// 这个瞬间的部件透明度就是默认外观，记下来用于跨动作复位\r?\n\s*this\.capturePartDefaults\(\);",
    "",
    text,
    count=1,
)

# 2) capturePartDefaults 方法
text, n2 = re.subn(
    r"  /\*\*\r?\n   \* 记录当前部件透明度（模型刚加载完时的默认外观）\r?\n   \*/\r?\n"
    r"  private capturePartDefaults\(\): void \{.*?\r?\n  \}\r?\n\r?\n",
    "",
    text,
    count=1,
    flags=re.S,
)

# 3) resetPartOpacities 方法
text, n3 = re.subn(
    r"  /\*\*\r?\n   \* 把部件透明度恢复成默认外观。.*?\r?\n  \}\r?\n\r?\n",
    "",
    text,
    count=1,
    flags=re.S,
)

# 4) 字段
text = re.sub(r"  private _partDefaults: number\[\] \| null = null;\r?\n\r?\n", "", text, count=1)
text = re.sub(r"  private _baselineParts: number\[\] \| null = null;\r?\n", "", text, count=1)

# 5) captureBaseline 里的部件快照
text = re.sub(
    r"\s*const parts: number\[\] = \[\];\r?\n"
    r"\s*const partCount: number = this\._model\.getPartCount\(\);\r?\n"
    r"\s*for \(let i = 0; i < partCount; i\+\+\) \{\r?\n"
    r"\s*parts\.push\(this\._model\.getPartOpacityByIndex\(i\)\);\r?\n"
    r"\s*\}\r?\n",
    "\n",
    text,
    count=1,
)
text = re.sub(r"\s*this\._baselineParts = parts;", "", text, count=1)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print(f"capturePartDefaults 删除: {'成功' if n2 else '未匹配'}")
print(f"resetPartOpacities 删除: {'成功' if n3 else '未匹配'}")
print(f"文件长度: {before_len} -> {len(text)}")

left = [line.strip() for line in text.splitlines() if any(
    key in line for key in ("resetPartOpacities", "_partDefaults", "capturePartDefaults", "_baselineParts")
)]
print("残留:", left if left else "无")

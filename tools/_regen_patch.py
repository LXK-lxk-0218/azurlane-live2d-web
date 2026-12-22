"""重新生成 SDK 补丁文件（修正 diff 文件头与 hunk 行号）。"""
import difflib
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D\web"
TARGET_REL = "Framework/src/motion/cubismmotion.ts"
TARGET = os.path.join(ROOT, "_sdk", "sdk", "CubismSdkForWeb-5-r.3", *TARGET_REL.split("/"))
OUT = os.path.join(ROOT, "sdk-patches", "cubismmotion-partopacity.patch")

with io.open(TARGET, encoding="utf-8", newline="") as f:
    current = f.read()

# 取当前文件里已打补丁的那段（含注释）作为 new 侧
new_start = current.find("    for (\n      ;\n      c < this._motionData.curveCount &&\n      curves.at(c).type ==\n        CubismMotionCurveTarget.CubismMotionCurveTarget_PartOpacity;\n      ++c\n    ) {\n      // [Azure-Gravure 修复]")
if new_start < 0:
    # CRLF 兼容
    new_start = current.find("    for (\r\n      ;\r\n      c < this._motionData.curveCount &&")
if new_start < 0:
    print("!! 找不到补丁块")
    sys.exit(1)

# 找到该块结束（对应的闭合大括号）
brace_start = current.find("{", new_start)
depth = 0
pos = brace_start
while pos < len(current):
    ch = current[pos]
    if ch == "{":
        depth += 1
    elif ch == "}":
        depth -= 1
        if depth == 0:
            break
    pos += 1
new_block = current[new_start:pos + 1]

# 还原 old 侧：把 new 的改动替换回去
old_block = new_block
old_block = old_block.replace(
    "      // [Azure-Gravure 修复] 原版用 getParameterIndex 查「部件名」——部件 id 不在参数表里，\n"
    "      // 永远返回 -1 被 continue 掉，PartOpacity 曲线从未生效，换装部件就全部同时可见。\n",
    "",
).replace(
    "      // [Azure-Gravure 修复] 原版用 getParameterIndex 查「部件名」——部件 id 不在参数表里，\r\n"
    "      // 永远返回 -1 被 continue 掉，PartOpacity 曲线从未生效，换装部件就全部同时可见。\r\n",
    "",
)
old_block = old_block.replace(
    "      const partOpacityIndex: number = model.getPartIndex(curves.at(c).id);",
    "      // Find parameter index.\n      parameterIndex = model.getParameterIndex(curves.at(c).id);",
).replace(
    "      const partOpacityIndex: number = model.getPartIndex(curves.at(c).id);",
    "",
)
old_block = re.sub(r"\s*// 与参数一样按 fadeWeight 混合.*?model\.setPartOpacityByIndex\(partOpacityIndex, mixedOpacity\);",
                   "      model.setParameterValueByIndex(parameterIndex, value);", old_block, flags=re.S)
old_block = old_block.replace("if (partOpacityIndex == -1)", "if (parameterIndex == -1)")

# 统一成 LF 再 diff
old_lines = old_block.replace("\r\n", "\n").splitlines(keepends=True)
new_lines = new_block.replace("\r\n", "\n").splitlines(keepends=True)

start_line = current[:new_start].count("\n") + 1

diff = list(difflib.unified_diff(
    old_lines, new_lines,
    fromfile=f"a/{TARGET_REL}", tofile=f"b/{TARGET_REL}", n=3,
))

# 重写 hunk 头的行号（difflib 从 1 开始，需要偏移到真实行号）
fixed = []
for line in diff:
    if line.startswith("@@"):
        m = re.match(r"@@ -(\d+),(\d+) \+(\d+),(\d+) @@", line)
        if m:
            a, an, b, bn = (int(x) for x in m.groups())
            fixed.append(f"@@ -{a + start_line - 1},{an} +{b + start_line - 1},{bn} @@\n")
            continue
    fixed.append(line)

with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write("".join(fixed))

print(f"已生成 {OUT}")
print("".join(fixed[:14]))

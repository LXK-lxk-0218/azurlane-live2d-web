"""用显式 OLD/NEW 文本重新生成精确的 SDK 补丁文件。"""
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

OLD = """    for (
      ;
      c < this._motionData.curveCount &&
      curves.at(c).type ==
        CubismMotionCurveTarget.CubismMotionCurveTarget_PartOpacity;
      ++c
    ) {
      // Find parameter index.
      parameterIndex = model.getParameterIndex(curves.at(c).id);

      // Skip curve evaluation if no value in sink.
      if (parameterIndex == -1) {
        continue;
      }

      // Evaluate curve and apply value.
      value = evaluateCurve(this._motionData, c, time, isCorrection, duration);

      model.setParameterValueByIndex(parameterIndex, value);
    }
"""

NEW = """    for (
      ;
      c < this._motionData.curveCount &&
      curves.at(c).type ==
        CubismMotionCurveTarget.CubismMotionCurveTarget_PartOpacity;
      ++c
    ) {
      // [Azure-Gravure 修复] 原版用 getParameterIndex 查「部件名」——部件 id 不在参数表里，
      // 永远返回 -1 被 continue 掉，PartOpacity 曲线从未生效，换装部件就全部同时可见。
      const partOpacityIndex: number = model.getPartIndex(curves.at(c).id);

      // Skip curve evaluation if no value in sink.
      if (partOpacityIndex == -1) {
        continue;
      }

      // Evaluate curve and apply value.
      value = evaluateCurve(this._motionData, c, time, isCorrection, duration);

      // 与参数一样按 fadeWeight 混合，动作切换时不会硬跳
      const sourceOpacity: number = model.getPartOpacityByIndex(partOpacityIndex);
      const mixedOpacity: number =
        sourceOpacity + (value - sourceOpacity) * fadeWeight;
      model.setPartOpacityByIndex(partOpacityIndex, mixedOpacity);
    }
"""

with io.open(TARGET, encoding="utf-8", newline="") as f:
    current = f.read()

anchor = current.find("      const partOpacityIndex: number = model.getPartIndex(curves.at(c).id);")
if anchor < 0:
    print("!! 当前文件里没有补丁后的代码")
    sys.exit(1)

# NEW 块首行（"    for ("）之前有 0 行；定位块内 anchor 所在行，再回溯到 for 行
anchor_line = current[:anchor].count("\n")
for_lines_before_anchor = NEW[: NEW.find("      const partOpacityIndex")].count("\n")
start_line = anchor_line - for_lines_before_anchor + 1  # 1-based

diff = list(
    difflib.unified_diff(
        OLD.splitlines(keepends=True),
        NEW.splitlines(keepends=True),
        fromfile=f"a/{TARGET_REL}",
        tofile=f"b/{TARGET_REL}",
        n=3,
    )
)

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

print(f"已生成 {OUT}（从第 {start_line} 行开始）")
print("".join(fixed))

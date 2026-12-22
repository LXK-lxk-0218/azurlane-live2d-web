"""修 SDK 的 PartOpacity 应用 bug：用 getParameterIndex 查部件 id 永远返回 -1 → 曲线被跳过。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Framework\src\motion\cubismmotion.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

if "partOpacityIndex" in text:
    print("已打过补丁")
    sys.exit(0)

old = """    for (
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
    }"""

new = """    for (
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
    }"""

if old not in text:
    print("!! 锚点缺失")
    sys.exit(1)

text = text.replace(old, new, 1)
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("已修复 PartOpacity 应用")

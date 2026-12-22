"""重新应用 SDK 的 PartOpacity 修复（幂等：已打过就跳过）。

用法：
    python web\\sdk-patches\\apply-partopacity.py
"""
import io
import os
import sys

TARGET = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "_sdk", "sdk", "CubismSdkForWeb-5-r.3",
    "Framework", "src", "motion", "cubismmotion.ts",
)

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
    }"""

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
    }"""


def main() -> int:
    if not os.path.isfile(TARGET):
        print(f"找不到 SDK 文件: {TARGET}")
        return 1
    with io.open(TARGET, encoding="utf-8", newline="") as f:
        text = f.read()

    if "partOpacityIndex" in text:
        print("已打过补丁，无需处理")
        return 0

    old = OLD.replace("\n", "\r\n")
    new = NEW.replace("\n", "\r\n")

    if old not in text:
        print("锚点不匹配（SDK 版本可能不同），请手动对照 sdk-patches/README.md")
        return 1

    text = text.replace(old, new, 1)
    with io.open(TARGET, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("已应用 PartOpacity 修复")
    return 0


if __name__ == "__main__":
    sys.exit(main())

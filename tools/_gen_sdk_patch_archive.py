"""生成 SDK 补丁归档：unified diff + 可重复执行的 applier + 说明。"""
import difflib
import io
import os
import textwrap

ROOT = r"D:\Live2D\web"
SDK = os.path.join(ROOT, "_sdk", "sdk", "CubismSdkForWeb-5-r.3")
TARGET_REL = "Framework/src/motion/cubismmotion.ts"
TARGET = os.path.join(SDK, *TARGET_REL.split("/"))
OUT_DIR = os.path.join(ROOT, "sdk-patches")
os.makedirs(OUT_DIR, exist_ok=True)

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

# 计算 diff
diff = list(
    difflib.unified_diff(
        OLD.splitlines(keepends=True),
        NEW.splitlines(keepends=True),
        fromfile=f"a/{TARGET_REL}",
        tofile=f"b/{TARGET_REL}",
        n=3,
    )
)
# difflib 的 hunk 头没有行号定位（@@ -1,24 +1,26 @@），补上真实起始行
with io.open(TARGET, encoding="utf-8", newline="") as f:
    current = f.read()
start_line = current[: current.find("const partOpacityIndex")].count("\n") + 1
hunk_start_old = start_line - 3
header = [f"@@ -{hunk_start_old},24 +{hunk_start_old},26 @@\n"]
body = [line for line in diff if not line.startswith("@@")]
patch_text = "".join(diff[:2] + header + body)

with io.open(os.path.join(OUT_DIR, "cubismmotion-partopacity.patch"), "w",
             encoding="utf-8", newline="\n") as f:
    f.write(patch_text)

APPLIER = '''"""重新应用 SDK 的 PartOpacity 修复（幂等：已打过就跳过）。

用法：
    python web\\\\sdk-patches\\\\apply-partopacity.py
"""
import io
import os
import sys

TARGET = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "_sdk", "sdk", "CubismSdkForWeb-5-r.3",
    "Framework", "src", "motion", "cubismmotion.ts",
)

OLD = """%(old)s"""

NEW = """%(new)s"""


def main() -> int:
    if not os.path.isfile(TARGET):
        print(f"找不到 SDK 文件: {TARGET}")
        return 1
    with io.open(TARGET, encoding="utf-8", newline="") as f:
        text = f.read()

    if "partOpacityIndex" in text:
        print("已打过补丁，无需处理")
        return 0

    old = OLD.replace("\\n", "\\r\\n")
    new = NEW.replace("\\n", "\\r\\n")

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
''' % {"old": OLD.replace("\\", "\\\\"), "new": NEW.replace("\\", "\\\\")}

with io.open(os.path.join(OUT_DIR, "apply-partopacity.py"), "w", encoding="utf-8") as f:
    f.write(APPLIER)

README = """# SDK 补丁

工程直接改了 Cubism SDK 的一处源码。SDK 若升级/重装，**必须重新应用**，否则「手臂重复」问题会回来。

## 补丁清单

### cubismmotion-partopacity.patch

- **文件**：`_sdk/sdk/CubismSdkForWeb-5-r.3/Framework/src/motion/cubismmotion.ts`
- **位置**：`ACubismMotion.doUpdateParameters()` 里处理 `PartOpacity` 曲线的那个循环
- **问题**：原版用 `model.getParameterIndex(curves.at(c).id)` 查「部件名」。部件 id 不在参数表里，
  永远返回 `-1`，于是整段曲线被 `continue` 跳过 —— **所有 PartOpacity 曲线从来没生效过**。
- **症状**：换装/差分靠部件透明度切换的模型，两套部件同时可见（例：`zhala_2` 两条手臂重叠）。
- **影响面**：全库 8371 个动作里有 1377 个带 PartOpacity 曲线。
- **修法**：改用 `getPartIndex` / `getPartOpacityByIndex` / `setPartOpacityByIndex`，并按 `fadeWeight` 混合。

## 如何重新应用

```powershell
python D:\\Live2D\\web\\sdk-patches\\apply-partopacity.py
```

脚本是幂等的：检测到 `partOpacityIndex` 就直接跳过。锚点不匹配时会拒绝执行并提示手动处理。

也可以手动 `git apply` 那份 `.patch`。改完必须重新构建：

```powershell
powershell -File D:\\Live2D\\web\\rebuild.ps1
```

## 验证是否生效

```powershell
Select-String -Path "D:\\Live2D\\web\\_sdk\\sdk\\CubismSdkForWeb-5-r.3\\Framework\\src\\motion\\cubismmotion.ts" -Pattern "partOpacityIndex"
```

或者跑一次 `D:\\Live2D\\tools\\smoke-test-web.ps1`，里面会检查这个锚点。
"""

with io.open(os.path.join(OUT_DIR, "README.md"), "w", encoding="utf-8") as f:
    f.write(README)

print("已生成：")
for name in sorted(os.listdir(OUT_DIR)):
    print("  ", name, f"{os.path.getsize(os.path.join(OUT_DIR, name))/1024:.1f} KB")

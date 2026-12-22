"""README 补充残影修复说明。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"

SECTION = """
### 动作切换残留部件（已修复）

**现象**：部分皮肤点了动作 A 再点动作 B，A 露出来的贴图（换装/特效部件）不消失，叠在 B 上面。

**原因**：碧蓝航线的 `motion3.json` 里有 **1377 / 8371 个动作带 `PartOpacity` 曲线**，
用来控制部件显隐（换装、特效、差分）。Cubism Web 框架的 `saveParameters / loadParameters`
只保存*参数*，**部件透明度会跨动作保留**，所以 A 把某个部件设成可见后，B 若没碰这个部件，
它就一直是可见的。

**修复**（`lappmodel.ts`）：

1. 贴图全部加载完成（`LoadStep.CompleteSetup`）时，快照一份所有部件的透明度 —— 这就是模型的默认外观；
2. 新增 `resetPartOpacities()`，按快照恢复；
3. 在 `startMotion()` 开头调用（所有动作入口都会经过这里，包括按钮、热区、长按、待机循环）。

这样每次起新动作前先把部件恢复成“刚加载完的样子”，再让新动作自己的 `PartOpacity` 曲线接管。
"""

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

if "动作切换残留部件" in text:
    print("已存在")
else:
    text = text.rstrip() + "\n" + SECTION
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("已追加")

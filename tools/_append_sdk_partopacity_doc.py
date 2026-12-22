"""README：记录 SDK PartOpacity 修复。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"
SECTION = """
### SDK 修复：PartOpacity 曲线未生效（手臂重复）

`zhala_2`（扎拉 · 泳池边的“偶遇”）打开后两条手臂同时显示。根因在 **Cubism Web SDK 5-r.3 的
`Framework/src/motion/cubismmotion.ts`**：

```ts
// 原版（错的）
parameterIndex = model.getParameterIndex(curves.at(c).id);   // 用「部件 id」去参数表里查
if (parameterIndex == -1) continue;                          // 永远 -1 → 整段跳过
model.setParameterValueByIndex(parameterIndex, value);
```

PartOpacity 曲线的 `Id` 是**部件名**（如 `PartArmLMove` / `PartArmLDefault`），不在参数表里，
`getParameterIndex` 永远返回 -1 —— 于是所有 `Target: PartOpacity` 的曲线从未被应用。
`zhala_2` 用它们切换手臂的两套部件（默认手臂 / 动作手臂），两条都不隐藏 → 同时可见。

`zhala_2` 共 181 个参数、0 个匿名参数，动作里却各有 19 条 PartOpacity 曲线；
全库 8371 个动作里有 1377 个带 PartOpacity 曲线，都受这个 bug 影响。

修复：用 `getPartIndex` 查部件，`getPartOpacityByIndex` / `setPartOpacityByIndex` 读写，
并按 `fadeWeight` 混合。

> 排查过程中我前面几轮对「残影」的复位都绕在这上面了：复位到基线/默认值只会让 arm 骨架参数
> 被拉回去，越修越糟。现在的复位只碰匿名参数 `ParamNNN`（服饰/差分开关）。
"""
with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
if "SDK 修复：PartOpacity 曲线未生效" in text:
    print("已存在")
else:
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text.rstrip() + "\n" + SECTION)
    print("已追加")

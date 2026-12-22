"""README：补充第二轮残影修复（变体参数复位）。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"

SECTION = """
### 残影修复·第二轮：变体参数复位

第一轮只复位了「部件透明度」，但实测 `ougen_8`（欧根亲王 Final Lap）仍有残留，进一步排查发现：

```
该皮肤有 idle2…idle13、touch_idle1…26 等 50 多个动作组
idle2.motion3.json：318 条曲线，其中 210 条是匿名参数（Param23 / Param158 / Param284…）
idle8.motion3.json：177 条曲线，只有 108 条与 idle2 重叠
两个动作都没有 PartOpacity 曲线
```

也就是说，这类皮肤的「换装/差分」是靠**匿名参数**驱动部件位移，而这些参数同样跨动作保留
（框架每帧 `loadParameters()` 恢复上一帧保存的值），于是 idle2 摆好的衣服在 idle8 里不会收回去。

修复（`lappmodel.ts`）：

1. `startMotion()` 里挂一个 `_pendingParameterReset` 标记；
2. 在 `update()` 的 `loadParameters()` **之后**、motion 更新之前执行 `resetVariantParameters()`；
3. 复位范围：除视线（ParamAngle*）、身体朝向、眼球、呼吸、眨眼、口型、表情相关的参数外，
   其余参数一律回默认值 —— 保留下来的这些每帧都会被重算，不会抽动。

> 顺序很关键：如果在 `startMotion()` 里直接改参数，下一帧 `loadParameters()` 会把它覆盖掉。
"""

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

if "残影修复·第二轮" in text:
    print("已存在")
else:
    text = text.rstrip() + "\n" + SECTION
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("已追加")

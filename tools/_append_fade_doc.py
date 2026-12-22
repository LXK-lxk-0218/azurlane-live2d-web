"""README：动作交叉淡化 + 首次点击不播放的 bug 修复。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"
SECTION = """
### 动作交叉淡化（借鉴 Unity 版）

碧蓝航线的动作素材**全部是硬切**（实测 8371 个 motion3.json 的 `FadeInTime`/`FadeOutTime` 都是 0）。
Unity 版（Azure-Gravure）在加载时把所有动作强制改成 1 秒淡入淡出，所以过渡顺滑；网页版原先是硬跳。

现在网页版默认 **0.4 秒**交叉淡化，抽屉里有「动作淡化」开关（选择记在 `localStorage['azuregravure.motionFade']`）：

```ts
motion.setFadeInTime(0.4);
motion.setFadeOutTime(0.4);
```

设置点在 `LAppModel.startMotion()` 的 `startLoadedMotion()` 内部；切换皮肤后会用当前设置重新应用。

### 顺带修复：首次点击动作不播放

排查时发现原版 `startMotion()` 的异步分支只把动作加载进缓存，**真正启动的 `startMotionPriority()`
是同步调用的**，此时 `motion` 仍是 null —— 于是某个动作**第一次点击没反应、第二次才播**。
现在加载完成的回调里直接启动（`startLoadedMotion(motion, true)`），同步分支复用同一函数。
"""
with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
if "### 动作交叉淡化（借鉴 Unity 版）" in text:
    print("已存在")
else:
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text.rstrip() + "\n" + SECTION)
    print("已追加")

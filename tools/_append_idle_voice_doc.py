"""README：待机语音触发条件。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"
SECTION = """
### 待机语音的触发条件

只有同时满足以下条件才会说待机台词（`skins.ts`）：

| 条件 | 说明 |
|---|---|
| 距最后一次操作 ≥ **45 秒** | 鼠标点击、滚轮、按键、切皮肤、点动作、触摸都会重置计时 |
| 没有语音在播 | `audio.paused` 才继续 |
| 没有动作占用 | 点动作按钮占用 15 s（动作结束回调会提前释放）；触摸/长按触发占用 12 s |

不满足条件时**推迟 5 秒再看**，不会硬等满 22–40 秒；
满足条件则按 22–40 秒的随机间隔循环。抽屉里的「待机台词」勾选框仍可整体关闭。

> 之前是固定 22–40 秒无条件说话，容易在动作播放中途突然插一句，现在按“长时间无操作”才触发。
"""
with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
if "待机语音的触发条件" in text:
    print("已存在")
else:
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text.rstrip() + "\n" + SECTION)
    print("已追加")

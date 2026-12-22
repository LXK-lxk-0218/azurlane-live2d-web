"""README：说明 UI 区域与模型操作的隔离。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"
SECTION = """
### 抽屉 / 列表操作与模型的隔离

**需求**：点列表里的空白处、抽屉背景这些非按钮区域，不能连带操作模型（不能触发触摸反应、不能拖拽模型、不能改视线）。

实现（三处）：

1. `lappdelegate.ts` 的 4 个 document 级指针监听（down / move / up / cancel）开头加：

   ```ts
   if (!(e.target instanceof HTMLCanvasElement)) return;
   ```

   原版是绑在 `document` 上的，点抽屉时坐标虽然不在模型上，仍会走 `onPointBegan/Moved/Ended`
   触发命中判定和视图平移，甚至拖出画面。

2. `skins.ts` 的视线跟随同样加画布判断，指针在 UI 上时不再让角色转视线；
   滚轮缩放本来就有这个判断。

3. 手势收尾用 `downAt` 判断而不是 `event.target`：
   在画布上按下、拖到抽屉里松手，也能正常结束长按/滑动/部位形变，不会卡住状态。
"""
with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
if "抽屉 / 列表操作与模型的隔离" in text:
    print("已存在")
else:
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text.rstrip() + "\n" + SECTION)
    print("已追加")

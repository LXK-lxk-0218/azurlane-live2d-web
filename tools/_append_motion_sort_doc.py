"""README：动作按钮排序说明。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"
SECTION = """
### 动作按钮排序

按钮顺序不再依赖 model3.json 里键的先后，改用固定优先级（`skins.ts` 的 `MOTION_GROUP_ORDER`）：

```
login → idle → home → main_1..3 → touch_head → touch_body → touch_special
→ touch_idle* → touch_drag* → mission → mission_complete → mail → complete → wedding → effect
```

同名的数字后缀按数值升序（`idle2` 在 `idle10` 前面），未列入的组排在最后并按字母序。

实测（`ougen_8`，55 组）：`login, idle, idle2, idle3 … idle13, home, main_1 …`
（`zhala_2` 15 组）：`login, idle, home, main_1, main_2, main_3, touch_head, touch_body, touch_special, mission, …`
"""
with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
if "### 动作按钮排序" in text:
    print("已存在")
else:
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text.rstrip() + "\n" + SECTION)
    print("已追加")

"""在 web/README.md 末尾追加中文名开关说明。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"

SECTION = """
### 中文 / 原文名称

抽屉底部有「中文名」开关（默认开，选择记在 `localStorage['azuregravure.zhNames']`）：

- 开：列表与标题显示 `俾斯麦 · 铁血的辉光`
- 关：显示原文 `Bismarck · Beacon of the Iron Blood`

中文名由 `tools/build_zh_names.py` 写进 `skins.manifest.json` 的 `shipZh` / `skinZh`：

- 角色名来自语音索引 `characters.name_zh`（`name_en` 对齐）；
- 皮肤名来自 CN `ship_skin_template` 的 `name`；
- `{namecode:435}` 这类占位符会替换成中文船名，基础皮肤（原文 Default）显示「默认」。

覆盖率：角色名 271/271，皮肤名 249/271（个别新皮肤在 CN 表里还没有名字，回落原文）。
"""

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

if "中文 / 原文名称" in text:
    print("已存在")
else:
    text = text.rstrip() + "\n" + SECTION
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("已追加")

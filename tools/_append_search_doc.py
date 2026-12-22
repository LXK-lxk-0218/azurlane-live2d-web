"""README：搜索规则。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"
SECTION = """
### 搜索规则

匹配范围（全部小写后做子串匹配）：资源名、`skinId`、角色英文名、**角色中文名**、
皮肤英文名、**皮肤中文名**。

- **单字**也能搜：「欧」5 条、「企」5 条、「大」9 条、「绫」2 条；
- 多个关键词用空格分隔，要求**全部命中**（AND）：「ougen 8」→ 1 条；
- 之前只匹配 `asset / ship / skin`（全是英文），中文搜索结果恒为 0，已修复。

> 实测：「欧根」4 条、「企业」4 条、「泳池」2 条（扎拉 / 海因里希亲王）、
> 「微醺」4 条、「毒苹果」2 条、「405」8 条（skin_id 前缀）。
"""
with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
if "### 搜索规则" in text:
    print("已存在")
else:
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text.rstrip() + "\n" + SECTION)
    print("已追加")

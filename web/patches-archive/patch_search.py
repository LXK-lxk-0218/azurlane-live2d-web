"""搜索：把中文名、skinId 纳入匹配，并支持多关键词（空格分隔，全部命中）。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

ok = True

# 1) SkinEntry 增加 skinId
if "  skinId?: string;" not in text:
    text = text.replace(
        "  shipZh?: string;\r\n  skinZh?: string;",
        "  shipZh?: string;\r\n  skinZh?: string;\r\n  skinId?: string;",
        1,
    )
    print("SkinEntry: 已加 skinId")
else:
    print("SkinEntry: 已存在")

# 2) 搜索用 haystack + 多关键词
old = (
    "function renderList(query: string): void {\r\n"
    "  if (!listEl) return;\r\n"
    "  const q = query.trim().toLowerCase();\r\n"
    "  listEl.innerHTML = '';\r\n"
    "  entries.forEach((entry, index) => {\r\n"
    "    const haystack = `${entry.asset} ${entry.ship} ${entry.skin}`.toLowerCase();\r\n"
    "    if (q && haystack.indexOf(q) < 0) return;\r\n"
)

new = """function searchHaystack(entry: SkinEntry): string {
  // 资源名、skin_id、中英文角色名与皮肤名都参与匹配
  return [
    entry.asset,
    entry.skinId ?? '',
    entry.ship ?? '',
    entry.shipZh ?? '',
    entry.skin ?? '',
    entry.skinZh ?? '',
  ]
    .join(' ')
    .toLowerCase();
}

function renderList(query: string): void {
  if (!listEl) return;
  // 空格分隔的多个关键词要求全部命中（AND）；单字也能匹配
  const terms = query
    .trim()
    .toLowerCase()
    .split(/[\\s\\u3000]+/)
    .filter((term) => term.length > 0);
  listEl.innerHTML = '';
  entries.forEach((entry, index) => {
    const haystack = searchHaystack(entry);
    if (terms.length > 0 && !terms.every((term) => haystack.indexOf(term) >= 0)) return;
"""

if new.split("\n")[0] in text:
    print("renderList: 已存在")
elif old in text:
    text = text.replace(old, new, 1)
    print("renderList: 完成")
else:
    print("renderList: !! 锚点缺失")
    ok = False

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

sys.exit(0 if ok else 1)

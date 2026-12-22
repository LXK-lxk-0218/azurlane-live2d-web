"""用真实 model3.json 验证动作排序结果。"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

ORDER = [
    "login", "idle", "home", "main", "touch_head", "touch_body", "touch_special",
    "touch_idle", "touch_drag", "mission", "mission_complete", "mail",
    "complete", "wedding", "effect",
]

ROOT = r"D:\Live2D\AzurLaneLive2D\Live2D"


def rank(group):
    m = re.match(r"^(.*?)(\d+)$", group)
    base = m.group(1) if m else group
    suffix = int(m.group(2)) if m else 0
    if base in ORDER:
        r = ORDER.index(base)
    else:
        r = next((i for i, item in enumerate(ORDER) if base.startswith(item)), len(ORDER))
    return (r, suffix, group)


for skin in ("ougen_8", "zhala_2", "bisimai_2", "lingbo"):
    path = os.path.join(ROOT, skin, f"{skin}.model3.json")
    if not os.path.isfile(path):
        continue
    j = json.load(open(path, encoding="utf-8"))
    groups = list((j.get("FileReferences") or {}).get("Motions", {}).keys())
    ordered = sorted(groups, key=rank)
    print(f"== {skin}  {len(groups)} 组")
    print("   原始:", ", ".join(groups[:12]), "..." if len(groups) > 12 else "")
    print("   排序:", ", ".join(ordered[:14]), "..." if len(ordered) > 14 else "")
    print()

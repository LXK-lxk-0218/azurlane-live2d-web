"""生成「缺失模型清单」（游戏 L2D 皮肤 vs 本地）。"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = r"D:\Live2D\voice-tools"
MODELS = r"D:\Live2D\AzurLaneLive2D\Live2D"
OUT = r"D:\Live2D\缺失模型清单.md"

SERVERS = (
    ("CN", "ship_skin_template_cn.json"),
    ("EN", "ship_skin_template.json"),
    ("JP", "ship_skin_template_jp.json"),
    ("KR", "ship_skin_template_kr.json"),
    ("TW", "ship_skin_template_tw.json"),
)

local = {n.lower(): n for n in os.listdir(MODELS) if os.path.isdir(os.path.join(MODELS, n))}

union = {}
for server, filename in SERVERS:
    path = os.path.join(HERE, filename)
    if not os.path.isfile(path):
        continue
    tpl = json.load(open(path, encoding="utf-8"))
    for skin_id, entry in tpl.items():
        if not entry.get("l2d_animations"):
            continue
        asset = (entry.get("painting") or entry.get("prefab") or "").strip()
        if not asset:
            continue
        item = union.setdefault(
            asset.lower(),
            {"asset": asset, "id": skin_id, "name": entry.get("name", ""), "servers": set()},
        )
        item["servers"].add(server)

missing = [v for k, v in union.items() if k not in local]
extra = [local[k] for k in local if k not in union]

print(f"五服并集 L2D 皮肤: {len(union)}")
print(f"本地已覆盖: {len(union) - len(missing)}")
print(f"缺失: {len(missing)}")
for v in sorted(missing, key=lambda x: x["id"]):
    print(f"  {v['asset']:20} {v['id']:8} {v['name']}  [{'/'.join(sorted(v['servers']))}]")

lines = [
    "# 缺失模型清单",
    "",
    "对照口径：官方 `ship_skin_template` 五服（CN/EN/JP/KR/TW）中 `l2d_animations` 非空的皮肤，",
    "取其 `painting`（资源名）与本地 `AzurLaneLive2D\\Live2D\\` 目录比对。",
    "",
    f"- 五服并集 L2D 皮肤：**{len(union)}** 套",
    f"- 本地已覆盖：**{len(union) - len(missing)}** 套",
    f"- **缺失：{len(missing)} 套**",
    "",
    "## 缺失明细",
    "",
    "| 资源名 | skin_id | 皮肤名 | 出现的服 |",
    "|---|---|---|---|",
]
for v in sorted(missing, key=lambda x: x["id"]):
    lines.append(f"| `{v['asset']}` | {v['id']} | {v['name']} | {'/'.join(sorted(v['servers']))} |")

lines += [
    "",
    "## 本地有、但数据未标记为 Live2D",
    "",
    f"共 {len(extra)} 个目录（其中 {len([a for a in extra if a.endswith('_hx')])} 个是和谐版 `_hx`）。",
    "多为比当前 CN 数据更晚上线的新皮肤，或和谐版单独命名的资源。",
    "",
    "```",
]
for name in sorted(extra):
    lines.append("  " + name)
lines += ["```", ""]

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"\n清单已写: {OUT}")

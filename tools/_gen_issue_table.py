"""生成给作者提 issue 用的缺失清单（英文）。"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = r"D:\Live2D\voice-tools"
MODELS = r"D:\Live2D\AzurLaneLive2D\Live2D"

SERVERS = (
    ("CN", "ship_skin_template_cn.json"),
    ("EN", "ship_skin_template.json"),
    ("JP", "ship_skin_template_jp.json"),
    ("KR", "ship_skin_template_kr.json"),
    ("TW", "ship_skin_template_tw.json"),
)

local = {n.lower() for n in os.listdir(MODELS) if os.path.isdir(os.path.join(MODELS, n))}

templates = {}
for server, filename in SERVERS:
    path = os.path.join(HERE, filename)
    if os.path.isfile(path):
        templates[server] = json.load(open(path, encoding="utf-8"))

union = {}
for server, tpl in templates.items():
    for skin_id, entry in tpl.items():
        if not entry.get("l2d_animations"):
            continue
        asset = (entry.get("painting") or entry.get("prefab") or "").strip()
        if not asset:
            continue
        item = union.setdefault(asset.lower(), {"asset": asset, "id": skin_id, "servers": set()})
        item["servers"].add(server)

missing = [v for k, v in union.items() if k not in local]
missing.sort(key=lambda x: (len(x["servers"]) != 5, int(x["id"])))

en_names, cn_names = {}, {}
for sid, e in templates.get("EN", {}).items():
    if e.get("name"):
        en_names[sid] = e["name"].strip()
for sid, e in templates.get("CN", {}).items():
    if e.get("name"):
        cn_names[sid] = e["name"].strip()

lines = ["| Asset (folder name) | skin_id | English name | CN name | Servers with L2D |", "|---|---|---|---|---|"]
for v in missing:
    lines.append(
        "| `{asset}` | {id} | {en} | {cn} | {servers} |".format(
            asset=v["asset"],
            id=v["id"],
            en=en_names.get(v["id"], "—"),
            cn=cn_names.get(v["id"], "—"),
            servers="/".join(sorted(v["servers"])),
        )
    )

text = "\n".join(lines)
print(text)

out = r"D:\Live2D\缺失模型-issue清单.md"
with io.open(out, "w", encoding="utf-8") as f:
    f.write(text + "\n")
print(f"\n已写: {out}")

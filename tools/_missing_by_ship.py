"""列出缺失 L2D 皮肤对应的舰娘（中文名）。"""
import json
import os
import sqlite3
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

local = {n.lower(): n for n in os.listdir(MODELS) if os.path.isdir(os.path.join(MODELS, n))}
con = sqlite3.connect(os.path.join(HERE, "index.sqlite3"))
group2name = {
    str(cid): (zh or "", en or "")
    for cid, zh, en in con.execute("select character_id, name_zh, name_en from characters")
}

cn_tpl = json.load(open(os.path.join(HERE, "ship_skin_template_cn.json"), encoding="utf-8"))
en_tpl = json.load(open(os.path.join(HERE, "ship_skin_template.json"), encoding="utf-8"))
name_by_id = {}
for tpl in (cn_tpl, en_tpl):
    for sid, e in tpl.items():
        nm = (e.get("name") or "").strip()
        if nm and sid not in name_by_id:
            name_by_id[sid] = nm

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
        item = union.setdefault(asset.lower(), {
            "asset": asset, "id": skin_id,
            "name": entry.get("name", ""),
            "group": str(entry.get("ship_group", "")),
            "servers": set(),
        })
        item["servers"].add(server)

missing = [v for k, v in union.items() if k not in local]

rows = []
for v in missing:
    zh, en = group2name.get(v["group"], ("", ""))
    skin = (name_by_id.get(v["id"]) or v["name"] or "").strip()
    rows.append({
        "ship": zh or en or f"group {v['group']}",
        "en": en,
        "skin": skin,
        "id": v["id"],
        "asset": v["asset"],
        "servers": "/".join(sorted(v["servers"])),
    })

rows.sort(key=lambda r: (r["ship"], r["id"]))

print(f"缺失 {len(rows)} 套皮肤，涉及 {len({r['id'][:5] or r['ship'] for r in rows})} 个角色\n")
current = None
for r in rows:
    if r["ship"] != current:
        current = r["ship"]
        print(f"{r['ship']}" + (f" ({r['en']})" if r["en"] and r["en"] != r["ship"] else ""))
    print(f"   - {r['skin']:32} id={r['id']:8} asset={r['asset']:20} [{r['servers']}]")

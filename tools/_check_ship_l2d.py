"""检查某个舰娘（奥古斯特）的 Live2D 皮肤覆盖情况。"""
import json
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = r"D:\Live2D\voice-tools"
MODELS = r"D:\Live2D\AzurLaneLive2D\Live2D"

local = {n.lower(): n for n in os.listdir(MODELS) if os.path.isdir(os.path.join(MODELS, n))}
con = sqlite3.connect(os.path.join(HERE, "index.sqlite3"))
g2 = {str(c): (z or "", e or "") for c, z, e in con.execute(
    "select character_id, name_zh, name_en from characters")}

KEY = sys.argv[1] if len(sys.argv) > 1 else "aogusite"

for label, filename in (("CN", "ship_skin_template_cn.json"), ("EN", "ship_skin_template.json")):
    path = os.path.join(HERE, filename)
    if not os.path.isfile(path):
        continue
    tpl = json.load(open(path, encoding="utf-8"))
    print(f"== {label} 模板中 painting/prefab 含 {KEY} 的皮肤 ==")
    found = False
    for sid, e in sorted(tpl.items()):
        asset = (e.get("painting") or e.get("prefab") or "").strip()
        if KEY.lower() not in asset.lower():
            continue
        found = True
        g = str(e.get("ship_group", ""))
        zh, en = g2.get(g, ("", ""))
        status = "本地有" if asset.lower() in local else "本地无"
        l2d = "L2D" if e.get("l2d_animations") else "非L2D"
        print(f"  {status}  {l2d:5}  id={sid:8}  {asset:20}  {e.get('name'):24}  {zh} ({en})")
    if not found:
        print("  （没有匹配）")
    print()

print("== 本地目录中含该关键字的模型 ==")
hits = [v for k, v in local.items() if KEY in k]
print(" ", hits if hits else "（无）")

"""对比：游戏数据里所有 Live2D 皮肤 vs 本地已下载的模型。"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = r"D:\Live2D\voice-tools"
MODELS = r"D:\Live2D\AzurLaneLive2D\Live2D"

SERVERS = {
    "CN": "ship_skin_template_cn.json",
    "EN": "ship_skin_template.json",
    "JP": "ship_skin_template_jp.json",
    "KR": "ship_skin_template_kr.json",
    "TW": "ship_skin_template_tw.json",
}

local = {name.lower(): name for name in os.listdir(MODELS) if os.path.isdir(os.path.join(MODELS, name))}
print(f"本地模型目录: {len(local)} 套\n")

all_l2d = {}
for server, filename in SERVERS.items():
    path = os.path.join(HERE, filename)
    if not os.path.isfile(path):
        print(f"{server}: 模板缺失（{filename}）")
        continue
    tpl = json.load(open(path, encoding="utf-8"))
    l2d = {}
    for skin_id, e in tpl.items():
        anim = e.get("l2d_animations")
        if not anim:
            continue
        if isinstance(anim, str) and not anim.strip():
            continue
        asset = (e.get("painting") or e.get("prefab") or "").strip()
        if asset:
            l2d[asset.lower()] = (skin_id, e.get("name", ""), asset)
    print(f"{server}: 模板 {len(tpl)} 条，其中带 l2d_animations 的 {len(l2d)} 套")
    for key, val in l2d.items():
        all_l2d.setdefault(key, {"servers": set(), "info": val})
        all_l2d[key]["servers"].add(server)

print(f"\n五服并集 L2D 皮肤: {len(all_l2d)} 套")

missing = {k: v for k, v in all_l2d.items() if k not in local}
extra = {k: v for k, v in local.items() if k not in all_l2d}

print(f"本地缺: {len(missing)} 套")
for key, val in sorted(missing.items())[:25]:
    skin_id, name, asset = val["info"]
    print(f"  {asset:22} id={skin_id:8} {name}  ({'/'.join(sorted(val['servers']))})")

print(f"\n本地多（数据里没有对应 L2D 标记）: {len(extra)} 套")
for key in sorted(extra)[:20]:
    print("  ", extra[key])

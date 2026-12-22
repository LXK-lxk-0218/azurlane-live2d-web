"""修正版皮肤对照表：id 以官方模板优先，名称尽量取作者表的英文名。

关键点：
- **id** 用「模板完全同名 → 作者表完全同名 → 别名链」的顺序，避免误配；
- **角色/皮肤英文名** 仍从作者表取（模板里是各服译名，混着 EN/JP），作者表没有才用模板名；
- 和谐版标记来自作者表。
"""
import csv
import json
import os
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKIN_DIR = os.path.join(ROOT, "AzurLaneLive2D", "Live2D")
OUT = os.path.join(ROOT, "AzurLaneLive2D-皮肤对照.csv")
SHEET = os.path.join(HERE, "skinsheet.csv")

TEMPLATES = (
    "ship_skin_template.json",
    "ship_skin_template_cn.json",
    "ship_skin_template_jp.json",
    "ship_skin_template_kr.json",
    "ship_skin_template_tw.json",
)


def load_sheet():
    out = {}
    if not os.path.exists(SHEET):
        return out
    last_id, last_ship, last_skin = "", "", ""
    with open(SHEET, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            asset = (row.get("Asset Name") or "").strip()
            if not asset:
                continue
            sid = (row.get("ID") or "").strip()
            ship = (row.get("Ship") or "").strip() or last_ship
            skin = (row.get("Skin") or "").strip() or last_skin
            if sid:
                last_id = sid
            else:
                sid = last_id
            last_ship, last_skin = ship, skin
            censored = (row.get("Censored") or "").strip().upper() == "TRUE"
            out[asset] = {"id": sid, "ship": ship, "skin": skin, "censored": censored}
    return out


def load_templates():
    by_asset = {}
    for name in TEMPLATES:
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            tpl = json.load(f)
        for skin_id, e in tpl.items():
            for field in ("painting", "prefab"):
                v = e.get(field)
                if v and v not in by_asset:
                    by_asset[v] = {"id": skin_id, "name": e.get("name", "")}
    return by_asset


def aliases(folder):
    seeds = [folder]
    if folder.endswith("_hx"):
        seeds.append(folder[:-3])
    if "_cv" in folder:
        seeds.append(folder.replace("_cv", ""))
    seen = set()
    for seed in seeds:
        for cand in (seed, seed.upper(), seed.lower(), seed.capitalize()):
            if cand not in seen:
                seen.add(cand)
                yield cand


def main() -> int:
    sheet = load_sheet()
    templates = load_templates()
    folders = sorted(d for d in os.listdir(SKIN_DIR) if os.path.isdir(os.path.join(SKIN_DIR, d)))

    rows, missing = [], []
    for folder in folders:
        id_hit, id_source = None, ""
        if folder in templates:
            id_hit, id_source = templates[folder]["id"], "template"
        elif folder in sheet and sheet[folder]["id"]:
            id_hit, id_source = sheet[folder]["id"], "sheet"
        else:
            for cand in aliases(folder):
                if cand == folder:
                    continue
                if cand in templates:
                    id_hit, id_source = templates[cand]["id"], "template"
                    break
                if cand in sheet and sheet[cand]["id"]:
                    id_hit, id_source = sheet[cand]["id"], "sheet"
                    break
        if not id_hit:
            missing.append(folder)
            continue

        meta = sheet.get(folder, {})
        tpl_meta = templates.get(folder, {})
        rows.append(
            {
                "皮肤目录": folder,
                "skin_id": id_hit,
                "角色": meta.get("ship", ""),
                # 皮肤英文名优先用 EN 模板（作者表存在笔误，例如 ougen_8 被写成 Final Lap）
                "皮肤名": (tpl_meta.get("name") if folder in templates else "")
                or meta.get("skin", "")
                or tpl_meta.get("name", ""),
                "和谐版": "TRUE" if meta.get("censored") else "FALSE",
                "来源": id_source,
            }
        )

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    ids = Counter(r["skin_id"] for r in rows)
    bad = {}
    for sid, n in ids.items():
        if n <= 1:
            continue
        assets = [r["皮肤目录"] for r in rows if r["skin_id"] == sid]
        bases = {a.replace("_hx", "").lower() for a in assets}
        if len(bases) > 1:
            bad[sid] = assets

    print(f"folders: {len(folders)}  mapped: {len(rows)}  missing: {len(missing)}")
    if missing:
        print("missing:", missing)
    print("来源统计:", dict(Counter(r["来源"] for r in rows)))
    print(f"可疑重复（非 _hx）: {len(bad)}")
    for sid, assets in list(bad.items())[:10]:
        print("  ", sid, assets)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""重建中文名：角色名走「船组 id → characters」，皮肤名走语音索引的 skins.name_zh。

旧逻辑用英文名匹配角色，遇到 Amagi / Amagi(CV)、York / Yorck、Crescent / Niizuki
这类同名船会张冠李戴；皮肤名只用 CN 模板，缺 22 套新皮肤。
"""
import json
import os
import re
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D"
MANIFEST = os.path.join(ROOT, "skins.manifest.json")
TPL_CN = os.path.join(ROOT, "voice-tools", "ship_skin_template_cn.json")
DB = os.path.join(ROOT, "voice-tools", "index.sqlite3")


def clean_zh(text: str, ship_zh: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\{namecode:\d+\}", ship_zh or "", text)
    text = re.sub(r"\{[^}]*\}", "", text)
    return text.strip()


def main() -> int:
    tpl = json.load(open(TPL_CN, encoding="utf-8"))
    con = sqlite3.connect(DB)

    chars = {cid: (zh, en) for cid, zh, en in
             con.execute("select character_id, name_zh, name_en from characters")}
    en2zh = {en.strip().lower(): zh.strip() for cid, (zh, en) in chars.items() if en and zh}
    skins = {sid: (zh, is_base) for sid, zh, is_base in
             con.execute("select skin_id, name_zh, is_base from skins")}

    man = json.load(open(MANIFEST, encoding="utf-8"))
    changed_ship = changed_skin = ship_from_group = 0

    for entry in man["skins"]:
        sid = str(entry.get("skinId") or "")
        old_ship = entry.get("shipZh", "")
        old_skin = entry.get("skinZh", "")

        # ---- 角色中文名：优先 CN 模板的 ship_group ----
        group = str((tpl.get(sid) or {}).get("ship_group") or "")
        ship_zh = ""
        if group and group in chars:
            ship_zh = (chars[group][0] or "").strip()
            if ship_zh:
                ship_from_group += 1
        if not ship_zh:
            ship_zh = en2zh.get((entry.get("ship") or "").strip().lower(), "")

        # ---- 皮肤中文名：优先语音索引 ----
        skin_zh = ""
        is_base = False
        if sid in skins:
            skin_zh, is_base = skins[sid]
            skin_zh = (skin_zh or "").strip()
        if not skin_zh:
            skin_zh = clean_zh((tpl.get(sid) or {}).get("name", ""), ship_zh)

        if skin_zh and (is_base or skin_zh == ship_zh):
            skin_zh = "默认"

        if ship_zh:
            entry["shipZh"] = ship_zh
        if skin_zh:
            entry["skinZh"] = skin_zh
        else:
            entry.pop("skinZh", None)

        if ship_zh != old_ship:
            changed_ship += 1
        if skin_zh != old_skin:
            changed_skin += 1

    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, separators=(",", ":"))

    total = len(man["skins"])
    missing_skin = sum(1 for e in man["skins"] if not e.get("skinZh"))
    print(f"皮肤 {total} 套")
    print(f"  角色名来自船组: {ship_from_group}   变更 {changed_ship}")
    print(f"  皮肤名变更: {changed_skin}   仍缺皮肤名: {missing_skin}")
    for key in ("bisimai_2", "lingbo", "tiancheng_cv_2", "tiancheng_3", "antu_2", "ougen_5"):
        e = next((s for s in man["skins"] if s["asset"] == key), None)
        if e:
            print(f"  {key:14} {e.get('shipZh')} · {e.get('skinZh')}  （原文 {e.get('ship')} · {e.get('skin')}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Build a speech-bubble dataset from the local voice index.

Reads D:\\Live2D\\voice-tools\\index.sqlite3 (voice_lines + voice_texts) and the
skin map, then writes D:\\Live2D\\voice-texts.json:

    { "<asset>": { "<voice file stem>": { "ja": "...", "zh": "..." } } }
"""
import csv
import json
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D"
DB = os.path.join(ROOT, "voice-tools", "index.sqlite3")
CSV_PATH = os.path.join(ROOT, "AzurLaneLive2D-皮肤对照.csv")
VOICE_DIR = os.path.join(ROOT, "VoicesByAction")
OUT = os.path.join(ROOT, "voice-texts.json")

# 我们的文件名（动作名）-> 游戏里的 voice_key
FILE_TO_KEY = {
    "touch_body": "touch",
    "touch_head": "headtouch",
    "touch_special": "touch2",
    "main_1": "main1",
    "main_2": "main2",
    "main_3": "main3",
    "wedding": "propose",
}


def main() -> int:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row

    rows = con.execute(
        """
        select vl.skin_id, vl.voice_key, vt.locale, vt.text_display, vt.text_raw
        from voice_lines vl
        join voice_texts vt on vt.voice_id = vl.voice_id
        where vt.match_status = 'matched' and vt.variant_key = 1
        """
    ).fetchall()

    by_skin = {}
    for r in rows:
        text = r["text_display"] or r["text_raw"]
        if not text:
            continue
        lang = "zh" if r["locale"].startswith("zh") else "ja"
        by_skin.setdefault(r["skin_id"], {}).setdefault(r["voice_key"], {})[lang] = text

    with open(CSV_PATH, encoding="utf-8-sig") as f:
        skins = list(csv.DictReader(f))

    out = {}
    covered = 0
    for row in skins:
        asset, sid = row["皮肤目录"], row["skin_id"]
        files = []
        d = os.path.join(VOICE_DIR, asset)
        if os.path.isdir(d):
            files = [os.path.splitext(n)[0] for n in os.listdir(d)
                     if os.path.splitext(n)[1].lower() in (".ogg", ".wav", ".mp3")]
        texts = {}
        for stem in files:
            key = FILE_TO_KEY.get(stem, stem)
            texts_for_key = by_skin.get(sid, {}).get(key)
            if texts_for_key:
                texts[stem] = texts_for_key
        if texts:
            covered += 1
            out[asset] = texts

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

    total_lines = sum(len(v) for v in out.values())
    print(f"皮肤: {len(skins)}  有台词的: {covered}  台词条目: {total_lines}")
    print(f"输出: {OUT}  ({os.path.getsize(OUT)/1024:.0f} KB)")

    sample = out.get("bisimai_2", {})
    for k in list(sample)[:3]:
        print(f"  {k}: zh={sample[k].get('zh','')[:40]}…")
    return 0


if __name__ == "__main__":
    sys.exit(main())

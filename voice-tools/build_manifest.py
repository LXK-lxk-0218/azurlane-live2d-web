"""Build the skin-switching manifest for Azure-Gravure.

Reads ..\\AzurLaneLive2D-皮肤对照.csv, checks what actually exists on disk and
writes:
  ..\\skins.manifest.json      machine-readable list (one entry per L2D skin)
  ..\\皮肤切换清单.md           human-readable table

Usage: python build_manifest.py
"""
import csv
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV_PATH = os.path.join(ROOT, "AzurLaneLive2D-皮肤对照.csv")
MODEL_ROOT = os.path.join(ROOT, "AzurLaneLive2D", "Live2D")
VOICE_ROOT = os.path.join(ROOT, "Voices")
VOICE_ACTION_ROOT = os.path.join(ROOT, "VoicesByAction")
OUT_JSON = os.path.join(ROOT, "skins.manifest.json")
OUT_MD = os.path.join(ROOT, "皮肤切换清单.md")

# motions present in the Azur Lane model3.json files
MOTIONS = [
    "idle", "login", "effect", "touch_body", "touch_head", "touch_special",
    "main_1", "main_2", "main_3", "home", "mail", "mission",
    "mission_complete", "complete", "wedding",
]


def main():
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    entries, missing = [], []
    for r in rows:
        asset = r["皮肤目录"]
        model = os.path.join(MODEL_ROOT, asset, f"{asset}.model3.json")
        voices = os.path.join(VOICE_ROOT, asset)
        voices_action = os.path.join(VOICE_ACTION_ROOT, asset)
        if not os.path.isfile(model):
            missing.append(asset)
            continue
        n_voice = len([n for n in os.listdir(voices) if os.path.splitext(n)[1].lower() in (".ogg", ".wav", ".mp3")]) if os.path.isdir(voices) else 0
        # 动作名目录里的文件名（网页版语音面板直接用它，避免再拉一次目录）
        voice_files = []
        if os.path.isdir(voices_action):
            voice_files = sorted(
                n for n in os.listdir(voices_action)
                if os.path.splitext(n)[1].lower() in (".ogg", ".wav", ".mp3")
            )
        entries.append(
            {
                "asset": asset,
                "ship": r.get("角色", ""),
                "skin": r.get("皮肤名", ""),
                "skinId": r.get("skin_id", ""),
                "censored": r.get("和谐版", "FALSE").upper() == "TRUE",
                "model": model,
                "voices": voices if n_voice else "",
                "voicesByAction": voices_action if os.path.isdir(voices_action) else "",
                "trackCount": n_voice,
                "voiceFiles": voice_files,
            }
        )

    payload = {
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
        "project": "Azure-Gravure",
        "modelRoot": MODEL_ROOT,
        "voiceRoot": VOICE_ROOT,
        "voiceActionRoot": VOICE_ACTION_ROOT,
        "motions": MOTIONS,
        "count": len(entries),
        "skins": entries,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    entries.sort(key=lambda e: (e["ship"].lower(), e["asset"].lower()))
    lines = [
        "# 皮肤切换清单",
        "",
        f"共 **{len(entries)}** 套可用（模型 {MODEL_ROOT}）。",
        "",
        "用法：在 Azure-Gravure 场景里把下表的「模型」填进 **Model Json**，"
        "把「语音（动作名）」填进 **Voice Directory**；语音留空也能只看动作。",
        "",
        f"机器可读版本：[skins.manifest.json]({os.path.basename(OUT_JSON)})（含绝对路径，脚本可直接读）。",
        "",
        "| # | 角色 | 皮肤 | 资源名 | 语音条数 |",
        "|---|---|---|---|---|",
    ]
    for i, e in enumerate(entries, 1):
        lines.append(f"| {i} | {e['ship'] or '-'} | {e['skin'] or '-'} | `{e['asset']}` | {e['trackCount']} |")

    lines += [
        "",
        "## 路径模板",
        "",
        "```",
        f"模型 : {MODEL_ROOT}\\<资源名>\\<资源名>.model3.json",
        f"语音 : {VOICE_ACTION_ROOT}\\<资源名>      （文件名=动作名）",
        f"原键 : {VOICE_ROOT}\\<资源名>             （文件名=游戏语音键）",
        "```",
        "",
        "例（俾斯麦·铁血之翼）：",
        "",
        "```",
        rf"{MODEL_ROOT}\bisimai_2\bisimai_2.model3.json",
        rf"{VOICE_ACTION_ROOT}\bisimai_2",
        "```",
    ]
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"entries: {len(entries)}  missing model3.json: {len(missing)}")
    if missing:
        print("missing:", missing[:10])
    no_voice = [e["asset"] for e in entries if e["trackCount"] == 0]
    print(f"without voices: {len(no_voice)}")
    total_tracks = sum(e["trackCount"] for e in entries)
    print(f"total tracks: {total_tracks}")
    print(f"written: {OUT_JSON}")
    print(f"written: {OUT_MD}")


if __name__ == "__main__":
    sys.exit(main())

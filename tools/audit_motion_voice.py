"""体检：每个模型的动作文件是否齐全、动作与语音是否配对。"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D"
MODELS = os.path.join(ROOT, "AzurLaneLive2D", "Live2D")
VOICES = os.path.join(ROOT, "VoicesByAction")
OUT = os.path.join(ROOT, "动作语音缺失清单.md")

KEY_GROUPS = ["login", "touch_head", "touch_body", "touch_special", "main_1", "main_2", "main_3"]

from collections import Counter

rows = []
orphan_counter = Counter()
missing_motion_files = []
orphan_voices = []
per_key_missing_voice = {k: 0 for k in KEY_GROUPS}
per_key_have_motion = {k: 0 for k in KEY_GROUPS}

for skin in sorted(os.listdir(MODELS)):
    model_dir = os.path.join(MODELS, skin)
    if not os.path.isdir(model_dir):
        continue
    model_json = os.path.join(model_dir, f"{skin}.model3.json")
    if not os.path.isfile(model_json):
        missing_motion_files.append((skin, "model3.json 不存在"))
        continue

    try:
        with open(model_json, encoding="utf-8") as f:
            j = json.load(f)
    except Exception as exc:  # noqa: BLE001
        missing_motion_files.append((skin, f"model3.json 解析失败: {exc}"))
        continue

    motions = (j.get("FileReferences") or {}).get("Motions") or {}
    groups = {}
    for group, items in motions.items():
        files = []
        for item in items:
            rel = item.get("File", "")
            full = os.path.join(model_dir, rel)
            files.append(rel)
            if not os.path.isfile(full):
                missing_motion_files.append((skin, f"{group} -> {rel}"))
        groups[group] = files

    voice_dir = os.path.join(VOICES, skin)
    voices = set()
    if os.path.isdir(voice_dir):
        for name in os.listdir(voice_dir):
            stem, ext = os.path.splitext(name)
            if ext.lower() in (".ogg", ".wav", ".mp3"):
                voices.add(stem)

    missing_voice = []
    for key in KEY_GROUPS:
        if key in groups:
            per_key_have_motion[key] += 1
            if key not in voices:
                per_key_missing_voice[key] += 1
                missing_voice.append(key)

    for stem in sorted(voices):
        if stem not in groups:
            orphan_voices.append((skin, stem))
            orphan_counter[stem] += 1

    rows.append(
        {
            "asset": skin,
            "groups": sorted(groups),
            "group_count": len(groups),
            "voice_count": len(voices),
            "missing_voice": missing_voice,
        }
    )

# ---------- 汇总 ----------
total = len(rows)
complete = [r for r in rows if not r["missing_voice"]]
with_any = [r for r in rows if r["missing_voice"]]

print(f"模型 {total} 套")
print(f"七个关键动作语音齐全: {len(complete)} 套 ({len(complete) * 100 // max(total, 1)}%)")
print(f"有语音缺失: {len(with_any)} 套")
print(f"动作文件缺失（引用但不存在）: {len(missing_motion_files)} 处")
print(f"有语音但没有对应动作组（孤儿语音）: {len(orphan_voices)} 条")
print("  最常见的孤儿键:", ", ".join(f"{k}×{v}" for k, v in orphan_counter.most_common(10)))
print()
print("按动作统计（缺语音 / 有该动作）:")
for key in KEY_GROUPS:
    have = per_key_have_motion[key]
    miss = per_key_missing_voice[key]
    pct = f"{miss * 100 // have}%" if have else "-"
    print(f"  {key:14} 缺 {miss:3} / {have:3}  ({pct})")

if missing_motion_files:
    print("\n动作文件缺失样例:")
    for asset, detail in missing_motion_files[:10]:
        print(f"  {asset}: {detail}")

# ---------- 报告 ----------
lines = [
    "# 动作 / 语音缺失清单",
    "",
    f"- 模型：{total} 套",
    f"- 七个关键动作（login / touch_head / touch_body / touch_special / main_1~3）语音齐全：**{len(complete)} 套**",
    f"- 有缺失：**{len(with_any)} 套**",
    f"- 动作文件缺失：**{len(missing_motion_files)} 处**",
    f"- 孤儿语音（有音频但模型没这个动作组）：**{len(orphan_voices)} 条**",
    "",
    "## 按动作统计",
    "",
    "| 动作 | 缺语音 | 有该动作的模型 | 缺失率 |",
    "|---|---|---|---|",
]
for key in KEY_GROUPS:
    have = per_key_have_motion[key]
    miss = per_key_missing_voice[key]
    pct = f"{miss * 100 // have}%" if have else "-"
    lines.append(f"| {key} | {miss} | {have} | {pct} |")

if missing_motion_files:
    lines += ["", "## 动作文件缺失", "", "| 模型 | 详情 |", "|---|---|"]
    for asset, detail in missing_motion_files:
        lines.append(f"| `{asset}` | {detail} |")

if orphan_voices:
    lines += ["", "## 有语音但模型没有该动作组", "", "| 模型 | 语音 |", "|---|---|"]
    for asset, stem in orphan_voices[:200]:
        lines.append(f"| `{asset}` | `{stem}` |")

lines += ["", "## 逐模型缺失明细", "", "| 模型 | 动作组数 | 语音条数 | 缺语音的动作 |", "|---|---|---|---|"]
for r in sorted(rows, key=lambda x: (-len(x["missing_voice"]), x["asset"])):
    miss = ", ".join(r["missing_voice"]) if r["missing_voice"] else "—"
    lines.append(f"| `{r['asset']}` | {r['group_count']} | {r['voice_count']} | {miss} |")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print(f"\n清单已写: {OUT}")

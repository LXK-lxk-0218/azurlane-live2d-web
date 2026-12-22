"""统计每个皮肤「有语音目录但缺某些动作对应语音」的情况，输出清单。"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D"
MODELS = os.path.join(ROOT, "AzurLaneLive2D", "Live2D")
VOICES = os.path.join(ROOT, "VoicesByAction")
OUT = os.path.join(ROOT, "语音缺失清单.md")

# 通常应该有语音的动作键（wedding/complete/effect 等本来就常常没有）
KEY_SET = ["login", "touch_body", "touch_head", "touch_special", "main_1", "main_2", "main_3"]

rows = []
per_key_missing = {k: 0 for k in KEY_SET}
fully_ok = 0

for skin in sorted(os.listdir(MODELS)):
    mdir = os.path.join(MODELS, skin, "motions")
    vdir = os.path.join(VOICES, skin)
    if not os.path.isdir(mdir):
        continue

    motions = {
        f[: -len(".motion3.json")]
        for f in os.listdir(mdir)
        if f.endswith(".motion3.json")
    }
    voices = set()
    if os.path.isdir(vdir):
        for f in os.listdir(vdir):
            stem, ext = os.path.splitext(f)
            if ext.lower() in (".ogg", ".wav", ".mp3"):
                voices.add(stem)

    # 只关心「模型有这个动作」的键
    checked = [k for k in KEY_SET if k in motions]
    missing = [k for k in checked if k not in voices]
    for k in missing:
        per_key_missing[k] += 1

    if not missing:
        fully_ok += 1
    rows.append((skin, len(voices), checked, missing))

total = len(rows)
print(f"皮肤总数: {total}")
print(f"七个关键动作都有语音: {fully_ok}  ({fully_ok*100//total}%)")
print("\n各动作缺语音的皮肤数（分母为拥有该动作的皮肤数）:")
for k in KEY_SET:
    have_motion = sum(1 for r in rows if k in r[2])
    miss = per_key_missing[k]
    if have_motion:
        print(f"  {k:14} 缺 {miss:3} / {have_motion:3}  ({miss*100//have_motion}%)")

worst = sorted(rows, key=lambda r: -len(r[3]))[:15]
print("\n缺得最多的 15 套:")
for skin, n, checked, missing in worst:
    if not missing:
        continue
    print(f"  {skin:18} 语音 {n:2} 条  缺: {', '.join(missing)}")

# 写出清单
lines = [
    "# 语音缺失清单",
    "",
    f"共 {total} 套皮肤；七个关键动作（login / touch_body / touch_head / touch_special / main_1~3）"
    f"全部有语音的 {fully_ok} 套。",
    "",
    "## 按动作统计",
    "",
    "| 动作 | 缺语音的皮肤数 | 拥有该动作的皮肤数 |",
    "|---|---|---|",
]
for k in KEY_SET:
    have_motion = sum(1 for r in rows if k in r[2])
    lines.append(f"| {k} | {per_key_missing[k]} | {have_motion} |")

lines += ["", "## 有缺失的皮肤", "", "| 皮肤 | 语音条数 | 缺失动作 |", "|---|---|---|"]
for skin, n, checked, missing in sorted(rows):
    if missing:
        lines.append(f"| `{skin}` | {n} | {', '.join(missing)} |")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

gapped = sum(1 for r in rows if r[3])
print(f"\n有缺失的皮肤: {gapped}")
print(f"清单已写: {OUT}")

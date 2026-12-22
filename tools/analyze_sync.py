"""比较动作时长与语音时长，检查是否存在明显不同步。"""
import json
import os
import sys

import soundfile as sf

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D"
MODELS = os.path.join(ROOT, "AzurLaneLive2D", "Live2D")
VOICES = os.path.join(ROOT, "VoicesByAction")

KEYS = ["login", "touch_body", "touch_head", "touch_special", "main_1", "main_2", "main_3"]


def motion_duration(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return float(data.get("Meta", {}).get("Duration", 0.0))
    except Exception:
        return None


def audio_duration(path):
    try:
        info = sf.info(path)
        return info.duration
    except Exception:
        return None


rows = []
missing = {"motion": 0, "audio": 0}

for skin in sorted(os.listdir(MODELS)):
    mdir = os.path.join(MODELS, skin, "motions")
    vdir = os.path.join(VOICES, skin)
    if not os.path.isdir(mdir) or not os.path.isdir(vdir):
        continue

    for key in KEYS:
        mp = os.path.join(mdir, f"{key}.motion3.json")
        ap = None
        for ext in (".ogg", ".wav"):
            candidate = os.path.join(vdir, key + ext)
            if os.path.isfile(candidate):
                ap = candidate
                break
        if not os.path.isfile(mp):
            continue
        if ap is None:
            missing["audio"] += 1
            continue

        md = motion_duration(mp)
        ad = audio_duration(ap)
        if md is None or ad is None:
            missing["motion"] += 1
            continue
        rows.append((skin, key, md, ad, ad - md))

print(f"可比较的样本: {len(rows)}   缺语音: {missing['audio']}   读取失败: {missing['motion']}")

diffs = sorted(rows, key=lambda r: r[4])
short = [r for r in rows if r[4] < -2.0]      # 语音比动作短 2s 以上
long = [r for r in rows if r[4] > 2.0]        # 语音比动作长 2s 以上
ok = [r for r in rows if abs(r[4]) <= 2.0]

print(f"差异 ≤2s: {len(ok)}  ({len(ok)*100//max(len(rows),1)}%)")
print(f"语音明显比动作短(>2s): {len(short)}")
print(f"语音明显比动作长(>2s): {len(long)}")

avg_m = sum(r[2] for r in rows) / len(rows)
avg_a = sum(r[3] for r in rows) / len(rows)
print(f"平均动作时长 {avg_m:.2f}s   平均语音时长 {avg_a:.2f}s   平均差 {avg_a-avg_m:+.2f}s")

print("\n最极端的 8 个（语音比动作短）:")
for r in diffs[:8]:
    print(f"  {r[0]:16} {r[1]:14} motion={r[2]:5.2f}s  voice={r[3]:5.2f}s  diff={r[4]:+.2f}s")

print("\n最极端的 8 个（语音比动作长）:")
for r in diffs[-8:]:
    print(f"  {r[0]:16} {r[1]:14} motion={r[2]:5.2f}s  voice={r[3]:5.2f}s  diff={r[4]:+.2f}s")

print("\n按动作类型看平均差:")
by_key = {}
for r in rows:
    by_key.setdefault(r[1], []).append(r[4])
for key, vals in sorted(by_key.items()):
    print(f"  {key:14} n={len(vals):4}  平均 {sum(vals)/len(vals):+.2f}s  最小 {min(vals):+.2f}  最大 {max(vals):+.2f}")

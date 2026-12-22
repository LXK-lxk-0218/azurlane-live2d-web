"""检查：AL 模型目录里是否存在 pose3.json / cdi3.json，而 model3.json 未引用它们。"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

MODELS = r"D:\Live2D\AzurLaneLive2D\Live2D"

with_pose_file = []
pose_referenced = []
with_cdi = []
motion_meta_zero_fade = 0
motion_total = 0

for skin in sorted(os.listdir(MODELS)):
    d = os.path.join(MODELS, skin)
    if not os.path.isdir(d):
        continue
    js = os.path.join(d, f"{skin}.model3.json")
    if not os.path.isfile(js):
        continue
    try:
        spec = json.load(open(js, encoding="utf-8"))
    except Exception:
        continue
    refs = spec.get("FileReferences") or {}

    pose_file = os.path.join(d, f"{skin}.pose3.json")
    if os.path.isfile(pose_file):
        with_pose_file.append(skin)
        if refs.get("Pose"):
            pose_referenced.append(skin)

    if os.path.isfile(os.path.join(d, f"{skin}.cdi3.json")):
        with_cdi.append(skin)

    for group, items in (refs.get("Motions") or {}).items():
        for item in items:
            motion_total += 1
            full = os.path.join(d, item.get("File", ""))
            try:
                m = json.load(open(full, encoding="utf-8"))
            except Exception:
                continue
            meta = m.get("Meta") or {}
            if float(meta.get("FadeInTime", -1) or 0) == 0 and float(meta.get("FadeOutTime", -1) or 0) == 0:
                motion_meta_zero_fade += 1

print(f"存在 pose3.json 文件的模型: {len(with_pose_file)}")
print(f"其中 model3.json 真正引用的: {len(pose_referenced)}")
print("  样例:", with_pose_file[:10])
print()
print(f"存在 cdi3.json 的模型: {len(with_cdi)}")
print(f"动作文件总数 {motion_total}，其中 FadeIn/FadeOut 都为 0 的: {motion_meta_zero_fade}"
      f"（{motion_meta_zero_fade * 100 // max(motion_total, 1)}%）")

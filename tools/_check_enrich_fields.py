"""统计模板里可用于增强网页版的字段（拖动系数、BGM、布局、音效）。"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = r"D:\Live2D\voice-tools"
MAN = r"D:\Live2D\skins.manifest.json"

man = json.load(open(MAN, encoding="utf-8"))["skins"]
ids = {str(s.get("skinId")): s["asset"] for s in man if s.get("skinId")}

tpl = json.load(open(os.path.join(HERE, "ship_skin_template_cn.json"), encoding="utf-8"))

stats = {
    "l2d_drag_rate": 0,
    "l2d_ignore_drag": 0,
    "l2d_para_range": 0,
    "l2d_se": 0,
    "bgm": 0,
    "part_scale": 0,
    "live2d_offset": 0,
    "l2d_animations_extra": 0,
}
samples = {k: [] for k in stats}
extra_anim_groups = {}

for sid, asset in ids.items():
    e = tpl.get(sid)
    if not e:
        continue

    def mark(key, cond, value=None):
        if cond:
            stats[key] += 1
            if len(samples[key]) < 5:
                samples[key].append((asset, value))

    rate = e.get("l2d_drag_rate")
    mark("l2d_drag_rate", rate not in (None, "", 0, "0", []))

    mark("l2d_ignore_drag", e.get("l2d_ignore_drag") not in (0, "0", None))

    rng = e.get("l2d_para_range")
    mark("l2d_para_range", rng not in (None, "", []))

    mark("l2d_se", bool(e.get("l2d_se")))

    mark("bgm", bool(e.get("bgm")))

    ps = e.get("part_scale")
    mark("part_scale", ps not in (None, "", 1, "1", []))

    off = e.get("live2d_offset")
    mark("live2d_offset", off not in (None, "", [0, 0, 0]))

    anims = e.get("l2d_animations")
    if isinstance(anims, str) and anims:
        groups = [g.strip() for g in anims.split(",") if g.strip()]
    elif isinstance(anims, list):
        groups = [str(g).strip() for g in anims if str(g).strip()]
    else:
        groups = []
    if groups:
        extra_anim_groups[asset] = groups

print(f"本地建模皮肤 {len(ids)} 套，其中在 CN 模板里找到的按字段统计：\n")
for key, count in stats.items():
    if key == "l2d_animations_extra":
        continue
    print(f"{key:18} 非空/非默认: {count:3} 套   样例: {samples[key][:3]}")

print()
# 模板声明的动作组 vs 模型实际拥有的动作组
diff = []
models = r"D:\Live2D\AzurLaneLive2D\Live2D"
for asset, groups in extra_anim_groups.items():
    p = os.path.join(models, asset, f"{asset}.model3.json")
    if not os.path.isfile(p):
        continue
    spec = json.load(open(p, encoding="utf-8"))
    actual = set((spec.get("FileReferences") or {}).get("Motions", {}).keys())
    missing = [g for g in groups if g not in actual]
    if missing:
        diff.append((asset, missing))
print(f"模板声明了、模型里没有的动作组: {len(diff)} 套")
for asset, missing in diff[:10]:
    print(f"  {asset:20} 缺: {', '.join(missing[:6])}")

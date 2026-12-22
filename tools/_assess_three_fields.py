"""评估三项属性的实际影响面：drag_rate 分布、para_range 宽窄、ignore_drag。"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

man = json.load(open(r"D:\Live2D\skins.manifest.json", encoding="utf-8"))["skins"]
ids = {str(s.get("skinId")): s["asset"] for s in man if s.get("skinId")}
tpl = json.load(open(r"D:\Live2D\voice-tools\ship_skin_template_cn.json", encoding="utf-8"))

drag = []
range_skins = []
ignore = []

for sid, asset in ids.items():
    e = tpl.get(sid) or {}

    rate = e.get("l2d_drag_rate")
    if isinstance(rate, list) and rate and any(abs(float(v) - 1) > 0.01 for v in rate):
        drag.append((asset, [round(float(v), 2) for v in rate]))

    rng = e.get("l2d_para_range")
    if isinstance(rng, dict) and rng:
        range_skins.append((asset, rng))

    if e.get("l2d_ignore_drag"):
        ignore.append(asset)

print(f"=== l2d_drag_rate：{len(drag)} 套非默认 ===")
buckets = {"几乎不动 (<0.1)": [], "明显变慢 (0.1-0.4)": [], "略慢 (0.4-0.9)": [], "更快 (>1.1)": []}
for asset, vals in drag:
    m = min(vals)
    if m < 0.1:
        buckets["几乎不动 (<0.1)"].append((asset, vals))
    elif m < 0.4:
        buckets["明显变慢 (0.1-0.4)"].append((asset, vals))
    elif m < 0.9:
        buckets["略慢 (0.4-0.9)"].append((asset, vals))
    else:
        buckets["更快 (>1.1)"].append((asset, vals))
for name, items in buckets.items():
    print(f"  {name}: {len(items)} 套")
    for asset, vals in items[:6]:
        print(f"     {asset:20} {vals}")

print()
print(f"=== l2d_para_range：{len(range_skins)} 套 ===")
tight = []
for asset, rng in range_skins:
    width = None
    for key in ("ParamAngleX", "ParamAngleY"):
        v = rng.get(key)
        if isinstance(v, list) and len(v) == 2:
            w = abs(float(v[1]) - float(v[0]))
            width = w if width is None else min(width, w)
    if width is not None and width < 40:   # 我们目前是 ±30（宽 60）
        tight.append((asset, width, rng))
print(f"  角度范围窄于 ±20（我们目前 ±30）：{len(tight)} 套")
for asset, width, rng in tight[:8]:
    print(f"     {asset:20} 宽度 {width:.0f}  {rng}")

print()
print(f"=== l2d_ignore_drag：{len(ignore)} 套：{ignore} ===")

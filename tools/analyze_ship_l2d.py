"""统计游戏内 Live2D 交互配置（ship_l2d.json）的能力分布。"""
import json
import os
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\tools\ship_l2d_cn.json"

with open(PATH, encoding="utf-8") as f:
    data = json.load(f)

entries = list(data.values())
print(f"配置条目: {len(entries)}")

fields = Counter()
for e in entries:
    for k in e:
        fields[k] += 1

print("\n出现最多的字段：")
for k, v in fields.most_common(18):
    print(f"  {k:24} {v}")

gyro = sum(1 for e in entries if str(e.get("gyro", 0)) not in ("0", "", None))
param = sum(1 for e in entries if e.get("parameter"))
drawable = sum(1 for e in entries if e.get("draw_able_name"))
react = sum(1 for e in entries if e.get("react_condition"))
drag = sum(1 for e in entries if str(e.get("drag_direct", 0)) not in ("0", "", None))
print("\n能力统计：")
print(f"  带 gyro（陀螺仪倾斜）      {gyro}")
print(f"  带 parameter（参数级反馈）  {param}")
print(f"  带 draw_able_name（部位）   {drawable}")
print(f"  带 react_condition（触发）  {react}")
print(f"  带 drag_direct（拖拽方向）  {drag}")

# 参数名分布，看看视觉追踪用的是哪些
params = Counter(str(e.get("parameter")) for e in entries if e.get("parameter"))
print("\n最常见的参数：")
for k, v in params.most_common(12):
    print(f"  {k:24} {v}")

sample = next((e for e in entries if e.get("parameter")), None)
if sample:
    print("\n样例条目：")
    for k in ("id", "parameter", "draw_able_name", "range", "revert", "react_condition", "gyro", "offset_x", "offset_y"):
        if k in sample:
            print(f"  {k}: {sample[k]}")

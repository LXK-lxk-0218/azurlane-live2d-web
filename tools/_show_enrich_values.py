"""打印可增强字段的真实取值。"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

tpl = json.load(open(r"D:\Live2D\voice-tools\ship_skin_template_cn.json", encoding="utf-8"))
keys = ("l2d_drag_rate", "l2d_ignore_drag", "l2d_se", "bgm", "l2d_para_range", "live2d_offset")
shown = set()

for sid, e in sorted(tpl.items()):
    for key in keys:
        value = e.get(key)
        if value in (None, "", 0, "0", [], [0, 0, 0]):
            continue
        if key in shown:
            continue
        shown.add(key)
        print(f"{key:16} id={sid:8} {str(e.get('painting')):20} = {value!r}")

print()
rate_vals = []
for e in tpl.values():
    v = e.get("l2d_drag_rate")
    if v not in (None, "", 0, "0", []):
        rate_vals.append(v)
print(f"l2d_drag_rate 取值分布（前 10）: {rate_vals[:10]}")
print(f"l2d_drag_rate 出现次数: {len(rate_vals)}")
